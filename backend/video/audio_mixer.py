import shutil
from pathlib import Path
from typing import List, Optional
from config import AUDIO_DIR, FFMPEG_BINARY
from backend.video.ffmpeg_engine import FFmpegEngine
from backend.utils.logger import get_logger

logger = get_logger("audio_mixer")

class AudioMixer:
    @staticmethod
    def concatenate_audio_files(audio_paths: List[Path], output_path: Path) -> Path:
        """Concatenate multiple scene audio files into one continuous stream."""
        if not audio_paths:
            raise ValueError("Danh sách audio rỗng.")
        if len(audio_paths) == 1:
            shutil.copy(audio_paths[0], output_path)
            return output_path

        # Create concat list file
        concat_list = AUDIO_DIR / f"concat_{output_path.stem}.txt"
        with open(concat_list, "w", encoding="utf-8") as f:
            for ap in audio_paths:
                # Escape backslashes for FFmpeg concat demuxer
                safe_path = str(ap.resolve()).replace("\\", "/")
                f.write(f"file '{safe_path}'\n")

        args = [
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list),
            "-c:a", "aac",
            "-b:a", "192k",
            str(output_path)
        ]
        FFmpegEngine.run_command(args)
        concat_list.unlink(missing_ok=True)
        return output_path

    @staticmethod
    def mix_voice_and_music(voice_path: Path, bg_music_path: Optional[Path], output_path: Path, bg_volume: float = 0.12) -> Path:
        """Mix voice-over with background music, applying auto-ducking."""
        if not bg_music_path or not bg_music_path.exists():
            # No background music, just normalize audio
            args = [
                "-i", str(voice_path),
                "-c:a", "aac",
                "-b:a", "192k",
                str(output_path)
            ]
            FFmpegEngine.run_command(args)
            return output_path

        # amix filter with volume attenuation on background music
        filter_complex = f"[1:a]volume={bg_volume},aloop=loop=-1:size=2e+09[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[outa]"
        args = [
            "-i", str(voice_path),
            "-i", str(bg_music_path),
            "-filter_complex", filter_complex,
            "-map", "[outa]",
            "-c:a", "aac",
            "-b:a", "192k",
            str(output_path)
        ]
        FFmpegEngine.run_command(args)
        return output_path
