import json
from typing import Dict, Any, List
from backend.database import SessionLocal
from backend.models import Scene, SceneImage
from backend.images.google_image_search import GoogleImageSearch
from backend.images.image_downloader import download_image
from backend.images.image_processor import process_and_crop_image, generate_fallback_news_card
from backend.utils.logger import get_logger

logger = get_logger("image_selector")

class ImageSelector:
    @staticmethod
    def auto_fetch_images_for_scene(scene_id: int, max_images: int = 3) -> Dict[str, Any]:
        """Search, download, and crop images for a scene, selecting the first valid one."""
        db = SessionLocal()
        try:
            scene = db.query(Scene).filter(Scene.id == scene_id).first()
            if not scene:
                return {"success": False, "error": "Không tìm thấy scene."}

            keywords = json.loads(scene.search_keywords_json) if scene.search_keywords_json else []
            query = keywords[0] if keywords else scene.visual_description or scene.narration[:50]
            logger.info(f"Auto-fetching images for scene #{scene.scene_order} with query: '{query}'")

            search_results = GoogleImageSearch.search_images(query, num_results=max_images)
            downloaded_records = []

            for idx, res in enumerate(search_results):
                dl_path = download_image(res["url"], filename_prefix=f"sc{scene.id}_{idx}")
                if dl_path:
                    crop_path = process_and_crop_image(dl_path)
                    is_selected = (idx == 0) # Select first downloaded image
                    img_rec = SceneImage(
                        scene_id=scene.id,
                        image_url=res["url"],
                        local_path=str(dl_path),
                        crop_path=str(crop_path) if crop_path else str(dl_path),
                        is_selected=is_selected,
                        license_info=res.get("license", "Fair Use"),
                        source_url=res.get("source", "")
                    )
                    db.add(img_rec)
                    db.flush()
                    downloaded_records.append(img_rec)

            # Fallback if no images succeeded
            if not downloaded_records:
                logger.warning(f"No images found or downloaded for scene #{scene.id}. Generating fallback card.")
                fallback_path = generate_fallback_news_card(scene.narration[:100], "TIN NÓNG")
                img_rec = SceneImage(
                    scene_id=scene.id,
                    image_url="local://fallback",
                    local_path=str(fallback_path),
                    crop_path=str(fallback_path),
                    is_selected=True,
                    license_info="Studio Builtin Fallback",
                    source_url="local"
                )
                db.add(img_rec)
                downloaded_records.append(img_rec)

            db.commit()
            return {
                "success": True,
                "images": [
                    {
                        "id": img.id,
                        "image_url": img.image_url,
                        "local_path": img.local_path,
                        "crop_path": img.crop_path,
                        "is_selected": img.is_selected,
                        "source": img.source_url
                    }
                    for img in downloaded_records
                ]
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error fetching images for scene #{scene_id}: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    @staticmethod
    def select_scene_image(scene_id: int, image_id: int) -> bool:
        """Mark an image as selected for the scene, unselecting others."""
        db = SessionLocal()
        try:
            images = db.query(SceneImage).filter(SceneImage.scene_id == scene_id).all()
            for img in images:
                img.is_selected = (img.id == image_id)
            db.commit()
            return True
        finally:
            db.close()
