import asyncio
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import httpx
from bs4 import BeautifulSoup
import pypdf
from io import BytesIO
from app.config import settings

class DomainRateLimiter:
    def __init__(self, delay_seconds: float = 1.0):
        self.delay_seconds = delay_seconds
        self.last_fetched = {}  # domain -> timestamp
        self.lock = asyncio.Lock()

    async def wait_for(self, url: str):
        parsed = urlparse(url)
        domain = parsed.netloc
        if not domain:
            return
        async with self.lock:
            now = time.time()
            if domain in self.last_fetched:
                elapsed = now - self.last_fetched[domain]
                if elapsed < self.delay_seconds:
                    wait_time = self.delay_seconds - elapsed
                    await asyncio.sleep(wait_time)
            self.last_fetched[domain] = time.time()

class RobotsChecker:
    def __init__(self, timeout: float = 5.0):
        self.parsers = {}  # base_url -> RobotFileParser
        self.timeout = timeout
        self.lock = asyncio.Lock()

    async def can_fetch(self, url: str, user_agent: str = "*") -> bool:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return True
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = f"{base_url}/robots.txt"
        
        async with self.lock:
            if base_url not in self.parsers:
                rp = RobotFileParser()
                try:
                    async with httpx.AsyncClient(timeout=self.timeout) as client:
                        response = await client.get(robots_url)
                        if response.status_code == 200:
                            lines = response.text.splitlines()
                            rp.parse(lines)
                        else:
                            rp.allow_all = True
                except Exception:
                    rp.allow_all = True
                self.parsers[base_url] = rp
            
            return self.parsers[base_url].can_fetch(user_agent, url)

class DocumentService:
    def __init__(self, rate_limiter: DomainRateLimiter, robots_checker: RobotsChecker):
        self.rate_limiter = rate_limiter
        self.robots_checker = robots_checker

    async def fetch_and_extract(self, url: str) -> str:
        if settings.demo_mode:
            await asyncio.sleep(0.3)  # simulate fetch latency
            return f"Mock document contents for {url}. Detailed findings, statistics, and study results."

        # Check robots.txt check
        allowed = await self.robots_checker.can_fetch(url)
        if not allowed:
            return f"[Error] Access denied by robots.txt rules for URL: {url}"

        # Apply rate limiting
        await self.rate_limiter.wait_for(url)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 DeepDive/1.0"
        }

        try:
            async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, headers=headers, follow_redirects=True) as client:
                async with client.stream("GET", url) as response:
                    if response.status_code != 200:
                        return f"[Error] Failed to fetch source (HTTP {response.status_code}) for URL: {url}"
                    
                    content_type = response.headers.get("Content-Type", "").lower()
                    is_pdf = "pdf" in content_type or url.lower().endswith(".pdf") or "application/octet-stream" in content_type
                    
                    content_bytes = bytearray()
                    async for chunk in response.iter_bytes(chunk_size=8192):
                        content_bytes.extend(chunk)
                        if len(content_bytes) > settings.max_fetch_bytes:
                            # Cap fetched content size
                            break
                    
                    if is_pdf:
                        return self._extract_pdf_text(bytes(content_bytes))
                    else:
                        return self._extract_html_text(bytes(content_bytes))
        except Exception as e:
            return f"[Error] Fetching failed: {str(e)}"

    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        try:
            reader = pypdf.PdfReader(BytesIO(pdf_bytes))
            text = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
            if not text:
                return "[Warning] PDF text extraction returned empty contents."
            return "\n\n".join(text)
        except Exception as e:
            return f"[Error] PDF parsing failed: {str(e)}"

    def _extract_html_text(self, html_bytes: bytes) -> str:
        try:
            soup = BeautifulSoup(html_bytes, "lxml")
            for script in soup(["script", "style", "header", "footer", "nav", "noscript"]):
                script.decompose()
            text = soup.get_text(separator="\n")
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            return "\n".join(chunk for chunk in chunks if chunk)
        except Exception as e:
            # Fallback to python standard html.parser if lxml fails
            try:
                soup = BeautifulSoup(html_bytes, "html.parser")
                for script in soup(["script", "style", "header", "footer", "nav", "noscript"]):
                    script.decompose()
                text = soup.get_text(separator="\n")
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                return "\n".join(chunk for chunk in chunks if chunk)
            except Exception as inner_e:
                return f"[Error] HTML parsing failed: {str(inner_e)}"

# Instantiate default services
rate_limiter = DomainRateLimiter(delay_seconds=1.0)
robots_checker = RobotsChecker()
document_service = DocumentService(rate_limiter, robots_checker)
