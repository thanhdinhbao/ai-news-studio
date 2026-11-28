# AI NEWS VIDEO STUDIO - PROJECT ARCHITECTURE

## 1. System Overview
**AI News Video Studio** là ứng dụng desktop chạy trên nền tảng **PyWebView** (kết hợp Python 3.12+ backend và HTML5/CSS3/Vanilla JS ES6+ frontend), sử dụng kiến trúc bất đồng bộ (Thread-based Task Queue), SQLite ORM (SQLAlchemy) và FFmpeg đa phương tiện.

```
+-----------------------------------------------------------------------+
|                    PyWebView Desktop UI (Chromium / WebView2)         |
|  [Sidebar Navigation] [Dashboard] [News RSS] [Import URLs] [Editor]   |
|  [Voice Studio] [Video Composer] [Batch Renderer] [Settings]          |
+-----------------------------------------------------------------------+
                                  |  JSON-RPC API Bridge
                                  v
+-----------------------------------------------------------------------+
|                 Backend API Bridge (backend/api_bridge.py)            |
+-----------------------------------------------------------------------+
         |                       |                         |
         v                       v                         v
+------------------+   +-------------------+    +----------------------+
| Task Queue / Mgr |   | SQLite Database   |    | Settings / Config    |
| (ThreadPool)     |   | (SQLAlchemy ORM)  |    | (JSON & Encrypted)   |
+------------------+   +-------------------+    +----------------------+
         |
         +-------------> News Collector (feedparser, trafilatura)
         |
         +-------------> Hot News Engine (Multi-factor Ranking)
         |
         +-------------> AI Script Writer (Gemini-API / Google GenAI Adapter)
         |
         +-------------> Image Engine (Google / Custom Search + Smart Crop)
         |
         +-------------> TTS Engine (Edge-TTS & VieNeu-TTS v3 Turbo/Nano)
         |
         +-------------> Video Composer (FFmpeg 9:16 Ken Burns + ASS Subtitles)
```

## 2. Directory Layout
```
AI-News-Video-Studio/
├── main.py
├── config.py
├── requirements.txt
├── PROJECT_PLAN.md
├── ARCHITECTURE.md
├── backend/
│   ├── api_bridge.py
│   ├── database.py
│   ├── models.py
│   ├── settings.py
│   ├── rss/
│   │   ├── rss_manager.py
│   │   ├── rss_parser.py
│   │   ├── news_collector.py
│   │   └── deduplicator.py
│   ├── news/
│   │   ├── article_extractor.py
│   │   ├── article_cleaner.py
│   │   ├── news_ranker.py
│   │   └── hot_news.py
│   ├── ai/
│   │   ├── base_client.py
│   │   ├── gemini_client.py
│   │   ├── prompt_manager.py
│   │   ├── script_writer.py
│   │   ├── fact_checker.py
│   │   └── title_generator.py
│   ├── images/
│   │   ├── google_image_search.py
│   │   ├── image_downloader.py
│   │   ├── image_selector.py
│   │   └── image_processor.py
│   ├── tts/
│   │   ├── base_tts.py
│   │   ├── tts_manager.py
│   │   ├── edge_tts_engine.py
│   │   └── vienen_tts_engine.py
│   ├── video/
│   │   ├── ffmpeg_engine.py
│   │   ├── video_composer.py
│   │   ├── subtitle_generator.py
│   │   ├── audio_mixer.py
│   │   └── transitions.py
│   ├── workers/
│   │   ├── signals.py
│   │   ├── task_manager.py
│   │   ├── news_worker.py
│   │   └── video_worker.py
│   └── utils/
│       ├── logger.py
│       ├── file_utils.py
│       └── network.py
├── frontend/
│   ├── index.html
│   ├── css/
│   │   ├── style.css
│   │   └── components.css
│   ├── js/
│   │   ├── bridge.js
│   │   ├── app.js
│   │   ├── dashboard.js
│   │   ├── news.js
│   │   ├── editor.js
│   │   ├── voice.js
│   │   ├── video.js
│   │   ├── batch.js
│   │   └── settings.js
│   └── assets/
└── data/
    ├── database.db
    ├── projects/
    ├── downloads/
    ├── images/
    ├── audio/
    ├── videos/
    └── logs/
```

## 3. Storage & Schema
- `rss_sources`: Quản lý danh sách RSS, status, category, fetch count.
- `articles`: Lưu trữ bài viết đã trích xuất, normalized URL, content hash, category, metrics.
- `projects`: Dự án video gắn với bài viết hoặc custom script.
- `scripts`: Kịch bản video dạng JSON, hook, duration, presets.
- `scenes`: Chi tiết phân cảnh (narration, visual_desc, search_keywords, subtitle, duration).
- `scene_images`: Hình ảnh tải về cho từng scene, source url, license info, crop path.
- `audio_files`: File audio tổng hợp (từng scene & merged voice-over).
- `video_files`: File MP4 render hoàn thiện.
- `tasks`: Quản lý background tasks, tiến độ %, status, error log.
- `app_settings`: Cấu hình hệ thống.
