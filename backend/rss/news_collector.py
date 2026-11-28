from datetime import datetime
from typing import List, Dict, Any
from backend.database import SessionLocal
from backend.models import RSSSource, Article
from backend.rss.rss_parser import RSSParser
from backend.rss.deduplicator import normalize_url, hash_content
from backend.news.article_extractor import extract_article
from backend.news.news_ranker import calculate_news_score
from backend.news.hot_news import cluster_articles
from backend.workers.signals import signals
from backend.utils.logger import get_logger

logger = get_logger("news_collector")

def run_news_collection(task_id: str = None) -> Dict[str, Any]:
    """Background worker to fetch articles from all enabled RSS sources."""
    db = SessionLocal()
    collected_articles: List[Article] = []
    total_added = 0
    total_skipped = 0

    try:
        sources = db.query(RSSSource).filter(RSSSource.enabled == True).all()
        source_items = [
            {
                "id": s.id,
                "name": s.name,
                "url": s.url,
                "category": s.category,
            }
            for s in sources
        ]
        total_sources = len(source_items)
        if total_sources == 0:
            return {"status": "success", "message": "Không có nguồn RSS nào được kích hoạt.", "added": 0}

        for idx, source_info in enumerate(source_items):
            source_id = source_info["id"]
            source_name = source_info["name"]
            source_url = source_info["url"]
            source_category = source_info["category"]

            progress_pct = int(((idx) / total_sources) * 90)
            if task_id:
                from backend.workers.task_manager import task_manager
                task_manager.update_progress(
                    task_id,
                    progress=progress_pct,
                    step=f"Đang đọc RSS [{idx+1}/{total_sources}]: {source_name}",
                    message=f"Đang nạp từ {source_name}..."
                )

            signals.emit("log", f"Đang thu thập RSS: {source_name} ({source_url})")
            
            try:
                entries = RSSParser.parse_feed(source_url)
                src_rec = db.query(RSSSource).filter(RSSSource.id == source_id).first()
                if src_rec:
                    src_rec.last_fetched_at = datetime.utcnow()
                    src_rec.fetch_count += len(entries)
                    src_rec.last_error = None
                    db.commit()
            except Exception as e:
                src_rec = db.query(RSSSource).filter(RSSSource.id == source_id).first()
                if src_rec:
                    src_rec.error_count += 1
                    src_rec.last_error = str(e)
                    db.commit()
                signals.emit("log", f"Lỗi đọc {source_name}: {e}")
                continue

            for entry in entries:
                raw_url = entry["url"]
                norm_url = normalize_url(raw_url)

                # Check if URL already exists in database
                existing = db.query(Article).filter(Article.normalized_url == norm_url).first()
                if existing:
                    total_skipped += 1
                    continue

                # Crawl full content if needed or use RSS summary
                try:
                    art_data = extract_article(raw_url, timeout=10)
                    full_content = art_data["content"]
                    title = art_data["title"] or entry["title"]
                    thumbnail = art_data["top_image"] or entry["thumbnail_url"]
                    author = art_data["author"]
                    article_source = art_data["source_name"] or source_name
                except Exception:
                    # Fallback to RSS entry content
                    full_content = entry["summary"]
                    title = entry["title"]
                    thumbnail = entry["thumbnail_url"]
                    author = None
                    article_source = source_name

                if not full_content or len(full_content) < 50:
                    continue

                c_hash = hash_content(full_content)
                # Check duplicate content hash
                dup_hash = db.query(Article).filter(Article.content_hash == c_hash).first()
                if dup_hash:
                    total_skipped += 1
                    continue

                # Initial score
                pub_date = entry.get("published_at") or datetime.utcnow()
                scores = calculate_news_score(pub_date, 1, title, full_content, source_category)

                new_article = Article(
                    url=raw_url,
                    normalized_url=norm_url,
                    title=title,
                    summary=entry["summary"],
                    content=full_content,
                    source_name=article_source,
                    author=author,
                    category=source_category,
                    published_at=pub_date,
                    thumbnail_url=thumbnail,
                    content_hash=c_hash,
                    news_score=scores["news_score"],
                    recency_score=scores["recency_score"],
                    cross_source_count=1
                )
                db.add(new_article)
                db.commit()
                collected_articles.append(new_article)
                total_added += 1

        # Post-process: clustering news
        if collected_articles:
            if task_id:
                from backend.workers.task_manager import task_manager
                task_manager.update_progress(task_id, 95, step="Đang nhóm các tin cùng sự kiện...")
            cluster_articles(collected_articles)

        signals.emit("log", f"Hoàn tất thu thập: Thêm mới {total_added} bài, bỏ qua {total_skipped} bài trùng.")
        return {
            "status": "success",
            "added": total_added,
            "skipped": total_skipped,
            "message": f"Thu thập hoàn tất! Đã thêm {total_added} bài mới."
        }
    finally:
        db.close()
