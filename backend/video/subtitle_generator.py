import re
from pathlib import Path
from typing import List, Dict, Any

ASS_HEADER_TEMPLATE = """[Script Info]
Title: AI News Video Subtitles
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: None
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{primary_color},&H000000FF,{outline_color},&H80000000,-1,0,0,0,100,100,0,0,1,3.5,1.5,2,60,60,{margin_v},1
Style: Breaking,{font_name},{font_size},&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4.0,2.0,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def format_ass_time(seconds: float) -> str:
    """Format seconds into ASS timestamp H:MM:SS.cc"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs == 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def split_text_into_chunks(text: str, max_words: int = 7) -> List[str]:
    """Break long narration into bite-sized subtitle lines."""
    words = text.strip().split()
    chunks = []
    curr = []
    for w in words:
        curr.append(w)
        if len(curr) >= max_words or w.endswith((".", "!", "?", ",", ";", ":")):
            chunks.append(" ".join(curr))
            curr = []
    if curr:
        chunks.append(" ".join(curr))
    return chunks

class SubtitleGenerator:
    @staticmethod
    def generate_ass(
        scene_timings: List[Dict[str, Any]],
        output_file: Path,
        font_name: str = "Arial",
        font_size: int = 56,
        primary_color: str = "&H00FFFFFF", # White
        outline_color: str = "&H00000000", # Black outline
        margin_v: int = 340,
        style_name: str = "Default"
    ) -> Path:
        """
        Generate ASS subtitle file with word-level or chunk-level pacing.
        scene_timings is a list of:
        {
          "start_time": float,
          "duration": float,
          "text": str
        }
        """
        ass_content = ASS_HEADER_TEMPLATE.format(
            font_name=font_name,
            font_size=font_size,
            primary_color=primary_color,
            outline_color=outline_color,
            margin_v=margin_v
        )

        events = []
        for scene in scene_timings:
            start_t = scene["start_time"]
            total_dur = scene["duration"]
            raw_text = scene["text"]

            chunks = split_text_into_chunks(raw_text, max_words=6)
            if not chunks:
                continue

            chunk_dur = total_dur / len(chunks)
            for idx, chunk in enumerate(chunks):
                c_start = start_t + (idx * chunk_dur)
                c_end = c_start + chunk_dur
                start_str = format_ass_time(c_start)
                end_str = format_ass_time(c_end)
                
                # Highlight capitalized or numerical words with yellow {\c&H00FFFF&}
                formatted_chunk = re.sub(
                    r'\b([A-ZÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ0-9%]+)\b',
                    r'{\\c&H00FFFF&}\1{\\r}',
                    chunk
                )

                line = f"Dialogue: 0,{start_str},{end_str},{style_name},,0,0,0,,{formatted_chunk}"
                events.append(line)

        ass_content += "\n".join(events) + "\n"
        output_file.write_text(ass_content, encoding="utf-8")
        return output_file
