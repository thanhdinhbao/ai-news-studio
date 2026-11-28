import json
from typing import Dict, Any

PRESET_CONFIGS = {
    "30s": {"duration": 30, "scenes": 3, "words": "70-80 từ"},
    "60s": {"duration": 60, "scenes": 5, "words": "140-160 từ"},
    "90s": {"duration": 90, "scenes": 7, "words": "210-230 từ"},
    "120s": {"duration": 120, "scenes": 9, "words": "280-310 từ"},
}

STYLE_PROMPTS = {
    "Chính luận": "Giọng điệu nghiêm túc, trang trọng, chuẩn mực thời sự quốc gia, từ ngữ chính xác, không dùng tiếng lóng.",
    "Tin tức truyền hình": "Phong cách người dẫn chương trình thời sự đài truyền hình (VTV/HTV), dứt khoát, chuyên nghiệp, khách quan.",
    "Trẻ trung": "Năng động, cuốn hút, nhịp điệu nhanh, phong cách sáng tạo nội dung TikTok/Reels hiện đại nhưng lịch sự.",
    "Công nghệ": "Sắc bén, nhấn mạnh các thông số kỹ thuật, tính năng đột phá, tác động của xu hướng công nghệ.",
    "Trung lập": "Khách quan tuyệt đối, trích dẫn rõ nguồn, phản ánh đa chiều, không thiên vị hay cảm tính.",
    "Phân tích chuyên sâu": "Tập trung giải thích nguyên nhân, bối cảnh, tác động và hệ quả dài hạn của sự kiện."
}

SYSTEM_INSTRUCTION = """
Bạn là một biên tập viên tin tức truyền hình và chuyên gia sản xuất video ngắn (TikTok, YouTube Shorts, Facebook Reels) hàng đầu Việt Nam.
Nhiệm vụ của bạn là tiếp nhận thông tin bài báo thực tế và biên tập thành một kịch bản video ngắn hoàn hảo.

CÁC NGUYÊN TẮC CỐT LÕI (BẮT BUỘC TUÂN THỦ):
1. TUYỆT ĐỐI KHÔNG BỊA ĐẶT SỰ KIỆN: Chỉ sử dụng các dữ kiện, con số, tên người, địa danh có trong bài báo nguồn.
2. KHÔNG SUY DIỄN THÀNH SỰ THẬT: Phân biệt rõ thông tin đã xác nhận và thông tin đang được điều tra / nghi vấn.
3. KHÔNG GIẬT TÍT SAI LỆCH: Hook mở đầu phải cuốn hút nhưng hoàn toàn trung thực với nội dung.
4. NGÔN NGỮ: Tiếng Việt chuẩn mực, câu từ ngắn gọn, tiết tấu rõ ràng, ngắt nghỉ hợp lý để đọc diễn cảm.
5. CẤU TRÚC JSON: Đầu ra BẮT BUỘC là duy nhất một khối JSON hợp lệ, không bọc markdown giải thích ngoài lề.

MẪU JSON ĐẦU RA BẮT BUỘC:
{
  "title": "Tiêu đề video ngắn gọn, giật hút",
  "hook": "Câu mở đầu 3 giây gây chú ý mạnh",
  "category": "Chuyên mục",
  "duration": 60,
  "narration": "Toàn bộ bài đọc xuyên suốt video",
  "scenes": [
    {
      "scene_id": 1,
      "duration": 5,
      "narration": "Lời đọc cho cảnh 1",
      "visual_description": "Mô tả chi tiết hình ảnh cần hiển thị (bằng tiếng Anh và tiếng Việt)",
      "search_keywords": ["Từ khóa tiếng Anh hoặc tiếng Việt tìm ảnh trên Google Images"],
      "subtitle": "Nội dung phụ đề khớp với lời đọc cảnh 1"
    }
  ],
  "ending": "Câu kết kêu gọi theo dõi hoặc tổng kết bài học",
  "hashtags": ["#tintuc", "#thoisu", "#trend"],
  "sources": [
    {
      "name": "Tên báo nguồn",
      "url": "URL bài viết"
    }
  ]
}
"""

class PromptManager:
    @staticmethod
    def build_script_prompt(
        title: str,
        content: str,
        source_name: str,
        source_url: str,
        published_at: str,
        preset: str = "60s",
        style: str = "Tin tức truyền hình"
    ) -> str:
        cfg = PRESET_CONFIGS.get(preset, PRESET_CONFIGS["60s"])
        style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS["Tin tức truyền hình"])

        prompt = f"""{SYSTEM_INSTRUCTION}

THÔNG TIN BÀI BÁO GỐC:
- Tiêu đề: {title}
- Nguồn: {source_name} ({source_url})
- Ngày đăng: {published_at}
- Nội dung trích xuất:
\"\"\"
{content[:4000]}
\"\"\"

YÊU CẦU CỤ THỂ CHO KỊCH BẢN NÀY:
- Thời lượng mục tiêu: {cfg['duration']} giây.
- Số lượng phân cảnh (scenes): khoảng {cfg['scenes']} cảnh.
- Độ dài lời đọc: xấp xỉ {cfg['words']}.
- Phong cách thể hiện: {style} ({style_desc}).
- Hãy tạo danh sách search_keywords cho mỗi cảnh thật chính xác để tìm ảnh minh họa trên Google Images.

Hãy trả về duy nhất chuỗi JSON hợp lệ. Bắt đầu bằng {{ và kết thúc bằng }}.
"""
        return prompt

    @staticmethod
    def build_scene_regen_prompt(
        article_title: str,
        article_content: str,
        scene_id: int,
        context_narration: str,
        current_scene: Dict[str, Any],
        style: str = "Tin tức truyền hình"
    ) -> str:
        prompt = f"""
Bạn là biên tập viên tin tức video ngắn. Hãy viết lại duy nhất phân cảnh số {scene_id} cho video về: "{article_title}".
Phong cách: {style}.

Bối cảnh lời đọc trước và sau phân cảnh này:
{context_narration}

Nội dung phân cảnh hiện tại cần sửa đổi:
- Lời đọc cũ: {current_scene.get('narration', '')}
- Mô tả hình ảnh cũ: {current_scene.get('visual_description', '')}

Hãy viết lại phân cảnh này hấp dẫn hơn, ngắn gọn và trả về DUY NHẤT một đối tượng JSON:
{{
  "scene_id": {scene_id},
  "duration": {current_scene.get('duration', 5)},
  "narration": "Lời đọc mới",
  "visual_description": "Mô tả hình ảnh mới",
  "search_keywords": ["Từ khóa tìm ảnh mới"],
  "subtitle": "Phụ đề mới"
}}
"""
        return prompt
