import subprocess
from pathlib import Path
from typing import List, Optional
from config import FFMPEG_BINARY, FFPROBE_BINARY
from backend.utils.logger import get_logger

logger = get_logger("ffmpeg_engine")

class FFmpegEngine:
    @staticmethod
    def run_command(args: List[str], timeout: int = 300) -> bool:
        """Execute FFmpeg CLI command with logging and timeout protection."""
        full_cmd = [FFMPEG_BINARY, "-y", "-hide_banner"] + args
        cmd_str = " ".join(full_cmd)
        logger.info(f"Executing FFmpeg: {cmd_str[:250]}...")

        try:
            process = subprocess.Popen(
                full_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace"
            )
            stdout, stderr = process.communicate(timeout=timeout)
            if process.returncode != 0:
                logger.error(f"FFmpeg failed with code {process.returncode}:\n{stderr[-1000:]}")
                raise RuntimeError(f"Lỗi FFmpeg: {stderr[-500:]}")
            return True
        except subprocess.TimeoutExpired:
            process.kill()
            logger.error("FFmpeg process timed out.")
            raise TimeoutError("Quá trình render FFmpeg vượt quá thời gian cho phép.")
        except Exception as e:
            logger.error(f"FFmpeg execution error: {e}")
            raise
