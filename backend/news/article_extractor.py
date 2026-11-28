import re
import trafilatura
import httpx
from bs4 import BeautifulSoup
from typing import Dict, Any, Optional
from backend.utils.logger import get_logger
from backend.utils.network import is_safe_url
from backend.news.article_cleaner import clean_article_text

logger = get_logger("article_extractor")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 AI-News-Studio/1.0"
}

def extract_article(url: str, timeout: int = 15) -> Dict[str, Any]:
    """Crawl and extract full article content, title, sapo, author, and top image."""
    if not is_safe_url(url):
        raise ValueError(f"Blocked unsafe URL: {url}")

    logger.info(f"Extracting article: {url}")
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True, headers=HEADERS) as client:
            resp = client.get(url)
            resp.raise_for_status()
            html_content = resp.text
    except Exception as e:
        logger.error(f"Failed to download webpage {url}: {e}")
        raise

    # 1. Primary extractor: Trafilatura
    extracted_text = trafilatura.extract(
        html_content,
        include_comments=False,
        include_tables=False,
        no_fallback=False
    )

    metadata = trafilatura.extract_metadata(html_content)
    
    title = metadata.title if metadata and metadata.title else ""
    summary = metadata.description if metadata and metadata.description else ""
    author = metadata.author if metadata and metadata.author else ""
    top_image = metadata.image if metadata and metadata.image else ""

    # 2. Fallback to BeautifulSoup if title/content is missing or too short
    soup = BeautifulSoup(html_content, "html.parser")

    if not title:
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
        elif soup.title:
            title = soup.title.get_text(strip=True)

    if not summary:
        og_desc = soup.find("meta", property="og:description")
        if og_desc and og_desc.get("content"):
            summary = og_desc["content"].strip()

    if not top_image:
        og_image = soup.find("meta", property="og:image")
        if og_image and og_image.get("content"):
            top_image = og_image["content"].strip()

    if not extracted_text or len(extracted_text) < 100:
        # Fallback to paragraph extraction
        paragraphs = []
        for p in soup.find_all("p"):
            p_text = p.get_text(strip=True)
            if len(p_text) > 30 and not re.search(r'(quảng cáo|liên hệ|hotline|bản quyền)', p_text, re.I):
                paragraphs.append(p_text)
        extracted_text = "\n\n".join(paragraphs)

    cleaned_content = clean_article_text(extracted_text)

    # Derive source domain
    from urllib.parse import urlparse
    domain = urlparse(url).netloc.replace("www.", "")

    return {
        "url": url,
        "title": title or "Tiêu đề không xác định",
        "summary": summary,
        "content": cleaned_content,
        "author": author,
        "top_image": top_image,
        "source_name": domain
    }
