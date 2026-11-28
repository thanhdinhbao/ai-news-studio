import time
from typing import List, Dict, Any, Union
from datetime import datetime
from backend.database import SessionLocal
from backend.models import Article, Project, Script, Scene
from backend.ai.script_writer import ScriptWriter
from backend.images.image_selector import ImageSelector
from backend.video.video_composer import VideoComposer
from backend.news.article_extractor import extract_article
from backend.rss.deduplicator import normalize_url, hash_content
from backend.news.news_ranker import calculate_news_score
from backend.workers.signals import signals
from backend.utils.logger import get_logger

logger = get_logger("batch_pipeline")

def run_single_click_video(input_val: Union[str, int], preset: str = "60s", style: str = "Tin tức truyền hình", task_id: str = None) -> Dict[str, Any]:
    """1-Click complete video creation from either a URL or an existing article ID."""
    db = SessionLocal()
    try:
        art_id = None
        article_title = ""

        # Step 1: Resolve article
        if isinstance(input_val, int) or (isinstance(input_val, str) and input_val.isdigit()):
            art_id = int(input_val)
            art = db.query(Article).filter(Article.id == art_id).first()
            if not art:
                raise ValueError(f"Không tìm thấy bài báo với ID #{art_id}")
            article_title = art.title
        else:
            raw_url = str(input_val).strip()
            if task_id:
                from backend.workers.task_manager import task_manager
                task_manager.update_progress(task_id, 10, "Đang cào & trích xuất nội dung bài viết...", f"URL: {raw_url[:50]}")
            signals.emit("log", f"[1-Click] Đang trích xuất nội dung từ URL: {raw_url}")

            norm_url = normalize_url(raw_url)
            art = db.query(Article).filter(Article.normalized_url == norm_url).first()
            if not art:
                data = extract_article(raw_url)
                if not data["content"] or len(data["content"]) < 50:
                    raise ValueError("Nội dung bài viết quá ngắn hoặc không trích xuất được.")
                c_hash = hash_content(data["content"])
                now = datetime.utcnow()
                scores = calculate_news_score(now, 1, data["title"], data["content"], "Tổng hợp")

                art = Article(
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
                db.add(art)
                db.commit()
            art_id = art.id
            article_title = art.title

        signals.emit("log", f"[1-Click] Bài viết: {article_title}")

        # Step 2: AI Script Generation
        if task_id:
            from backend.workers.task_manager import task_manager
            task_manager.update_progress(task_id, 30, "AI đang biên tập kịch bản video...", "Đang gọi Gemini AI...")
        signals.emit("log", "[1-Click] Đang gọi Gemini AI để viết kịch bản...")

        script_res = ScriptWriter.generate_script_for_article(
            article_id=art_id,
            preset=preset,
            style=style
        )
        if not script_res.get("success"):
            raise RuntimeError(f"Lỗi tạo kịch bản AI: {script_res.get('error')}")

        project_id = script_res["project_id"]

        # Step 3: Fetch Images for scenes
        if task_id:
            from backend.workers.task_manager import task_manager
            task_manager.update_progress(task_id, 55, "Đang tìm & tải hình ảnh phân cảnh...", "Tìm ảnh Google/Wikimedia...")
        signals.emit("log", "[1-Click] Đang tìm kiếm & tải hình ảnh minh họa...")

        script = db.query(Script).filter(Script.project_id == project_id).first()
        scenes = db.query(Scene).filter(Scene.script_id == script.id).all()
        for sc in scenes:
            ImageSelector.auto_fetch_images_for_scene(sc.id, max_images=2)

        # Step 4: Render Video with FFmpeg
        if task_id:
            from backend.workers.task_manager import task_manager
            task_manager.update_progress(task_id, 80, "Đang lồng tiếng TTS & Render video MP4...", "FFmpeg 1080x1920 @ 30fps")
        signals.emit("log", "[1-Click] Đang tổng hợp giọng đọc và dựng video hoàn chỉnh...")

        render_res = VideoComposer.compose_video(project_id=project_id, task_id=task_id)
        if not render_res.get("success"):
            raise RuntimeError(f"Lỗi render video: {render_res.get('error')}")

        signals.emit("log", f"[1-Click] Render thành công: {render_res['video_path']}")
        return {
            "success": True,
            "project_id": project_id,
            "title": article_title,
            "video_path": render_res["video_path"],
            "duration": render_res["duration"],
            "file_size": render_res["file_size"]
        }
    finally:
        db.close()

def run_batch_production(article_ids: List[int], preset: str = "60s", style: str = "Tin tức truyền hình", task_id: str = None) -> Dict[str, Any]:
    """Execute end-to-end video production for multiple articles sequentially with rate-limit respect."""
    total_articles = len(article_ids)
    results = {
        "total": total_articles,
        "completed": 0,
        "failed": 0,
        "items": []
    }

    signals.emit("log", f"Bắt đầu quy trình sản xuất hàng loạt cho {total_articles} bài báo...")

    for idx, art_id in enumerate(article_ids):
        step_progress_start = int((idx / total_articles) * 100)
        if task_id:
            from backend.workers.task_manager import task_manager
            task_manager.update_progress(
                task_id,
                progress=step_progress_start,
                step=f"Bài [{idx+1}/{total_articles}]",
                message=f"Đang xử lý bài báo #{art_id}..."
            )

        db = SessionLocal()
        article = db.query(Article).filter(Article.id == art_id).first()
        article_title = article.title if article else f"Article #{art_id}"
        db.close()

        signals.emit("log", f"[{idx+1}/{total_articles}] Đang xử lý: {article_title[:60]}...")

        try:
            # 1. Generate Script
            script_res = ScriptWriter.generate_script_for_article(
                article_id=art_id,
                preset=preset,
                style=style
            )
            if not script_res.get("success"):
                raise RuntimeError(f"Lỗi tạo kịch bản: {script_res.get('error')}")

            project_id = script_res["project_id"]

            # Respect Gemini rate limit (sleep 2 seconds between LLM calls)
            time.sleep(2)

            # 2. Search & Download images for each scene
            db = SessionLocal()
            script = db.query(Script).filter(Script.project_id == project_id).first()
            scenes = db.query(Scene).filter(Scene.script_id == script.id).all()
            scene_ids = [s.id for s in scenes]
            db.close()

            for sc_id in scene_ids:
                ImageSelector.auto_fetch_images_for_scene(sc_id, max_images=2)
                time.sleep(1) # Small delay for image search

            # 3. Compose and Render Video
            render_res = VideoComposer.compose_video(project_id=project_id)
            if not render_res.get("success"):
                raise RuntimeError(f"Lỗi render video: {render_res.get('error')}")

            results["completed"] += 1
            results["items"].append({
                "article_id": art_id,
                "title": article_title,
                "project_id": project_id,
                "status": "completed",
                "video_path": render_res["video_path"],
                "duration": render_res["duration"]
            })
            signals.emit("log", f"[{idx+1}/{total_articles}] Hoàn tất video: {render_res['video_path']}")
        except Exception as e:
            logger.error(f"Failed batch item #{art_id}: {e}", exc_info=True)
            results["failed"] += 1
            results["items"].append({
                "article_id": art_id,
                "title": article_title,
                "status": "failed",
                "error": str(e)
            })
            signals.emit("log", f"[{idx+1}/{total_articles}] Thất bại bài #{art_id}: {e}")

    signals.emit("log", f"Hoàn tất đợt sản xuất hàng loạt: Thành công {results['completed']}, Thất bại {results['failed']}.")
    return results
