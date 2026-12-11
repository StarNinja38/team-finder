import random
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

# спокойные цвета, на которых белая буква хорошо читается
COLORS = [
    "#5B7DB1", "#6A8D73", "#B5736A", "#8E7CC3", "#C49A4E",
    "#4F9A94", "#A06C8E", "#7A8B99", "#B07D62", "#6C8EBF",
]
SIZE = 256
FONT_PATH = settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"


def make_avatar(name):
    """Картинка с первой буквой имени на однотонном фоне."""
    letter = (name or "?").strip()[:1].upper() or "?"
    image = Image.new("RGB", (SIZE, SIZE), random.choice(COLORS))
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(str(FONT_PATH), SIZE // 2)
    except OSError:
        font = ImageFont.load_default(size=SIZE // 2)
    draw.text((SIZE / 2, SIZE / 2), letter, fill="white", font=font, anchor="mm")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())
