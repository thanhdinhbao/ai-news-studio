import os
import shutil
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"
DOWNLOADS_DIR = DATA_DIR / "downloads"
IMAGES_DIR = DATA_DIR / "images"
AUDIO_DIR = DATA_DIR / "audio"
VIDEOS_DIR = DATA_DIR / "videos"
LOGS_DIR = DATA_DIR / "logs"
ASSETS_DIR = BASE_DIR / "frontend" / "assets"
DB_PATH = DATA_DIR / "database.db"

# Ensure all essential directories exist
for folder in [DATA_DIR, PROJECTS_DIR, DOWNLOADS_DIR, IMAGES_DIR, AUDIO_DIR, VIDEOS_DIR, LOGS_DIR, ASSETS_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# FFmpeg Detection
FFMPEG_BINARY = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE_BINARY = shutil.which("ffprobe") or "ffprobe"

# Default RSS Feeds
DEFAULT_RSS_FEEDS = [
    {"name": "VnExpress Tin Mới", "url": "https://vnexpress.net/rss/tin-moi-nhat.rss", "category": "Tổng hợp", "enabled": True},
    {"name": "VnExpress Thế Giới", "url": "https://vnexpress.net/rss/the-gioi.rss", "category": "Thế giới", "enabled": True},
    {"name": "VnExpress Số Hóa", "url": "https://vnexpress.net/rss/so-hoa.rss", "category": "Công nghệ", "enabled": True},
    {"name": "VnExpress Kinh Doanh", "url": "https://vnexpress.net/rss/kinh-doanh.rss", "category": "Kinh doanh", "enabled": True},
    {"name": "Dân Trí Trang Chủ", "url": "https://dantri.com.vn/rss/home.rss", "category": "Tổng hợp", "enabled": True},
    {"name": "Tuổi Trẻ Tin Mới", "url": "https://tuoitre.vn/rss/tin-moi-nhat.rss", "category": "Tổng hợp", "enabled": True},
    {"name": "Thanh Niên Trang Chủ", "url": "https://thanhnien.vn/rss/home.rss", "category": "Tổng hợp", "enabled": True},
    {"name": "Lao Động Trang Chủ", "url": "https://laodong.vn/rss/home.rss", "category": "Tổng hợp", "enabled": True},
]

# App Metadata
APP_NAME = "AI News Video Studio"
APP_VERSION = "1.0.0"
APP_WINDOW_WIDTH = 1380
APP_WINDOW_HEIGHT = 880
