import re
from datetime import datetime
from typing import Dict, Any

HOT_KEYWORDS = {
    "công nghệ", "ai", "trí tuệ nhân tạo", "bán dẫn", "chip", "kinh tế", 
    "thị trường", "bất động sản", "chứng khoán", "ngân hàng", "đột phá",
    "chính phủ", "thủ tướng", "thế giới", "chiến sự", "phát minh", "khởi nghiệp"
}

def compute_recency_score(published_at: datetime) -> float:
    """Score from 0.0 to 1.0 based on hours elapsed (fresher is higher)."""
    if not published_at:
        return 0.5
    now = datetime.utcnow()
    hours_diff = max(0, (now - published_at).total_seconds() / 3600.0)
    # Decay over 72 hours
    return max(0.0, min(1.0, 1.0 - (hours_diff / 72.0)))

def compute_cross_source_score(cross_source_count: int) -> float:
    """Score based on how many independent sources cover this event."""
    return min(1.0, max(0.2, cross_source_count / 5.0))

def compute_topic_relevance(title: str, content: str) -> float:
    """Check presence of trending and high-impact news keywords."""
    combined = (title + " " + (content[:300] if content else "")).lower()
    matches = sum(1 for kw in HOT_KEYWORDS if kw in combined)
    return min(1.0, 0.4 + (matches * 0.15))

def compute_content_completeness(content: str) -> float:
    """Sufficient word count to construct a quality 60s script."""
    if not content:
        return 0.1
    words = len(content.split())
    if words < 100:
        return 0.3
    if words < 300:
        return 0.7
    return 1.0

def compute_user_interest(category: str, preferred_categories: list = None) -> float:
    if not preferred_categories:
        return 0.8
    return 1.0 if category in preferred_categories else 0.5

def calculate_news_score(
    published_at: datetime,
    cross_source_count: int,
    title: str,
    content: str,
    category: str,
    preferred_categories: list = None
) -> Dict[str, float]:
    recency = compute_recency_score(published_at)
    cross_source = compute_cross_source_score(cross_source_count)
    topic_rel = compute_topic_relevance(title, content)
    completeness = compute_content_completeness(content)
    interest = compute_user_interest(category, preferred_categories)

    total_score = (
        0.30 * recency +
        0.30 * cross_source +
        0.20 * topic_rel +
        0.10 * completeness +
        0.10 * interest
    )

    return {
        "news_score": round(total_score * 100, 1),
        "recency_score": round(recency, 2),
        "cross_source_score": round(cross_source, 2),
        "topic_relevance": round(topic_rel, 2),
        "content_completeness": round(completeness, 2),
        "user_interest": round(interest, 2)
    }
