import asyncio
import re
from typing import Dict, List, Tuple
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

INTEREST_KEYWORDS = ("about", "team", "company", "contact", "pricing", "careers", "leadership")
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def normalize_domain(domain: str) -> str:
    cleaned = domain.strip().lower()
    cleaned = re.sub(r"^https?://", "", cleaned).split("/")[0]
    return cleaned


def clean_html_to_text(html: str, max_chars: int = 6000) -> Tuple[str, List[str]]:
    soup = BeautifulSoup(html, "html.parser")
    emails = sorted(set(EMAIL_REGEX.findall(soup.get_text(" ", strip=True))))

    for tag in soup(["script", "style", "svg", "noscript", "iframe", "header", "footer", "nav"]):
        tag.decompose()

    lines = [line.strip() for line in soup.get_text("\n").splitlines() if line.strip()]
    deduped = []
    for line in lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)

    text = "\n".join(deduped)
    return text[:max_chars], emails


def discover_subpages(base_url: str, html: str, max_subpages: int = 4) -> List[str]:
    soup = BeautifulSoup(html, "html.parser")
    base_host = urlparse(base_url).netloc.lower()
    scored: List[Tuple[int, str]] = []
    seen = {base_url.rstrip("/")}

    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"]).split("#")[0].rstrip("/")
        parsed = urlparse(href)
        if parsed.scheme not in ("http", "https"):
            continue
        if parsed.netloc.lower() != base_host or href in seen:
            continue

        path = parsed.path.lower()
        score = sum(2 for kw in INTEREST_KEYWORDS if kw in path)
        if score > 0:
            seen.add(href)
            scored.append((score, href))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [url for _, url in scored[:max_subpages]]


async def crawl_domain(domain: str, max_subpages: int = 4) -> Dict:
    clean_dom = normalize_domain(domain)
    start_url = f"https://{clean_dom}"
    pages_crawled: List[str] = []
    collected_chunks: List[str] = []
    found_emails = set()
    errors: List[str] = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                )
            )
            page = await context.new_page()
            page.set_default_timeout(15000)

            try:
                response = await page.goto(start_url, wait_until="domcontentloaded")
                await asyncio.sleep(1.5)
                if response and response.status >= 400:
                    errors.append(f"Homepage HTTP {response.status}")

                home_html = await page.content()
                pages_crawled.append(start_url)
                home_text, home_emails = clean_html_to_text(home_html, max_chars=5000)
                found_emails.update(home_emails)
                collected_chunks.append(f"### PAGE: {start_url}\n{home_text}")

                subpages = discover_subpages(start_url, home_html, max_subpages=max_subpages)
                for sub_url in subpages:
                    try:
                        sub_resp = await page.goto(sub_url, wait_until="domcontentloaded")
                        await asyncio.sleep(1.0)
                        if sub_resp and sub_resp.status >= 400:
                            errors.append(f"{sub_url} HTTP {sub_resp.status}")
                            continue
                        sub_html = await page.content()
                        pages_crawled.append(sub_url)
                        sub_text, sub_emails = clean_html_to_text(sub_html, max_chars=2500)
                        found_emails.update(sub_emails)
                        collected_chunks.append(f"### PAGE: {sub_url}\n{sub_text}")
                    except Exception as exc:
                        errors.append(f"Subpage error ({sub_url}): {type(exc).__name__}")
            except Exception as exc:
                errors.append(f"Homepage error ({start_url}): {type(exc).__name__}")
            finally:
                await browser.close()
    except Exception as exc:
        errors.append(f"Browser launch failed: {type(exc).__name__}")

    
    clean_emails = sorted(
        e for e in found_emails if not e.lower().endswith((".png", ".jpg", ".webp", ".svg"))
    )

    return {
        "domain": clean_dom,
        "pages_crawled": pages_crawled,
        "content": "\n\n".join(collected_chunks)[:14000],
        "emails": clean_emails,
        "errors": errors,
    }