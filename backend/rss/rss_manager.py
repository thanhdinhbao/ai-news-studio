from datetime import datetime
from typing import List, Dict, Any, Optional
from backend.database import SessionLocal
from backend.models import RSSSource
from backend.rss.rss_parser import RSSParser
from backend.utils.logger import get_logger

logger = get_logger("rss_manager")

class RSSManager:
    @staticmethod
    def get_sources() -> List[Dict[str, Any]]:
        db = SessionLocal()
        try:
            sources = db.query(RSSSource).all()
            return [
                {
                    "id": s.id,
                    "name": s.name,
                    "url": s.url,
                    "category": s.category,
                    "enabled": s.enabled,
                    "last_fetched_at": s.last_fetched_at.strftime("%d/%m/%Y %H:%M") if s.last_fetched_at else "Chưa thu thập",
                    "fetch_count": s.fetch_count,
                    "error_count": s.error_count,
                    "last_error": s.last_error
                }
                for s in sources
            ]
        finally:
            db.close()

    @staticmethod
    def add_source(name: str, url: str, category: str = "Tổng hợp") -> Dict[str, Any]:
        db = SessionLocal()
        try:
            existing = db.query(RSSSource).filter(RSSSource.url == url.strip()).first()
            if existing:
                return {"success": False, "error": "URL RSS này đã tồn tại trong hệ thống."}

            # Test feed validity
            try:
                items = RSSParser.parse_feed(url.strip())
                if not items:
                    return {"success": False, "error": "Không tìm thấy bài viết nào trong RSS này hoặc feed rỗng."}
            except Exception as e:
                return {"success": False, "error": f"Không thể đọc RSS: {e}"}

            source = RSSSource(name=name.strip(), url=url.strip(), category=category.strip(), enabled=True)
            db.add(source)
            db.commit()
            return {"success": True, "source_id": source.id}
        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    @staticmethod
    def toggle_source(source_id: int, enabled: bool) -> bool:
        db = SessionLocal()
        try:
            source = db.query(RSSSource).filter(RSSSource.id == source_id).first()
            if source:
                source.enabled = enabled
                db.commit()
                return True
            return False
        finally:
            db.close()

    @staticmethod
    def delete_source(source_id: int) -> bool:
        db = SessionLocal()
        try:
            source = db.query(RSSSource).filter(RSSSource.id == source_id).first()
            if source:
                db.delete(source)
                db.commit()
                return True
            return False
        finally:
            db.close()
