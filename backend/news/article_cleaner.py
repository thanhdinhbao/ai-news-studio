import re
from bs4 import BeautifulSoup

def clean_article_text(raw_html: str) -> str:
    """Remove boilerplate ads, menus, javascript, and repetitive junk."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")

    # Remove script, style, nav, header, footer, noscript, iframe
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript", "iframe", "svg", "form"]):
        tag.decompose()

    # Remove common ad classes or IDs
    for tag in soup.find_all(class_=re.compile(r'(advertisement|ad-container|banner|sidebar|social-share|related-news|comment)', re.I)):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    # Condense consecutive blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()
