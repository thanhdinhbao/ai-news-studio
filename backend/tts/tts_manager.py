import hashlib
import json
import subprocess
import soundfile as sf
from pathlib import Path
from typing import Dict, Any, List, Optional
from config import AUDIO_DIR, FFMPEG_BINARY, FFPROBE_BINARY
from backend.settings import SettingsManager
from backend.tts.edge_tts_engine import EdgeTTSEngine
from backend.tts.vieneu_tts_engine import VieNeuTTSEngine
from backend.utils.logger import get_logger

logger = get_logger("tts_manager")

class TTSManager:
    @staticmethod
    def get_engines() -> List[Dict[str, Any]]:
        return [
            {
                "id": "edge_tts",
                "name": "Microsoft Edge TTS (Online - Nhanh & Ổn định)",
                "voices": EdgeTTSEngine().get_available_voices()
            },
            {
                "id": "vieneu",
                "name": "VieNeu-TTS v3 (Local AI - Giọng tự nhiên & Voice Clone)",
                "voices": VieNeuTTSEngine().get_available_voices()
            }
        ]

    @staticmethod
    def get_audio_duration(file_path: Path) -> float:
        """Accurately measure audio duration in seconds."""
        if not file_path.exists():
            return 0.0
        try:
            # 1. Soundfile check
            data, samplerate = sf.read(str(file_path))
            return len(data) / float(samplerate)
        except Exception:
            pass

        try:
            # 2. FFprobe check
            cmd = [
                FFPROBE_BINARY, "-v", "error", "-show_entries",
                "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                str(file_path)
            ]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            return float(result.stdout.strip())
        except Exception:
            return 5.0 # sensible default

    @staticmethod
    def synthesize_speech(
        text: str,
        engine_id: Optional[str] = None,
        voice: Optional[str] = None,
        rate: Optional[str] = None,
        output_prefix: str = "voice"
    ) -> Dict[str, Any]:
        """Synthesize text and return output path and duration with MD5 caching."""
        if not text or not text.strip():
            raise ValueError("Văn bản đọc không được để trống.")

        engine_id = engine_id or SettingsManager.get("tts_engine", "edge_tts")
        if engine_id == "vieneu":
            voice = voice or SettingsManager.get("vieneu_voice", "Mai Anh")
        else:
            voice = voice or SettingsManager.get("tts_voice", "vi-VN-HoaiMyNeural")
            
        rate = rate or SettingsManager.get("tts_rate", "+0%")

        # MD5 Cache check
        cache_key = hashlib.md5(f"{engine_id}_{voice}_{rate}_{text.strip()}".encode("utf-8")).hexdigest()
        ext = ".wav" if engine_id == "vieneu" else ".mp3"
        cached_file = AUDIO_DIR / f"{output_prefix}_{cache_key[:12]}{ext}"

        if cached_file.exists() and cached_file.stat().st_size > 1024:
            duration = TTSManager.get_audio_duration(cached_file)
            logger.info(f"Using cached audio: {cached_file.name} ({duration:.2f}s)")
            return {
                "file_path": str(cached_file),
                "duration": duration,
                "is_cached": True
            }

        # Synthesize fresh
        if engine_id == "vieneu":
            mode = SettingsManager.get("vieneu_mode", "v3turbo")
            engine = VieNeuTTSEngine(mode=mode)
            engine.synthesize(text, cached_file, voice=voice)
        else:
            engine = EdgeTTSEngine()
            engine.synthesize(text, cached_file, voice=voice, rate=rate)

        duration = TTSManager.get_audio_duration(cached_file)
        logger.info(f"Synthesized new audio: {cached_file.name} ({duration:.2f}s)")
        return {
            "file_path": str(cached_file),
            "duration": duration,
            "is_cached": False
        }
