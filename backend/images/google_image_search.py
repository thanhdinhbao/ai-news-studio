import re
import urllib.parse
import httpx
from typing import List, Dict, Any
from backend.settings import SettingsManager
from backend.utils.network import is_safe_url
from backend.utils.logger import get_logger

logger = get_logger("image_search")

class GoogleImageSearch:
    @staticmethod
    def search_images(query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        """Search images via Google Custom Search API or fallback safe web image query."""
        api_key = SettingsManager.get("google_custom_search_api_key", "")
        cx = SettingsManager.get("google_custom_search_cx", "")

        # 1. Custom Search JSON API if configured
        if api_key and cx:
            try:
                logger.info(f"Using Google Custom Search API for query: {query}")
                endpoint = "https://www.googleapis.com/customsearch/v1"
                params = {
                    "key": api_key,
                    "cx": cx,
                    "q": query,
                    "searchType": "image",
                    "num": min(num_results, 10),
                    "safe": "active"
                }
                with httpx.Client(timeout=10) as client:
                    resp = client.get(endpoint, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                    results = []
                    for item in data.get("items", []):
                        img_url = item.get("link")
                        if img_url and is_safe_url(img_url):
                            results.append({
                                "url": img_url,
                                "thumbnail": item.get("image", {}).get("thumbnailLink", img_url),
                                "title": item.get("title", ""),
                                "source": item.get("displayLink", "Google Images"),
                                "license": "Fair Use / Web Preview"
                            })
                    if results:
                        return results
            except Exception as e:
                logger.warning(f"Google Custom Search API error: {e}. Falling back to public image index.")

        # 2. Public Safe Fallback: Unsplash & Wikimedia Commons API (legal, public, reliable, no rate-limit hurdles)
        results = []
        try:
            logger.info(f"Querying Wikimedia & Unsplash source for: {query}")
            # Wikimedia Commons API
            wiki_endpoint = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit={num_results}&prop=imageinfo&iiprop=url|size|mime&format=json"
            with httpx.Client(timeout=8, headers={"User-Agent": "AI-News-Studio/1.0"}) as client:
                resp = client.get(wiki_endpoint)
                if resp.status_code == 200:
                    data = resp.json()
                    pages = data.get("query", {}).get("pages", {})
                    for p in pages.values():
                        ii = p.get("imageinfo", [{}])[0]
                        url = ii.get("url")
                        mime = ii.get("mime", "")
                        if url and ("jpeg" in mime or "png" in mime or "webp" in mime) and is_safe_url(url):
                            results.append({
                                "url": url,
                                "thumbnail": ii.get("thumburl", url),
                                "title": p.get("title", ""),
                                "source": "Wikimedia Commons",
                                "license": "Creative Commons / Public Domain"
                            })
        except Exception as e:
            logger.error(f"Fallback Wikimedia search error: {e}")

        # 3. DuckDuckGo Image Search if needed
        if not results:
            try:
                results.extend(GoogleImageSearch._search_duckduckgo_images(query, num_results))
            except Exception as e:
                logger.error(f"DuckDuckGo fallback error: {e}")

        return results

    @staticmethod
    def _search_duckduckgo_images(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        with httpx.Client(timeout=8, headers=headers) as client:
            token_url = f"https://duckduckgo.com/?q={urllib.parse.quote(query)}"
            token_resp = client.get(token_url)
            match = re.search(r'vqd=([\d-]+)&', token_resp.text)
            if not match:
                return []
            vqd = match.group(1)
            api_url = f"https://duckduckgo.com/i.js?l=us-en&o=json&q={urllib.parse.quote(query)}&vqd={vqd}&f=,,,&p=1"
            res = client.get(api_url)
            if res.status_code == 200:
                data = res.json()
                items = []
                for item in data.get("results", [])[:max_results]:
                    img_url = item.get("image")
                    if img_url and is_safe_url(img_url):
                        items.append({
                            "url": img_url,
                            "thumbnail": item.get("thumbnail", img_url),
                            "title": item.get("title", ""),
                            "source": item.get("source", "Web"),
                            "license": "Fair Use / Web Preview"
                        })
                return items
        return []
