import os
import json
from pathlib import Path
from typing import List, Dict, Any
from backend.tts.base_tts import BaseTTSEngine
from backend.utils.logger import get_logger

logger = get_logger("vieneu_tts")

DEFAULT_VIENEU_VOICES = [
    {"id": "Mai Anh", "name": "Mai Anh (Nữ - Bắc Bộ)", "gender": "Female", "lang": "vi"},
    {"id": "Xuân Vĩnh", "name": "Xuân Vĩnh (Nam - Bản tin)", "gender": "Male", "lang": "vi"},
    {"id": "Trúc Ly", "name": "Trúc Ly (Nữ - Nhẹ nhàng)", "gender": "Female", "lang": "vi"},
    {"id": "Thiện Minh", "name": "Thiện Minh (Nam - Trầm ấm)", "gender": "Male", "lang": "vi"},
    {"id": "Hải Đăng", "name": "Hải Đăng (Nam - Dứt khoát)", "gender": "Male", "lang": "vi"},
    {"id": "Thùy Dung", "name": "Thùy Dung (Nữ - Thời sự)", "gender": "Female", "lang": "vi"},
    {"id": "Ngọc Huyền", "name": "Ngọc Huyền (Nữ - Truyền thanh)", "gender": "Female", "lang": "vi"},
    {"id": "Quang Sơn", "name": "Quang Sơn (Nam - Thời sự)", "gender": "Male", "lang": "vi"},
    {"id": "Minh Triết", "name": "Minh Triết (Nam - Trẻ trung)", "gender": "Male", "lang": "vi"},
    {"id": "Mỹ Duyên", "name": "Mỹ Duyên (Nữ - Truyền cảm)", "gender": "Female", "lang": "vi"}
]

class VieNeuTTSEngine(BaseTTSEngine):
    def __init__(self, mode: str = "v3turbo"):
        self.mode = mode
        self._tts_instance = None

    def get_available_voices(self) -> List[Dict[str, str]]:
        return DEFAULT_VIENEU_VOICES

    def _ensure_model(self):
        if self._tts_instance is None:
            try:
                from vieneu import Vieneu
                logger.info(f"Initializing VieNeu-TTS in mode '{self.mode}'...")
                self._tts_instance = Vieneu(mode=self.mode)
            except Exception as e:
                logger.error(f"Failed to load VieNeu-TTS: {e}")
                raise RuntimeError(
                    f"VieNeu-TTS chưa sẵn sàng: {e}. Vui lòng đảm bảo đã cài đặt eSpeak-NG và tải weights model, hoặc chuyển sang Edge-TTS trong Cài đặt."
                )

    def synthesize(self, text: str, output_path: Path, voice: str = "Mai Anh", rate: str = "+0%", pitch: str = "+0Hz", volume: str = "+0%") -> Path:
        """Synthesize using VieNeu-TTS v3."""
        if not text or not text.strip():
            raise ValueError("Văn bản đọc trống.")

        self._ensure_model()
        logger.info(f"Synthesizing with VieNeu-TTS (voice='{voice}', mode='{self.mode}')...")
        
        # infer and save
        audio = self._tts_instance.infer(text=text.strip(), voice=voice)
        self._tts_instance.save(audio, str(output_path))
        return output_path
