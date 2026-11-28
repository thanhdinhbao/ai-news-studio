import asyncio
import edge_tts
from pathlib import Path
from typing import List, Dict, Any
from backend.tts.base_tts import BaseTTSEngine
from backend.utils.logger import get_logger

logger = get_logger("edge_tts")

DEFAULT_EDGE_VOICES = [
    {"id": "vi-VN-HoaiMyNeural", "name": "Hoài My (Nữ - Truyền cảm)", "gender": "Female", "lang": "vi-VN"},
    {"id": "vi-VN-NamMinhNeural", "name": "Nam Minh (Nam - Chuyên nghiệp)", "gender": "Male", "lang": "vi-VN"}
]

class EdgeTTSEngine(BaseTTSEngine):
    def get_available_voices(self) -> List[Dict[str, str]]:
        return DEFAULT_EDGE_VOICES

    def synthesize(self, text: str, output_path: Path, voice: str = "vi-VN-HoaiMyNeural", rate: str = "+0%", pitch: str = "+0Hz", volume: str = "+0%") -> Path:
        """Generate audio using Edge TTS."""
        if not text or not text.strip():
            raise ValueError("Văn bản đọc trống.")

        async def _run():
            communicate = edge_tts.Communicate(
                text=text.strip(),
                voice=voice,
                rate=rate,
                pitch=pitch,
                volume=volume
            )
            await communicate.save(str(output_path))

        logger.info(f"Synthesizing {len(text)} chars with Edge-TTS voice '{voice}'...")
        asyncio.run(_run())
        return output_path
