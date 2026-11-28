import os
import subprocess
from typing import Dict, Any, List, Optional
from backend.database import SessionLocal
from backend.models import Article, Project, Script, Scene, SceneImage, VideoFile, Task
from backend.settings import SettingsManager
from backend.news.hot_news import get_hot_news
from backend.news.url_importer import URLImporter
from backend.rss.rss_manager import RSSManager
from backend.rss.news_collector import run_news_collection
from backend.ai.script_writer import ScriptWriter
from backend.ai.gemini_client import get_ai_client
from backend.images.image_selector import ImageSelector
from backend.images.google_image_search import GoogleImageSearch
from backend.images.image_downloader import download_image
from backend.images.image_processor import process_and_crop_image
from backend.tts.tts_manager import TTSManager
from backend.video.video_composer import VideoComposer
from backend.workers.task_manager import task_manager
from backend.workers.batch_pipeline import run_batch_production, run_single_click_video
from backend.workers.signals import signals
from backend.utils.logger import get_logger
from config import VIDEOS_DIR

logger = get_logger("api_bridge")

class APIBridge:
    """JS-Python RPC Bridge exposed to PyWebView."""

    # --- 1. DASHBOARD ---
    def get_dashboard_stats(self) -> Dict[str, Any]:
        db = SessionLocal()
        try:
            total_articles = db.query(Article).count()
            hot_news_today = db.query(Article).filter(Article.news_score >= 60.0).count()
            total_videos = db.query(VideoFile).count()
            active_tasks = db.query(Task).filter(Task.status.in_(["pending", "running"])).count()
            failed_tasks = db.query(Task).filter(Task.status == "failed").count()

            recent_videos = [
                {
                    "id": v.id,
                    "project_id": v.project_id,
                    "path": v.output_path,
                    "filename": os.path.basename(v.output_path),
                    "duration": v.duration_seconds,
                    "created_at": v.created_at.strftime("%d/%m/%Y %H:%M") if v.created_at else ""
                }
                for v in db.query(VideoFile).order_by(VideoFile.created_at.desc()).limit(5).all()
            ]

            return {
                "total_articles": total_articles,
                "hot_news_today": hot_news_today,
                "total_videos": total_videos,
                "active_tasks": active_tasks,
                "failed_tasks": failed_tasks,
                "recent_videos": recent_videos
            }
        finally:
            db.close()

    # --- 2. NEWS & HOT NEWS ---
    def get_hot_news(self, time_filter: str = "24h", category: Optional[str] = None, source_name: Optional[str] = None, keyword: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        return get_hot_news(time_filter, category, source_name, keyword, limit, offset)

    def get_article_details(self, article_id: int) -> Optional[Dict[str, Any]]:
        db = SessionLocal()
        try:
            art = db.query(Article).filter(Article.id == article_id).first()
            if not art:
                return None
            return {
                "id": art.id,
                "title": art.title,
                "url": art.url,
                "source_name": art.source_name,
                "author": art.author,
                "category": art.category,
                "summary": art.summary,
                "content": art.content,
                "published_at": art.published_at.strftime("%d/%m/%Y %H:%M") if art.published_at else "",
                "thumbnail_url": art.thumbnail_url,
                "news_score": art.news_score,
                "cross_source_count": art.cross_source_count
            }
        finally:
            db.close()

    # --- 3. RSS MANAGEMENT ---
    def get_rss_sources(self) -> List[Dict[str, Any]]:
        return RSSManager.get_sources()

    def add_rss_source(self, name: str, url: str, category: str = "Tổng hợp") -> Dict[str, Any]:
        return RSSManager.add_source(name, url, category)

    def toggle_rss_source(self, source_id: int, enabled: bool) -> bool:
        return RSSManager.toggle_source(source_id, enabled)

    def delete_rss_source(self, source_id: int) -> bool:
        return RSSManager.delete_source(source_id)

    def fetch_all_rss(self) -> Dict[str, Any]:
        """Trigger background worker to collect all RSS articles."""
        task_id = task_manager.submit_task("Thu thập tin tức RSS", "rss_fetch", run_news_collection)
        return {"success": True, "task_id": task_id}

    # --- 4. IMPORT URL ---
    def import_urls(self, raw_content: str, format_type: str = "text") -> Dict[str, Any]:
        if format_type == "csv":
            urls = URLImporter.parse_urls_from_csv(raw_content)
        else:
            urls = URLImporter.parse_urls_from_text(raw_content)

        if not urls:
            return {"success": False, "error": "Không tìm thấy URL hợp lệ nào."}

        task_id = task_manager.submit_task(
            f"Import {len(urls)} URLs",
            "import_urls",
            URLImporter.import_urls_batch,
            url_list=urls
        )
        return {"success": True, "task_id": task_id, "total": len(urls)}

    # --- 5. AI SCRIPT EDITOR ---
    def generate_script(self, article_id: int, preset: str = "60s", style: str = "Tin tức truyền hình") -> Dict[str, Any]:
        def _task(task_id: str):
            task_manager.update_progress(task_id, 20, "Đang gửi yêu cầu đến Gemini AI...")
            res = ScriptWriter.generate_script_for_article(article_id, preset, style)
            if not res.get("success"):
                raise RuntimeError(res.get("error", "Lỗi tạo kịch bản"))
            return res

        task_id = task_manager.submit_task("Tạo kịch bản AI", "script_gen", _task)
        return {"success": True, "task_id": task_id}

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        db = SessionLocal()
        try:
            p = db.query(Project).filter(Project.id == project_id).first()
            if not p:
                return None
            script = db.query(Script).filter(Script.project_id == p.id).first()
            scenes_data = []
            if script:
                scenes = db.query(Scene).filter(Scene.script_id == script.id).order_by(Scene.scene_order).all()
                for sc in scenes:
                    imgs = [
                        {
                            "id": img.id,
                            "url": img.image_url,
                            "crop_path": img.crop_path,
                            "is_selected": img.is_selected
                        }
                        for img in sc.images
                    ]
                    scenes_data.append({
                        "id": sc.id,
                        "scene_order": sc.scene_order,
                        "duration": sc.duration,
                        "narration": sc.narration,
                        "visual_description": sc.visual_description,
                        "subtitle": sc.subtitle,
                        "is_locked": sc.is_locked,
                        "images": imgs
                    })

            article_data = None
            if p.article:
                article_data = {
                    "id": p.article.id,
                    "title": p.article.title,
                    "content": p.article.content,
                    "source_name": p.article.source_name
                }

            return {
                "id": p.id,
                "title": p.title,
                "status": p.status,
                "template_name": p.template_name,
                "duration": p.duration,
                "article": article_data,
                "script": {
                    "id": script.id if script else None,
                    "title": script.title if script else "",
                    "hook": script.hook if script else "",
                    "ending": script.ending if script else "",
                    "narration": script.narration if script else "",
                    "duration": script.duration if script else 60
                } if script else None,
                "scenes": scenes_data
            }
        finally:
            db.close()

    def update_scene(self, scene_id: int, narration: str, visual_description: str, subtitle: str, is_locked: bool) -> bool:
        db = SessionLocal()
        try:
            sc = db.query(Scene).filter(Scene.id == scene_id).first()
            if sc:
                sc.narration = narration
                sc.visual_description = visual_description
                sc.subtitle = subtitle
                sc.is_locked = is_locked
                db.commit()
                return True
            return False
        finally:
            db.close()

    def regenerate_scene(self, scene_id: int) -> Dict[str, Any]:
        return ScriptWriter.regenerate_scene(scene_id)

    def test_ai_connection(self) -> Dict[str, Any]:
        try:
            client = get_ai_client()
            return client.test_connection()
        except Exception as e:
            return {"success": False, "error": str(e)}

    # --- 6. IMAGES ---
    def search_images_for_scene(self, scene_id: int) -> Dict[str, Any]:
        return ImageSelector.auto_fetch_images_for_scene(scene_id)

    def select_scene_image(self, scene_id: int, image_id: int) -> bool:
        return ImageSelector.select_scene_image(scene_id, image_id)

    # --- 7. TTS STUDIO ---
    def get_tts_engines(self) -> List[Dict[str, Any]]:
        return TTSManager.get_engines()

    def preview_tts(self, text: str, engine: str, voice: str, rate: str = "+0%") -> Dict[str, Any]:
        try:
            res = TTSManager.synthesize_speech(
                text=text,
                engine_id=engine,
                voice=voice,
                rate=rate,
                output_prefix="preview"
            )
            return {"success": True, "audio_path": res["file_path"], "duration": res["duration"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # --- 8. VIDEO COMPOSER & LIBRARY ---
    def render_video(self, project_id: str) -> Dict[str, Any]:
        task_id = task_manager.submit_task(
            f"Render Video: Project {project_id[:8]}",
            "video_render",
            VideoComposer.compose_video,
            project_id=project_id
        )
        return {"success": True, "task_id": task_id}

    def get_rendered_videos(self) -> List[Dict[str, Any]]:
        db = SessionLocal()
        try:
            videos = db.query(VideoFile).order_by(VideoFile.created_at.desc()).all()
            return [
                {
                    "id": v.id,
                    "project_id": v.project_id,
                    "title": v.project.title if v.project else "Video",
                    "path": v.output_path,
                    "filename": os.path.basename(v.output_path),
                    "resolution": v.resolution,
                    "fps": v.fps,
                    "duration": v.duration_seconds,
                    "size_mb": round(v.file_size_bytes / (1024 * 1024), 2),
                    "template": v.render_template,
                    "created_at": v.created_at.strftime("%d/%m/%Y %H:%M") if v.created_at else ""
                }
                for v in videos
            ]
        finally:
            db.close()

    def open_output_folder(self) -> bool:
        try:
            os.startfile(str(VIDEOS_DIR))
            return True
        except Exception as e:
            logger.error(f"Cannot open videos folder: {e}")
            return False

    def play_video(self, video_path: str) -> bool:
        try:
            if os.path.exists(video_path):
                os.startfile(video_path)
                return True
            return False
        except Exception as e:
            logger.error(f"Cannot play video {video_path}: {e}")
            return False

    # --- 9. BATCH & 1-CLICK PIPELINE ---
    def create_video_1click(self, input_val: Any, preset: str = "60s", style: str = "Tin tức truyền hình") -> Dict[str, Any]:
        """Trigger full 1-click video creation pipeline."""
        task_id = task_manager.submit_task(
            "Tạo Video 1-Click",
            "1click_pipeline",
            run_single_click_video,
            input_val=input_val,
            preset=preset,
            style=style
        )
        return {"success": True, "task_id": task_id}

    def start_batch_production(self, article_ids: List[int], preset: str = "60s", style: str = "Tin tức truyền hình") -> Dict[str, Any]:
        if not article_ids:
            return {"success": False, "error": "Danh sách bài báo trống."}

        task_id = task_manager.submit_task(
            f"Sản xuất hàng loạt ({len(article_ids)} bài)",
            "batch_pipeline",
            run_batch_production,
            article_ids=article_ids,
            preset=preset,
            style=style
        )
        return {"success": True, "task_id": task_id}

    # --- 10. TASKS & REALTIME LOGS ---
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        return task_manager.get_task_status(task_id)

    def get_recent_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        return signals.get_recent_logs(limit)

    # --- 11. SETTINGS ---
    def get_settings(self) -> Dict[str, Any]:
        return SettingsManager.get_all()

    def save_settings(self, settings_dict: Dict[str, Any]) -> bool:
        try:
            SettingsManager.update_all(settings_dict)
            return True
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")
            return False
