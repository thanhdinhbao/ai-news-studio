import re
from datetime import datetime
import pytz
import feedparser
import httpx
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
from backend.utils.logger import get_logger
from backend.utils.network import is_safe_url

logger = get_logger("rss_parser")

VN_TZ = pytz.timezone("Asia/Ho_Chi_Minh")

def extract_thumbnail_from_html(html_text: str) -> Optional[str]:
    """Find first image src in RSS description/content HTML."""
    if not html_text:
        return None
    try:
        soup = BeautifulSoup(html_text, "html.parser")
        img = soup.find("img")
        if img and img.get("src"):
            src = img["src"]
            if src.startswith("http://") or src.startswith("https://"):
                return src
    except Exception:
        pass
    return None

class RSSParser:
    @staticmethod
    def parse_feed(url: str, timeout: int = 15) -> List[Dict[str, Any]]:
        if not is_safe_url(url):
            logger.warning(f"Rejecting unsafe RSS URL: {url}")
            return []

        logger.info(f"Fetching RSS feed from: {url}")
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 AI-News-Studio/1.0"
        }

        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
                response = client.get(url)
                response.raise_for_status()
                content = response.content
        except Exception as e:
            logger.error(f"HTTP request error fetching {url}: {e}")
            raise

        parsed = feedparser.parse(content)
        if parsed.bozo and not parsed.entries:
            raise ValueError(f"Malformed RSS feed at {url}: {parsed.bozo_exception}")

        articles = []
        for entry in parsed.entries:
            entry_url = getattr(entry, "link", "")
            if not entry_url:
                continue

            title = getattr(entry, "title", "").strip()
            summary = getattr(entry, "summary", "") or getattr(entry, "description", "")
            
            # Clean HTML from summary
            soup = BeautifulSoup(summary, "html.parser")
            cleaned_summary = soup.get_text(separator=" ", strip=True)

            # Extract thumbnail
            thumbnail = None
            if hasattr(entry, "media_content") and entry.media_content:
                for mc in entry.media_content:
                    if mc.get("url"):
                        thumbnail = mc["url"]
                        break
            if not thumbnail and hasattr(entry, "enclosures") and entry.enclosures:
                for enc in entry.enclosures:
                    if enc.get("type", "").startswith("image/") and enc.get("href"):
                        thumbnail = enc["href"]
                        break
            if not thumbnail:
                thumbnail = extract_thumbnail_from_html(summary)

            # Published date parsing
            pub_date = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    dt_utc = datetime(*entry.published_parsed[:6], tzinfo=pytz.utc)
                    pub_date = dt_utc.astimezone(VN_TZ)
                except Exception:
                    pass
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                try:
                    dt_utc = datetime(*entry.updated_parsed[:6], tzinfo=pytz.utc)
                    pub_date = dt_utc.astimezone(VN_TZ)
                except Exception:
                    pass

            if not pub_date:
                pub_date = datetime.now(VN_TZ)

            articles.append({
                "title": title,
                "url": entry_url,
                "summary": cleaned_summary,
                "thumbnail_url": thumbnail,
                "published_at": pub_date.replace(tzinfo=None), # SQLite naive UTC/local
            })

        logger.info(f"Parsed {len(articles)} items from {url}")
        return articles
