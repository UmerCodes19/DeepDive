import pytest
import asyncio
import time
from app.services.research_engine import sanitize_citations
from app.services.document_service import DomainRateLimiter, RobotsChecker

def test_sanitize_citations():
    """
    Test the core safety property: assert that citations pointing to
    un-read/un-registered sources are stripped, and only valid citations are returned.
    """
    read_sources = {"s1", "s3", "s5"}
    
    # Case 1: Simple valid citations
    text1 = "This is a fact [s1] and another [s3]."
    sanitized1, citations1 = sanitize_citations(text1, read_sources)
    assert "[s1]" in sanitized1
    assert "[s3]" in sanitized1
    assert "s2" not in citations1
    assert set(citations1) == {"s1", "s3"}

    # Case 2: Mix of valid and invalid citations in one bracket
    text2 = "This statement references multiple sources [s1, s2, s3]."
    sanitized2, citations2 = sanitize_citations(text2, read_sources)
    assert "[s1, s3]" in sanitized2
    assert "s2" not in sanitized2
    assert set(citations2) == {"s1", "s3"}

    # Case 3: Only invalid citations in bracket
    text3 = "This statement is unsourced or references unread sources [s2, s4]."
    sanitized3, citations3 = sanitize_citations(text3, read_sources)
    assert "[s2]" not in sanitized3
    assert "[s4]" not in sanitized3
    assert citations3 == []

    # Case 4: No citations
    text4 = "This is a statement with no citation markers."
    sanitized4, citations4 = sanitize_citations(text4, read_sources)
    assert sanitized4 == text4
    assert citations4 == []

@pytest.mark.asyncio
async def test_domain_rate_limiter():
    """
    Assert that DomainRateLimiter spaces requests out for a single domain
    but allows parallel requests for different domains.
    """
    limiter = DomainRateLimiter(delay_seconds=0.5)
    
    start_time = time.time()
    
    # Request 1 for domain A
    await limiter.wait_for("https://domainA.com/page1")
    # Request 2 for domain A (must delay by 0.5s)
    await limiter.wait_for("https://domainA.com/page2")
    
    duration = time.time() - start_time
    assert duration >= 0.45  # should wait approx 0.5s

    # Request 3 for domain B (should go through immediately since it's a different domain)
    start_time = time.time()
    await limiter.wait_for("https://domainB.com/page1")
    duration = time.time() - start_time
    assert duration < 0.1  # should be virtually instantaneous

@pytest.mark.asyncio
async def test_robots_checker_mocked():
    """
    Assert that the RobotsChecker caches rules and filters according to robots.txt content.
    """
    checker = RobotsChecker()
    # Pre-populate checker cache with a mock RobotFileParser
    from urllib.robotparser import RobotFileParser
    rp = RobotFileParser()
    rp.parse([
        "User-agent: *",
        "Disallow: /private/",
        "Allow: /public/"
    ])
    checker.parsers["https://example-robots.com"] = rp

    allowed = await checker.can_fetch("https://example-robots.com/public/data.html")
    disallowed = await checker.can_fetch("https://example-robots.com/private/secrets.html")

    assert allowed is True
    assert disallowed is False
