import csv
import io
from datetime import datetime
from typing import List, Dict, Any
from backend.database import SessionLocal
from backend.models import Article
from backend.news.article_extractor import extract_article
from backend.rss.deduplicator import normalize_url, hash_content
from backend.news.news_ranker import calculate_news_score
from backend.utils.network import is_safe_url
from backend.utils.logger import get_logger

logger = get_logger("url_importer")

class URLImporter:
    @staticmethod
    def parse_urls_from_text(raw_text: str) -> List[str]:
        """Parse URLs line by line, stripping whitespace."""
        urls = []
        for line in raw_text.splitlines():
            line = line.strip()
            if line and is_safe_url(line):
                urls.append(line)
        return list(dict.fromkeys(urls)) # Remove duplicates while preserving order

    @staticmethod
    def parse_urls_from_csv(csv_content: str) -> List[str]:
        """Extract URLs from CSV content (checking for 'url', 'link' column or first column)."""
        urls = []
        reader = csv.reader(io.StringIO(csv_content))
        for row in reader:
            for cell in row:
                cell_s = cell.strip()
                if is_safe_url(cell_s):
                    urls.append(cell_s)
        return list(dict.fromkeys(urls))

    @staticmethod
    def import_urls_batch(url_list: List[str], task_id: str = None) -> Dict[str, Any]:
        """Process and extract articles from a list of URLs."""
        db = SessionLocal()
        results = {
            "total": len(url_list),
            "imported": 0,
            "skipped": 0,
            "failed": 0,
            "articles": []
        }

        try:
            for idx, raw_url in enumerate(url_list):
                if task_id:
                    from backend.workers.task_manager import task_manager
                    pct = int(((idx) / len(url_list)) * 100)
                    task_manager.update_progress(
                        task_id,
                        progress=pct,
                        step=f"Đang trích xuất bài viết [{idx+1}/{len(url_list)}]",
                        message=f"Đang tải {raw_url[:60]}..."
                    )

                norm_url = normalize_url(raw_url)
                # Check duplicate
                existing = db.query(Article).filter(Article.normalized_url == norm_url).first()
                if existing:
                    results["skipped"] += 1
                    results["articles"].append({"url": raw_url, "status": "skipped", "title": existing.title, "id": existing.id})
                    continue

                try:
                    data = extract_article(raw_url)
                    if not data["content"] or len(data["content"]) < 50:
                        results["failed"] += 1
                        results["articles"].append({"url": raw_url, "status": "failed", "error": "Nội dung bài viết quá ngắn hoặc không trích xuất được."})
                        continue

                    c_hash = hash_content(data["content"])
                    dup_hash = db.query(Article).filter(Article.content_hash == c_hash).first()
                    if dup_hash:
                        results["skipped"] += 1
                        results["articles"].append({"url": raw_url, "status": "skipped", "title": dup_hash.title, "id": dup_hash.id})
                        continue

                    now = datetime.utcnow()
                    scores = calculate_news_score(now, 1, data["title"], data["content"], "Tổng hợp")

                    article = Article(
                        url=raw_url,
                        normalized_url=norm_url,
                        title=data["title"],
                        summary=data["summary"],
                        content=data["content"],
                        source_name=data["source_name"],
                        author=data["author"],
                        category="Tổng hợp",
                        published_at=now,
                        thumbnail_url=data["top_image"],
                        content_hash=c_hash,
                        news_score=scores["news_score"],
                        recency_score=scores["recency_score"],
                        cross_source_count=1
                    )
                    db.add(article)
                    db.commit()

                    results["imported"] += 1
                    results["articles"].append({"url": raw_url, "status": "imported", "title": article.title, "id": article.id})
                except Exception as e:
                    logger.error(f"Failed to import URL {raw_url}: {e}")
                    results["failed"] += 1
                    results["articles"].append({"url": raw_url, "status": "failed", "error": str(e)})

            return results
        finally:
            db.close()
