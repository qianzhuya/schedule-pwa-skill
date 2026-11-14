"""Generate the PWA PNG icons used by the manifest and iOS home screen."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
SIZE = 1024


def _gradient_background() -> Image.Image:
    top = (99, 102, 241)  # indigo-500
    bottom = (139, 92, 246)  # violet-500
    image = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
        draw.line([(0, y), (SIZE, y)], fill=color)
    return image.convert("RGBA")


def _star(draw: ImageDraw.ImageDraw, cx: float, cy: float, radius: float, fill):
    points = []
    for index in range(8):
        angle = -math.pi / 2 + index * math.pi / 4
        r = radius if index % 2 == 0 else radius * 0.34
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(points, fill=fill)


def build_master() -> Image.Image:
    image = _gradient_background()

    # Soft corner glows.
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse((-260, -260, 480, 480), fill=(255, 255, 255, 42))
    glow_draw.ellipse((640, 660, 1320, 1340), fill=(255, 255, 255, 26))
    image = Image.alpha_composite(image, glow.filter(ImageFilter.GaussianBlur(90)))

    # Floating card shadow.
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle((252, 322, 772, 822), radius=84, fill=(40, 28, 96, 95))
    image = Image.alpha_composite(image, shadow.filter(ImageFilter.GaussianBlur(42)))

    draw = ImageDraw.Draw(image)

    # Binder rings.
    for x in (372, 612):
        draw.rounded_rectangle((x, 246, x + 40, 338), radius=20, fill=(255, 255, 255, 235))

    # Calendar card + soft header band.
    draw.rounded_rectangle((252, 300, 772, 820), radius=80, fill=(255, 255, 255, 252))
    draw.rounded_rectangle((252, 300, 772, 450), radius=80, fill=(240, 241, 255, 255))
    draw.rectangle((252, 382, 772, 450), fill=(240, 241, 255, 255))
    draw.line((252, 450, 772, 450), fill=(222, 226, 248, 255), width=6)

    # Header dots.
    for cx, color in ((340, (244, 63, 94)), (420, (245, 158, 11)), (500, (16, 185, 129))):
        draw.ellipse((cx - 13, 359, cx + 13, 385), fill=color)

    # Calendar cells.
    colors = [
        (235, 238, 255),
        (244, 245, 250),
        (235, 238, 255),
        (235, 238, 255),
        (99, 102, 241),
        (235, 250, 244),
    ]
    for row, y in enumerate((498, 618)):
        for col, x in enumerate((312, 457, 602)):
            color = colors[row * 3 + col]
            draw.rounded_rectangle((x, y, x + 110, y + 100), radius=26, fill=color)

    # Checkmark inside the highlighted cell.
    draw.line([(641, 667), (657, 685), (687, 649)], fill=(255, 255, 255), width=12, joint="curve")

    # Sparkles.
    _star(draw, 836, 258, 56, (255, 255, 255, 240))
    _star(draw, 220, 214, 32, (255, 255, 255, 190))
    _star(draw, 872, 470, 22, (255, 255, 255, 150))

    return image


def main() -> None:
    PUBLIC.mkdir(exist_ok=True)
    master = build_master()
    targets = {
        "icon-512.png": 512,
        "icon-192.png": 192,
        "icon-512-maskable.png": 512,
        "apple-touch-icon.png": 180,
    }
    for name, size in targets.items():
        resized = master.resize((size, size), Image.Resampling.LANCZOS).convert("RGB")
        resized.save(PUBLIC / name, optimize=True)
        print(f"wrote public/{name}")


if __name__ == "__main__":
    main()
