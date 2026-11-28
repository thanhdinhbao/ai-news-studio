import os
import uuid
import httpx
from pathlib import Path
from typing import Dict, Any, Optional
from config import IMAGES_DIR
from backend.utils.network import is_safe_url
from backend.utils.logger import get_logger

logger = get_logger("image_downloader")

VALID_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp"
}

def download_image(url: str, filename_prefix: str = "img") -> Optional[Path]:
    """Download an image, validate MIME & size, and save to data/images/."""
    if not is_safe_url(url):
        logger.warning(f"Blocked unsafe download URL: {url}")
        return None

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
        }
        with httpx.Client(timeout=15, follow_redirects=True, headers=headers) as client:
            resp = client.get(url)
            resp.raise_for_status()

            content = resp.content
            # Check size: 5KB to 25MB
            if len(content) < 5 * 1024 or len(content) > 25 * 1024 * 1024:
                logger.warning(f"Image size out of bounds ({len(content)} bytes) for {url}")
                return None

            content_type = resp.headers.get("content-type", "").lower().split(";")[0]
            ext = VALID_EXTENSIONS.get(content_type, ".jpg")
            
            unique_name = f"{filename_prefix}_{uuid.uuid4().hex[:8]}{ext}"
            file_path = IMAGES_DIR / unique_name

            with open(file_path, "wb") as f:
                f.write(content)

            logger.info(f"Downloaded image: {file_path.name}")
            return file_path
    except Exception as e:
        logger.error(f"Error downloading image from {url}: {e}")
        return None
