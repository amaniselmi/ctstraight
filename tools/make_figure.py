"""Draw assets/before_after.png from a synthetic head. python tools/make_figure.py"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / "tests")]
from synthetic_heads import SIZE, head  # noqa: E402

from ctstraight import straighten  # noqa: E402

true = 14
slice_ = head(true, dx=14, dy=-4)
r = straighten(slice_)
k, gap, top = 2, 24, 44
w = SIZE * k
fig = Image.new("RGB", (2 * w + gap, w + top), "white")
draw = ImageDraw.Draw(fig)
font = ImageFont.load_default(22)
for i, (img, text) in enumerate([(slice_, f"Before: synthetic head, tilted {true}°"),
                                 (r.image, f"After: rotated {r.angle:g}°, shifted {r.shift} px")]):
    x = i * (w + gap)
    fig.paste(Image.fromarray(img).resize((w, w), Image.BICUBIC), (x, top))
    draw.text((x + 4, 8), text, fill="black", font=font)
    for y in range(top, top + w, 16):                       # image centre line
        draw.line([(x + w // 2, y), (x + w // 2, y + 8)], fill=(255, 190, 0), width=2)
(root / "assets").mkdir(exist_ok=True)
fig.save(root / "assets" / "before_after.png", optimize=True)
