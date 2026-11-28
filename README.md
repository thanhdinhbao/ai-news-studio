# AI News Video Studio

> Ứng dụng Desktop tự động thu thập tin tức từ các báo điện tử Việt Nam, biên tập kịch bản video ngắn bằng AI (Gemini), tự động tìm ảnh minh họa, tổng hợp giọng đọc tiếng Việt (Edge-TTS / VieNeu-TTS) và dựng video hoàn chỉnh chuẩn 9:16 (TikTok / YouTube Shorts / Reels) bằng FFmpeg.

---

## 1. TÍNH NĂNG NỔI BẬT

- **Thu thập tin tức đa nguồn (RSS Collector):** Tự động đọc RSS 2.0 & Atom từ VnExpress, Dân Trí, Tuổi Trẻ, Thanh Niên, Lao Động, v.v. Khử trùng URL, chống trùng lặp theo SHA-256 nội dung.
- **Thuật toán News Score:** Đánh giá độ hot dựa trên thời gian đăng (Recency 30%), tin đa nguồn đồng thời đưa tin (Cross-Source 30%), mức độ ảnh hưởng của chủ đề (Topic Relevance 20%), độ hoàn chỉnh (Completeness 10%) và sở thích người dùng (User Interest 10%).
- **Import URL hàng loạt:** Hỗ trợ nhập danh sách URL bài báo bất kỳ (dán trực tiếp, file TXT, file CSV) để cào sạch bài viết (loại bỏ quảng cáo, rác HTML).
- **AI Script Writer:** Tích hợp cả 2 adapter:
  - **Google Gemini Official API** (`google-genai`): Tốc độ cao, ổn định (khuyên dùng).
  - **Gemini WebAPI** (`gemini-webapi` từ HanaokaYuzu/Gemini-API): Dành cho tài khoản trình duyệt với `__Secure-1PSID`.
  - Hỗ trợ các preset: 30s, 60s, 90s, 120s; các phong cách: Tin tức truyền hình, Chính luận, Trẻ trung, Công nghệ.
  - Cho phép sửa trực tiếp kịch bản, viết lại từng phân cảnh (scene), khóa cảnh không muốn AI thay đổi.
- **Kho hình ảnh thông minh:**
  - Tự động sinh từ khóa tìm kiếm ảnh theo từng phân cảnh.
  - Hỗ trợ Google Custom Search API hoặc kho ảnh công cộng an toàn.
  - Tự động crop thông minh theo tỷ lệ chuẩn 9:16 (1080x1920) với nền mờ nghệ thuật.
- **Hệ thống TTS Studio:**
  - **Microsoft Edge TTS:** Giọng đọc Việt ngữ tự nhiên Hoài My (Nữ) và Nam Minh (Nam), điều chỉnh tốc độ đọc, pitch và volume.
  - **VieNeu-TTS (pnnbao97/VieNeu-TTS):** Engine TTS thế hệ mới chạy cục bộ với các preset giọng phong phú (Mai Anh, Xuân Vĩnh, Trúc Ly, Thiện Minh...) và voice cloning.
  - Caching âm thanh tự động theo hash văn bản để tránh tái tạo lãng phí.
- **Video Composer (FFmpeg Engine):**
  - Render chuẩn 1080x1920 (9:16) @ 30fps H.264/AAC MP4.
  - Hiệu ứng chuyển động Ken Burns (zoom-in, zoom-out tinh tế).
  - Tự động tạo phụ đề nghệ thuật (ASS Subtitle) khớp chính xác với giọng đọc, highlight từ khóa màu vàng nổi bật.
  - Lồng nhạc nền và tự động ducking âm lượng khi có lời bình.
- **Sản xuất hàng loạt (Batch Processing):**
  - Xử lý pipeline tự động nhiều bài viết cùng lúc: Cào nội dung -> Tạo kịch bản -> Tải ảnh -> Sinh audio -> Tạo phụ đề -> Render video.
  - Điều tiết tốc độ gọi API tránh rate-limit.
  - Hiển thị tiến độ và console log thời gian thực.
- **Giao diện Desktop hiện đại (PyWebView):** Không dùng React/Vue, thiết kế giao diện AI Studio chuyên nghiệp bằng HTML5/CSS3/Vanilla JS ES6, Lucide Icons và Chart.js.

---

## 2. YÊU CẦU HỆ THỐNG

- **Hệ điều hành:** Windows 10 / Windows 11 (64-bit).
- **Python:** Python 3.12+
- **FFmpeg:** Cần cài đặt FFmpeg và có trong biến môi trường PATH (`ffmpeg -version`).

---

## 3. CÀI ĐẶT & KHỞI CHẠY

### Bước 1: Cài đặt các thư viện cần thiết
```bash
pip install -r requirements.txt
```

### Bước 2: Khởi chạy ứng dụng Desktop
```bash
python main.py
```

### Bước 3: Chạy Unit Tests kiểm tra hệ thống
```bash
python -m unittest tests/test_all_modules.py
```

---

## 4. CẤU HÌNH TRONG ỨNG DỤNG

1. Mở mục **Cài đặt** trên thanh bên trái (Sidebar).
2. **AI Provider:**
   - Chọn **Google Gemini API** và điền API Key từ [Google AI Studio](https://aistudio.google.com).
   - Hoặc chọn **Gemini WebAPI** và điền Cookie `__Secure-1PSID` từ trình duyệt.
   - Nhấn **Kiểm tra kết nối AI** để xác thực.
3. **TTS Engine:**
   - Chọn **Microsoft Edge TTS** (mặc định, không cần cấu hình thêm).
   - Hoặc chọn **VieNeu-TTS** (cần môi trường eSpeak-NG).
4. Nhấn **Lưu cài đặt**.

---

## 5. ĐÓNG GÓI THÀNH FILE EXE TRÊN WINDOWS

Ứng dụng đã được cấu hình sẵn file đặc tả PyInstaller `AI_News_Video_Studio.spec`.

Để đóng gói thành thư mục ứng dụng độc lập (One-folder):
```bash
pyinstaller AI_News_Video_Studio.spec
```

Sau khi build hoàn tất, file chạy sẽ nằm tại:
`dist/AI_News_Video_Studio/AI_News_Video_Studio.exe`

Dữ liệu của người dùng (cơ sở dữ liệu SQLite, video đã render, âm thanh và ảnh) được lưu trữ tại thư mục `data/` riêng biệt, không bị mất khi cập nhật ứng dụng.
