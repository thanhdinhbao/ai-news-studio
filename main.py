import sys
import webview
from pathlib import Path
from config import BASE_DIR, APP_NAME, APP_WINDOW_WIDTH, APP_WINDOW_HEIGHT
from backend.database import init_db
from backend.api_bridge import APIBridge
from backend.utils.logger import get_logger

logger = get_logger("main")

def main():
    logger.info(f"Starting {APP_NAME}...")
    
    # 1. Initialize database and seed default RSS feeds
    init_db()

    # 2. Initialize Python-JS bridge
    api_bridge = APIBridge()

    # 3. Path to frontend entrypoint
    frontend_html = BASE_DIR / "frontend" / "index.html"
    if not frontend_html.exists():
        logger.error(f"Frontend file not found: {frontend_html}")
        sys.exit(1)

    # 4. Create Desktop PyWebView Window
    window = webview.create_window(
        title=APP_NAME,
        url=str(frontend_html.resolve()),
        js_api=api_bridge,
        width=APP_WINDOW_WIDTH,
        height=APP_WINDOW_HEIGHT,
        min_size=(1024, 700),
        text_select=True,
        zoomable=True
    )

    # 5. Start GUI loop
    logger.info("Launching PyWebView desktop runtime...")
    webview.start(debug=False)
    logger.info("Application closed cleanly.")

if __name__ == "__main__":
    main()
