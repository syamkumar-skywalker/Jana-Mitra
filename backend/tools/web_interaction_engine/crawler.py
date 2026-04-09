"""
Playwright Crawler
===================
Uses Playwright to render complex, client-side rendered (React/Angular) government portals.
Configured with strict timeouts and ad-blockers to preserve speed.
"""
import logging
from typing import Optional
from playwright.async_api import async_playwright, TimeoutError

logger = logging.getLogger(__name__)

async def fetch_page(url: str, timeout_ms: int = 15000) -> Optional[str]:
    """
    Launch a headless chromium browser, navigate to the URL, wait for network idle,
    and return the fully rendered HTML DOM.
    """
    logger.info("Crawler starting fetch for: %s", url)
    html_content = None
    
    try:
        async with async_playwright() as p:
            # We use chromium as it's the most reliable for ancient/complex govt sites
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={'width': 1280, 'height': 800},
                ignore_https_errors=True  # Govt sites often have broken SSL chains
            )
            page = await context.new_page()
            
            # Block heavy irrelevant resources to speed up page load
            await page.route("**/*", lambda route: route.continue_() 
                if route.request.resource_type in ["document", "script", "xhr", "fetch"] 
                else route.abort())
            
            # Wait until there are no more than 0 network connections for at least 500ms
            await page.goto(url, timeout=timeout_ms, wait_until="networkidle")
            
            html_content = await page.content()
            await browser.close()
            logger.info("Crawler successfully fetched %d bytes from %s", len(html_content), url)
            return html_content
            
    except TimeoutError:
        logger.warning("Crawler timed out after %d ms fetching %s", timeout_ms, url)
        return None
    except Exception as exc:
        logger.error("Crawler failed fetching %s: %s", url, exc)
        return None
