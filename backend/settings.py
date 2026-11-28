import json
from typing import Any, Dict
from backend.database import SessionLocal
from backend.models import AppSetting
from backend.utils.logger import get_logger

logger = get_logger("settings")

DEFAULT_SETTINGS: Dict[str, Any] = {
    # AI Settings
    "ai_provider": "gemini_webapi", # or "google_genai"
    "gemini_api_key": "",
    "gemini_secure_1psid": "",
    "gemini_secure_1psidts": "",
    "ai_model": "gemini-2.5-flash",
    "ai_temperature": 0.7,
    "ai_max_tokens": 2048,
    "ai_timeout": 60,
    "ai_retry_count": 3,
    
    # TTS Settings
    "tts_engine": "edge_tts", # or "vieneu"
    "tts_voice": "vi-VN-HoaiMyNeural",
    "tts_rate": "+0%",
    "tts_pitch": "+0Hz",
    "tts_volume": "+0%",
    "vieneu_mode": "v3turbo",
    "vieneu_voice": "Mai Anh",
    
    # Image Settings
    "image_provider": "google",
    "google_custom_search_api_key": "",
    "google_custom_search_cx": "",
    "images_per_scene": 3,
    "min_image_resolution": "640x360",
    "image_aspect_ratio_preference": "portrait", # or landscape
    
    # Video Settings
    "ffmpeg_path": "ffmpeg",
    "video_resolution": "1080x1920",
    "video_fps": 30,
    "video_bitrate": "8000k",
    "default_template": "News Modern",
    "enable_bg_music": True,
    "bg_music_volume": 0.12,
    "enable_subtitles": True,
    "subtitle_font": "Arial",
    "subtitle_font_size": 22,
    "subtitle_primary_color": "&H00FFFFFF",
    "subtitle_outline_color": "&H00000000",
    
    # General
    "app_theme": "dark",
    "max_concurrent_tasks": 3,
    "auto_cleanup_days": 14,
}

class SettingsManager:
    @staticmethod
    def get(key: str, default: Any = None) -> Any:
        db = SessionLocal()
        try:
            setting = db.query(AppSetting).filter(AppSetting.key == key).first()
            if setting and setting.value is not None:
                try:
                    return json.loads(setting.value)
                except Exception:
                    return setting.value
            return DEFAULT_SETTINGS.get(key, default)
        finally:
            db.close()

    @staticmethod
    def set(key: str, value: Any, is_encrypted: bool = False):
        db = SessionLocal()
        try:
            val_str = json.dumps(value) if not isinstance(value, str) else value
            setting = db.query(AppSetting).filter(AppSetting.key == key).first()
            if setting:
                setting.value = val_str
                setting.is_encrypted = is_encrypted
            else:
                setting = AppSetting(key=key, value=val_str, is_encrypted=is_encrypted)
                db.add(setting)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error setting '{key}': {e}")
        finally:
            db.close()

    @staticmethod
    def get_all() -> Dict[str, Any]:
        db = SessionLocal()
        try:
            stored = {s.key: s.value for s in db.query(AppSetting).all()}
            result = dict(DEFAULT_SETTINGS)
            for k, v in stored.items():
                if v is not None:
                    try:
                        result[k] = json.loads(v)
                    except Exception:
                        result[k] = v
            # Mask sensitive tokens before returning to UI
            masked_result = dict(result)
            for secret_key in ["gemini_api_key", "gemini_secure_1psid", "gemini_secure_1psidts", "google_custom_search_api_key"]:
                val = masked_result.get(secret_key, "")
                if val and len(val) > 8:
                    masked_result[secret_key] = val[:4] + "..." + val[-4:]
            return masked_result
        finally:
            db.close()

    @staticmethod
    def update_all(settings_dict: Dict[str, Any]):
        db = SessionLocal()
        try:
            for k, v in settings_dict.items():
                # Avoid overwriting secrets if masked
                if isinstance(v, str) and "..." in v:
                    continue
                val_str = json.dumps(v) if not isinstance(v, str) else v
                setting = db.query(AppSetting).filter(AppSetting.key == k).first()
                if setting:
                    setting.value = val_str
                else:
                    db.add(AppSetting(key=k, value=val_str))
            db.commit()
            logger.info("Updated all application settings.")
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating settings: {e}")
            raise
        finally:
            db.close()
