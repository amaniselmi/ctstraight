"""Draw the two README pictures. python tools/make_figure.py  (needs Pillow >= 10.1)

assets/before_after.png     a synthetic head
assets/before_after_ct.png  a real slice, tilted here by a known angle. Source: "CT of a normal brain, axial 18.png",
                            Mikael Häggström, M.D., Wikimedia Commons, CC0, published with written consent. Cropped.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / "tests")]
from synthetic_heads import head  # noqa: E402

from ctstraight import straighten  # noqa: E402

TILT = 14


def figure(slice_, name, text):
    r = straighten(slice_)
    print(name, "angle", r.angle, "shift", r.shift, "warning", r.warning)
    w, gap, top = 512, 24, 44
    fig = Image.new("RGB", (2 * w + gap, w + top), "white")
    draw = ImageDraw.Draw(fig)
    font = ImageFont.load_default(22)
    for i, (img, label) in enumerate([(slice_, text), (r.image, f"After: rotated {r.angle:g}°, shifted {r.shift} px")]):
        x = i * (w + gap)
        fig.paste(Image.fromarray(img).resize((w, w), Image.BICUBIC), (x, top))
        draw.text((x + 4, 8), label, fill="black", font=font)
        for y in range(top, top + w, 16):                       # image centre line
            draw.line([(x + w // 2, y), (x + w // 2, y + 8)], fill=(255, 190, 0), width=2)
    fig.save(root / "assets" / name, optimize=True)


figure(head(TILT, dx=14, dy=-4), "before_after.png", f"Before: synthetic head, tilted {TILT}°")
ct = Image.open(root / "assets" / "ct_normal_brain_axial_18.png")
print("angle found on the CT slice before tilting it:", straighten(ct).angle)
figure(np.asarray(ct.rotate(-TILT, resample=Image.BICUBIC)), "before_after_ct.png", f"Before: CT slice, tilted by {TILT}°")
