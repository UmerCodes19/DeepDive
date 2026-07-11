import httpx
import asyncio
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from typing import List, Dict, Any
from app.config import settings

def parse_arxiv_xml(xml_content: str) -> List[Dict[str, Any]]:
    try:
        root = ET.fromstring(xml_content)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        entries = []
        for entry in root.findall("atom:entry", ns):
            title = entry.find("atom:title", ns)
            title_text = title.text.strip().replace("\n", " ") if title is not None else "Untitled Paper"
            
            summary = entry.find("atom:summary", ns)
            summary_text = summary.text.strip().replace("\n", " ") if summary is not None else ""
            
            published = entry.find("atom:published", ns)
            published_year = published.text[:4] if published is not None else None
            
            authors = []
            for author in entry.findall("atom:author", ns):
                name = author.find("atom:name", ns)
                if name is not None:
                    authors.append(name.text.strip())
            
            pdf_url = ""
            abs_url = ""
            for link in entry.findall("atom:link", ns):
                rel = link.attrib.get("rel")
                href = link.attrib.get("href")
                title_attr = link.attrib.get("title")
                if title_attr == "pdf":
                    pdf_url = href
                elif rel == "alternate":
                    abs_url = href
            
            url = pdf_url if pdf_url else abs_url
            
            entries.append({
                "title": title_text,
                "url": url,
                "snippet": summary_text[:300] + "..." if len(summary_text) > 300 else summary_text,
                "source_type": "paper",
                "authors": authors,
                "published": published_year,
                "venue": "arXiv preprint"
            })
        return entries
    except Exception as e:
        print(f"Error parsing arXiv XML: {e}")
        return []

async def search_arxiv(query: str) -> List[Dict[str, Any]]:
    url = "http://export.arxiv.org/api/query"
    params = {
        "search_query": f"all:{query}",
        "max_results": 3,
        "sortBy": "relevance"
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url, params=params)
            if response.status_code == 200:
                return parse_arxiv_xml(response.text)
    except Exception as e:
        print(f"arXiv search failed: {e}")
    return []

async def search_semantic_scholar(query: str) -> List[Dict[str, Any]]:
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {
        "query": query,
        "limit": 5,
        "fields": "title,authors,venue,year,url,openAccessPdf"
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                results = []
                for item in data.get("data", []):
                    authors = [a["name"] for a in item.get("authors", []) if "name" in a]
                    
                    pdf_info = item.get("openAccessPdf")
                    url_to_use = item.get("url") or ""
                    if pdf_info and isinstance(pdf_info, dict) and pdf_info.get("url"):
                        url_to_use = pdf_info["url"]
                    
                    results.append({
                        "title": item.get("title", ""),
                        "url": url_to_use,
                        "snippet": f"Academic paper details regarding: {item.get('title')}. Read more at publication venue.",
                        "source_type": "paper",
                        "authors": authors,
                        "published": str(item.get("year")) if item.get("year") else None,
                        "venue": item.get("venue") or "Academic Venue"
                    })
                return results
    except Exception as e:
        print(f"Semantic Scholar search failed: {e}")
    return []

async def search_tavily(query: str, api_key: str) -> List[Dict[str, Any]]:
    url = "https://api.tavily.com/search"
    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": "basic",
        "max_results": 5
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, json=payload)
            if response.status_code == 200:
                data = response.json()
                results = []
                for item in data.get("results", []):
                    domain = urlparse(item["url"]).netloc
                    results.append({
                        "title": item["title"],
                        "url": item["url"],
                        "snippet": item["content"],
                        "source_type": "website",
                        "authors": [],
                        "published": None,
                        "venue": domain
                    })
                return results
    except Exception as e:
        print(f"Tavily search error: {e}")
    return []

async def search_serper(query: str, api_key: str) -> List[Dict[str, Any]]:
    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json"
    }
    payload = {"q": query, "num": 5}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                data = response.json()
                results = []
                for item in data.get("organic", []):
                    domain = urlparse(item["link"]).netloc
                    results.append({
                        "title": item["title"],
                        "url": item["link"],
                        "snippet": item.get("snippet", ""),
                        "source_type": "website",
                        "authors": [],
                        "published": None,
                        "venue": domain
                    })
                return results
    except Exception as e:
        print(f"Serper search error: {e}")
    return []

def get_mock_results(query: str) -> List[Dict[str, Any]]:
    """
    Returns realistic mockup search results for local testing/demoing.
    Used only when DEMO_MODE=True.
    """
    return [
        {
            "title": f"Decarbonization Pathways and Policy: A Comparative Study for '{query}'",
            "url": "https://example.org/papers/decarbonization-study.pdf",
            "snippet": f"This research analyzes comparative strategies and national policy frameworks addressing '{query}'. We outline the core metrics, energy transition benchmarks, and key economic implications.",
            "source_type": "paper",
            "authors": ["H. Schmidt", "E. Dubois", "K. Tanaka"],
            "published": "2024",
            "venue": "Journal of Energy Policy"
        },
        {
            "title": f"Economic Disruptions and Systemic Discrepancies in '{query}'",
            "url": "https://arxiv.org/pdf/2401.99999.pdf",
            "snippet": f"We review the historic development, policy gaps, and modern literature surrounding '{query}'. We highlight a direct conflict in empirical data regarding economic output.",
            "source_type": "paper",
            "authors": ["Sarah Jenkins", "Robert Chen"],
            "published": "2023",
            "venue": "arXiv preprint"
        },
        {
            "title": f"The Global Transition Index: National Reports on '{query}'",
            "url": "https://www.globaltransition.org/reports/transition-index",
            "snippet": f"A comprehensive live status report detailing milestones, timelines, and policy actions in various nations for '{query}'. Includes raw metrics and expert interviews.",
            "source_type": "website",
            "authors": [],
            "published": "2025",
            "venue": "globaltransition.org"
        },
        {
            "title": f"Industry Perspectives on Modern Methods in '{query}'",
            "url": "https://www.techcrunch.com/articles/industry-perspectives-modern-methods",
            "snippet": f"An editorial exploring corporate strategies and venture capital allocations targeting '{query}'. Highlights early successes and notable failures.",
            "source_type": "website",
            "authors": [],
            "published": "2026",
            "venue": "techcrunch.com"
        }
    ]

class SearchService:
    async def search(self, query: str) -> List[Dict[str, Any]]:
        """
        Executes Web and Academic search in parallel, merging findings.
        If DEMO_MODE=True is set, returns simulated high-quality mock findings.
        """
        if settings.demo_mode:
            await asyncio.sleep(1.0)  # simulate network latency
            return get_mock_results(query)

        # Ensure keys are present if DEMO_MODE is False
        if not settings.tavily_api_key and not settings.serper_api_key:
            raise ValueError(
                "Missing Web Search credentials. Please provide TAVILY_API_KEY or SERPER_API_KEY in your env, "
                "or enable demo mode by setting DEMO_MODE=true."
            )

        # Query web and academic clients concurrently
        web_task = None
        if settings.tavily_api_key:
            web_task = search_tavily(query, settings.tavily_api_key)
        elif settings.serper_api_key:
            web_task = search_serper(query, settings.serper_api_key)

        academic_task = search_semantic_scholar(query)

        tasks = [academic_task]
        if web_task:
            tasks.append(web_task)

        results = await asyncio.gather(*tasks)

        # Merge academic and web results
        academic_results = results[0]
        web_results = results[1] if len(results) > 1 else []

        # If academic results are empty, attempt arXiv fallback
        if not academic_results:
            academic_results = await search_arxiv(query)

        return academic_results + web_results

search_service = SearchService()
