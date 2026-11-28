# AI NEWS VIDEO STUDIO - EXECUTION PLAN

## Phase 1: Foundation (Nền tảng & Khung ứng dụng)
- Thiết lập cấu trúc thư mục dự án và data folders (`data/database.db`, `data/projects`, v.v.).
- Khởi tạo SQLite ORM qua SQLAlchemy với đầy đủ models.
- Xây dựng TaskManager (ThreadPool bất đồng bộ) với signal logging realtime.
- Xây dựng API Bridge liên kết PyWebView và Python.
- Xây dựng giao diện Desktop Dark/Light hiện đại (HTML5/CSS3/Vanilla JS ES6, Lucide icons, Chart.js).
- Tạo `main.py` khởi chạy PyWebView và kiểm tra desktop window.

## Phase 2: RSS News Collector & Hot News Ranking
- Triển khai RSS parser hỗ trợ RSS 2.0 / Atom (VnExpress, Dân Trí, Tuổi Trẻ, Thanh Niên, Báo Mới, Lao Động).
- Crawl & Extract bài viết chuyên sâu qua Trafilatura & BeautifulSoup4 (chống SSRF, clean HTML).
- Deduplicator dựa trên URL chuẩn hóa và hash nội dung.
- Thuật toán News Score: Recency (0.30) + Cross-Source (0.30) + Topic Relevance (0.20) + Completeness (0.10) + User Interest (0.10).
- Module Import URL đơn & hàng loạt (TXT, CSV, paste list).

## Phase 3: AI Script Writer
- Tích hợp adapter Gemini:
  + Provider 1: `gemini-webapi` (`__Secure-1PSID` & `__Secure-1PSIDTS`).
  + Provider 2: Official `google-genai` (API key Google AI Studio).
- Prompt Manager sản xuất kịch bản TikTok / YouTube Shorts (30s, 60s, 90s, 120s).
- Trích xuất JSON có cấu trúc chuẩn: Title, Hook, Scenes (narration, visual description, search keywords, subtitle), Ending, Hashtags.
- Giao diện Script Editor: 2 cột (Bài gốc - Kịch bản AI), sửa scene trực tiếp, regenerate từng scene.

## Phase 4: Image Search & Asset Processor
- Google Image Search engine & fallback custom search.
- Image Downloader với kiểm tra MIME, kích thước, khử trùng URL.
- Image Processor: auto smart-crop tỷ lệ 9:16 (1080x1920) bằng Pillow.
- Giao diện Image Manager: duyệt ảnh, chọn ảnh thay thế, upload ảnh local.

## Phase 5: TTS Studio
- Edge-TTS engine: giọng Việt chuẩn (`vi-VN-HoaiMyNeural`, `vi-VN-NamMinhNeural`), tùy chỉnh Rate, Pitch, Volume.
- VieNeu-TTS engine: tích hợp qua `vieneu` library với các preset voices (`Mai Anh`, `Xuân Vĩnh`, `Trúc Ly`...), fallback khi thiếu model/eSpeak.
- TTS Manager: phát sinh audio từng scene, ghép nối audio, caching tránh tái tạo lãng phí.
- Giao diện Voice Studio: nghe thử, chọn giọng, chỉnh tốc độ.

## Phase 6: Video Composer & FFmpeg Engine
- FFmpeg engine: render video 1080x1920 9:16 @ 30fps.
- Ken Burns effect (zoom/pan tinh tế cho ảnh tĩnh).
- Chuyển cảnh mềm (xfade).
- Subtitle generator (tự động căn thời gian theo narration audio, phong cách ASS / Highlight từ khóa).
- Audio mixing: voice-over + background music + auto ducking.
- 4 Templates: News Modern, Breaking News, Minimal News, Tech News.

## Phase 7: Batch Processing & Video Library
- Pipeline tự động: Article -> Script -> Images -> Audio -> Subtitles -> MP4 Video.
- Task Queue kiểm soát concurrency, retry backoff, resume khi ngắt quãng.
- Realtime progress & terminal log view trên UI.
- Video Library: xem lại video đã render, mở thư mục, chia sẻ.

## Phase 8: Hardening & Packaging
- Unit tests cho các module chính.
- Script build PyInstaller tạo file EXE Windows x64.
- Tài liệu hướng dẫn sử dụng và cấu hình.
