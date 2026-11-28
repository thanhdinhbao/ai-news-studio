import math
import uuid
from pathlib import Path
from PIL import Image, ImageFilter, ImageDraw, ImageFont
from typing import Tuple, Optional
from config import IMAGES_DIR
from backend.utils.logger import get_logger

logger = get_logger("image_processor")

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
TARGET_ASPECT = TARGET_WIDTH / TARGET_HEIGHT # 9:16 = 0.5625

def process_and_crop_image(image_path: Path, output_prefix: str = "crop_9_16") -> Optional[Path]:
    """
    Format image to 1080x1920 (9:16).
    If landscape/square: creates a stylish blurred background with center image overlay.
    If portrait: center-crops cleanly to 9:16 ratio without distortion.
    """
    if not image_path.exists():
        return None

    try:
        with Image.open(image_path) as img:
            img = img.convert("RGB")
            orig_w, orig_h = img.size
            orig_aspect = orig_w / orig_h

            out_filename = f"{output_prefix}_{image_path.stem}.jpg"
            out_path = IMAGES_DIR / out_filename

            # Canvas 1080x1920
            canvas = Image.new("RGB", (TARGET_WIDTH, TARGET_HEIGHT), (15, 18, 25))

            if orig_aspect < 0.65:
                # Naturally portrait: scale to fill 1080x1920 and center crop
                scale = max(TARGET_WIDTH / orig_w, TARGET_HEIGHT / orig_h)
                new_w = int(orig_w * scale)
                new_h = int(orig_h * scale)
                resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                
                left = (new_w - TARGET_WIDTH) // 2
                top = (new_h - TARGET_HEIGHT) // 2
                cropped = resized.crop((left, top, left + TARGET_WIDTH, top + TARGET_HEIGHT))
                cropped.save(out_path, "JPEG", quality=92)
            else:
                # Landscape or square: blurred background fill + centered sharp image
                bg_scale = max(TARGET_WIDTH / orig_w, TARGET_HEIGHT / orig_h)
                bg_w = int(orig_w * bg_scale)
                bg_h = int(orig_h * bg_scale)
                bg = img.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
                bg_left = (bg_w - TARGET_WIDTH) // 2
                bg_top = (bg_h - TARGET_HEIGHT) // 2
                bg_cropped = bg.crop((bg_left, bg_top, bg_left + TARGET_WIDTH, bg_top + TARGET_HEIGHT))
                # Apply heavy Gaussian blur to background
                bg_blurred = bg_cropped.filter(ImageFilter.GaussianBlur(radius=30))
                # Darken background slightly
                dark_overlay = Image.new("RGBA", (TARGET_WIDTH, TARGET_HEIGHT), (0, 0, 0, 90))
                bg_blurred.paste(dark_overlay, (0, 0), dark_overlay)

                # Center foreground image
                fg_scale = min(TARGET_WIDTH / orig_w, (TARGET_HEIGHT * 0.65) / orig_h)
                fg_w = int(orig_w * fg_scale)
                fg_h = int(orig_h * fg_scale)
                fg = img.resize((fg_w, fg_h), Image.Resampling.LANCZOS)

                paste_x = (TARGET_WIDTH - fg_w) // 2
                paste_y = (TARGET_HEIGHT - fg_h) // 2

                bg_blurred.paste(fg, (paste_x, paste_y))
                bg_blurred.save(out_path, "JPEG", quality=92)

            logger.info(f"Processed 9:16 image saved to: {out_path.name}")
            return out_path
    except Exception as e:
        logger.error(f"Error processing image {image_path}: {e}")
        return None

def generate_fallback_news_card(title: str, category: str = "TIN TỨC") -> Path:
    """Generate a clean dark-themed placeholder news background if no image is available."""
    out_filename = f"fallback_{uuid.uuid4().hex[:8]}.jpg"
    out_path = IMAGES_DIR / out_filename

    img = Image.new("RGB", (TARGET_WIDTH, TARGET_HEIGHT), (18, 22, 32))
    draw = ImageDraw.Draw(img)

    # Decorative header banner
    draw.rectangle([(60, 200), (400, 260)], fill=(220, 38, 38))
    # Category badge
    draw.text((80, 215), category.upper(), fill=(255, 255, 255))

    # Center card box
    draw.rectangle([(60, 350), (1020, 1400)], fill=(28, 34, 48), outline=(60, 70, 90), width=3)
    
    # Title text
    words = title.split()
    lines = []
    curr = []
    for w in words:
        curr.append(w)
        if len(" ".join(curr)) > 24:
            lines.append(" ".join(curr))
            curr = []
    if curr:
        lines.append(" ".join(curr))

    y_text = 600
    for line in lines[:8]:
        draw.text((100, y_text), line, fill=(240, 240, 250))
        y_text += 70

    img.save(out_path, "JPEG", quality=90)
    return out_path
