import re
import ipaddress
from urllib.parse import urlparse

# Disallow private IPs and non-standard schemes to prevent SSRF
DISALLOWED_SCHEMES = {"file", "gopher", "ftp", "smtp", "ldap", "dict"}

def is_safe_url(url: str) -> bool:
    """Validate that the URL uses HTTP/HTTPS and does not target internal/private network."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme.lower() not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname:
            return False
        if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            return False
        # Check IP address if hostname is an IP
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_loopback or ip.is_reserved or ip.is_link_local:
                return False
        except ValueError:
            pass # Not an IP literal, domain name is fine
        return True
    except Exception:
        return False

def sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from filenames."""
    clean = re.sub(r'[\\/*?:"<>|]', "", filename)
    clean = clean.strip().replace(" ", "_")
    return clean[:120] if clean else "file"
