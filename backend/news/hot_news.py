import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy import or_, and_, desc
from backend.database import SessionLocal
from backend.models import Article
from backend.utils.logger import get_logger

logger = get_logger("hot_news")

def tokenize_title(title: str) -> set:
    """Normalize and extract significant word tokens."""
    words = re.findall(r'\b\w+\b', title.lower())
    # Exclude common Vietnamese stop words
    stopwords = {"và", "của", "là", "trong", "cho", "với", "đã", "được", "các", "những", "khi", "tại", "về", "có", "ra", "lại", "ngày", "đến"}
    return {w for w in words if len(w) > 2 and w not in stopwords}

def calculate_title_similarity(set_a: set, set_b: set) -> float:
    """Jaccard similarity between two token sets."""
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))
    return intersection / union if union > 0 else 0.0

def cluster_articles(articles: List[Article], threshold: float = 0.35):
    """Group articles reporting the same news event and update cross_source_count."""
    if not articles:
        return

    db = SessionLocal()
    try:
        clusters: List[List[Article]] = []
        token_cache = {a.id: tokenize_title(a.title) for a in articles}

        for article in articles:
            tokens = token_cache[article.id]
            assigned = False
            for cluster in clusters:
                # Compare with leader of cluster
                leader = cluster[0]
                similarity = calculate_title_similarity(tokens, token_cache[leader.id])
                if similarity >= threshold:
                    cluster.append(article)
                    assigned = True
                    break
            if not assigned:
                clusters.append([article])

        # Update cluster ID and cross_source_count
        for idx, cluster in enumerate(clusters):
            cluster_id = f"cluster_{idx}_{int(datetime.utcnow().timestamp())}"
            # Count unique source names in cluster
            unique_sources = len({a.source_name for a in cluster})
            for a in cluster:
                db_art = db.query(Article).filter(Article.id == a.id).first()
                if db_art:
                    db_art.cluster_id = cluster_id
                    db_art.cross_source_count = unique_sources
                    # Recalculate score with updated cross source
                    from backend.news.news_ranker import calculate_news_score
                    scores = calculate_news_score(
                        db_art.published_at,
                        unique_sources,
                        db_art.title,
                        db_art.content,
                        db_art.category
                    )
                    db_art.news_score = scores["news_score"]
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Error clustering articles: {e}")
    finally:
        db.close()

def get_hot_news(
    time_filter: str = "24h", # today, 24h, 3d, 7d, all
    category: Optional[str] = None,
    source_name: Optional[str] = None,
    keyword: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Retrieve hot articles sorted by News Score."""
    db = SessionLocal()
    try:
        query = db.query(Article)
        now = datetime.utcnow()

        if time_filter == "today":
            start_today = datetime(now.year, now.month, now.day)
            query = query.filter(Article.published_at >= start_today)
        elif time_filter == "24h":
            query = query.filter(Article.published_at >= now - timedelta(hours=24))
        elif time_filter == "3d":
            query = query.filter(Article.published_at >= now - timedelta(days=3))
        elif time_filter == "7d":
            query = query.filter(Article.published_at >= now - timedelta(days=7))

        if category and category != "all":
            query = query.filter(Article.category == category)

        if source_name and source_name != "all":
            query = query.filter(Article.source_name == source_name)

        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            query = query.filter(or_(Article.title.ilike(kw), Article.summary.ilike(kw)))

        articles = query.order_by(desc(Article.news_score), desc(Article.published_at)).offset(offset).limit(limit).all()

        return [
            {
                "id": a.id,
                "title": a.title,
                "url": a.url,
                "summary": a.summary,
                "content_preview": a.content[:200] + "..." if a.content else "",
                "source_name": a.source_name,
                "category": a.category,
                "published_at": a.published_at.strftime("%d/%m/%Y %H:%M") if a.published_at else "",
                "thumbnail_url": a.thumbnail_url,
                "news_score": a.news_score,
                "cross_source_count": a.cross_source_count,
                "cluster_id": a.cluster_id
            }
            for a in articles
        ]
    finally:
        db.close()
