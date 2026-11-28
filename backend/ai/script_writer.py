import json
import re
import uuid
from typing import Dict, Any, Optional
from backend.database import SessionLocal
from backend.models import Project, Script, Scene, Article
from backend.ai.gemini_client import get_ai_client
from backend.ai.prompt_manager import PromptManager
from backend.utils.logger import get_logger

logger = get_logger("script_writer")

def clean_json_response(raw_text: str) -> str:
    """Strip markdown code fence ```json ... ``` and leading/trailing whitespace."""
    text = raw_text.strip()
    match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
    if match:
        text = match.group(1).strip()
    else:
        # Fallback to finding first '{' and last '}'
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1:
            text = text[start:end+1]
    return text

def parse_and_validate_script_json(json_str: str) -> Dict[str, Any]:
    """Parse JSON and ensure all mandatory keys are present."""
    data = json.loads(json_str)
    required = ["title", "hook", "narration", "scenes"]
    for key in required:
        if key not in data:
            raise ValueError(f"Dữ liệu kịch bản thiếu trường bắt buộc: '{key}'")
    
    if not isinstance(data["scenes"], list) or len(data["scenes"]) == 0:
        raise ValueError("Kịch bản phải có ít nhất 1 phân cảnh (scenes).")

    for idx, sc in enumerate(data["scenes"]):
        sc["scene_id"] = idx + 1
        if "duration" not in sc or not sc["duration"]:
            sc["duration"] = 5.0
        if "subtitle" not in sc or not sc["subtitle"]:
            sc["subtitle"] = sc.get("narration", "")
        if "search_keywords" not in sc or not isinstance(sc["search_keywords"], list):
            sc["search_keywords"] = [data.get("title", "Vietnam news")]

    return data

class ScriptWriter:
    @staticmethod
    def generate_script_for_article(
        article_id: int,
        preset: str = "60s",
        style: str = "Tin tức truyền hình",
        project_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Call AI to generate video script, validate, and save to DB."""
        db = SessionLocal()
        try:
            article = db.query(Article).filter(Article.id == article_id).first()
            if not article:
                raise ValueError(f"Không tìm thấy bài báo với ID {article_id}")

            ai_client = get_ai_client()
            prompt = PromptManager.build_script_prompt(
                title=article.title,
                content=article.content,
                source_name=article.source_name,
                source_url=article.url,
                published_at=article.published_at.strftime("%d/%m/%Y") if article.published_at else "",
                preset=preset,
                style=style
            )

            logger.info(f"Generating AI script for article #{article.id}...")
            raw_response = ai_client.generate_text(prompt, temperature=0.7)
            cleaned_json = clean_json_response(raw_response)
            script_data = parse_and_validate_script_json(cleaned_json)

            # Create or update project
            if not project_id:
                project_id = str(uuid.uuid4())
                project = Project(
                    id=project_id,
                    title=script_data["title"],
                    article_id=article.id,
                    status="script_ready",
                    duration=float(script_data.get("duration", 60))
                )
                db.add(project)
            else:
                project = db.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.title = script_data["title"]
                    project.status = "script_ready"

            # Remove old scripts if existing
            old_scripts = db.query(Script).filter(Script.project_id == project_id).all()
            for os_item in old_scripts:
                db.delete(os_item)

            db_script = Script(
                project_id=project_id,
                title=script_data["title"],
                hook=script_data.get("hook", ""),
                ending=script_data.get("ending", ""),
                narration=script_data.get("narration", ""),
                category=script_data.get("category", article.category),
                duration=int(script_data.get("duration", 60)),
                hashtags_json=json.dumps(script_data.get("hashtags", []), ensure_ascii=False),
                sources_json=json.dumps(script_data.get("sources", [{"name": article.source_name, "url": article.url}]), ensure_ascii=False),
                raw_json=cleaned_json
            )
            db.add(db_script)
            db.flush()

            for idx, sc in enumerate(script_data["scenes"]):
                db_scene = Scene(
                    script_id=db_script.id,
                    scene_order=idx + 1,
                    duration=float(sc.get("duration", 5.0)),
                    narration=sc.get("narration", ""),
                    visual_description=sc.get("visual_description", ""),
                    search_keywords_json=json.dumps(sc.get("search_keywords", []), ensure_ascii=False),
                    subtitle=sc.get("subtitle", sc.get("narration", ""))
                )
                db.add(db_scene)

            db.commit()
            logger.info(f"Script generated successfully for project {project_id}")
            return {
                "success": True,
                "project_id": project_id,
                "script_id": db_script.id,
                "data": script_data
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to generate script: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    @staticmethod
    def regenerate_scene(scene_id: int) -> Dict[str, Any]:
        """Regenerate a single scene with AI."""
        db = SessionLocal()
        try:
            scene = db.query(Scene).filter(Scene.id == scene_id).first()
            if not scene:
                return {"success": False, "error": "Không tìm thấy phân cảnh"}
            if scene.is_locked:
                return {"success": False, "error": "Phân cảnh này đã bị khóa."}

            script = scene.script
            project = script.project
            article = project.article

            all_scenes = db.query(Scene).filter(Scene.script_id == script.id).order_by(Scene.scene_order).all()
            context_narration = " ".join([s.narration for s in all_scenes if s.id != scene.id])

            ai_client = get_ai_client()
            prompt = PromptManager.build_scene_regen_prompt(
                article_title=article.title if article else script.title,
                article_content=article.content if article else script.narration,
                scene_id=scene.scene_order,
                context_narration=context_narration,
                current_scene={
                    "narration": scene.narration,
                    "visual_description": scene.visual_description,
                    "duration": scene.duration
                }
            )

            raw = ai_client.generate_text(prompt, temperature=0.8)
            cleaned = clean_json_response(raw)
            data = json.loads(cleaned)

            scene.narration = data.get("narration", scene.narration)
            scene.visual_description = data.get("visual_description", scene.visual_description)
            scene.subtitle = data.get("subtitle", scene.subtitle)
            if "search_keywords" in data:
                scene.search_keywords_json = json.dumps(data["search_keywords"], ensure_ascii=False)
            db.commit()

            return {
                "success": True,
                "scene": {
                    "id": scene.id,
                    "scene_order": scene.scene_order,
                    "narration": scene.narration,
                    "visual_description": scene.visual_description,
                    "subtitle": scene.subtitle,
                    "search_keywords": json.loads(scene.search_keywords_json)
                }
            }
        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}
        finally:
            db.close()
