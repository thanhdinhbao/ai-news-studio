import re
import hashlib
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

def normalize_url(url: str) -> str:
    """Standardize URL by removing tracking query params (utm_*, ref, fbclid, etc.) and trailing slash."""
    if not url:
        return ""
    try:
        parsed = urlparse(url.strip())
        # Filter out common marketing query parameters
        filtered_query = [
            (k, v) for k, v in parse_qsl(parsed.query)
            if not k.startswith("utm_") and k not in {"fbclid", "ref", "from", "source", "gidzl"}
        ]
        # Sort query params for consistent hashing
        filtered_query.sort()
        new_query = urlencode(filtered_query)
        # Normalize path
        path = parsed.path.rstrip("/")
        if not path:
            path = "/"
        normalized = urlunparse((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            path,
            parsed.params,
            new_query,
            "" # strip fragment (#...)
        ))
        return normalized
    except Exception:
        return url.strip()

def hash_content(text: str) -> str:
    """Generate SHA-256 hash of normalized text."""
    if not text:
        return ""
    # Normalize whitespace and lowercase
    cleaned = re.sub(r'\s+', ' ', text.strip().lower())
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
