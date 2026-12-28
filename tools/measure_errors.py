"""Print the angle errors on the synthetic heads, for whole-degree and fractional tilts from -19 to 19.

    python tools/measure_errors.py
"""
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / "tests")]
from synthetic_heads import BUMP, CUT, OVAL, ROUND, head  # noqa: E402

from ctstraight import straighten  # noqa: E402

tilts = np.arange(-19, 19.01, 0.5)
print(f"{len(tilts)} tilts per row, errors in degrees\n")
print("| Synthetic head | Mean error | Worst error | Error > 2° | Slices with a warning | Error > 2° and no warning |")
print("|---|---|---|---|---|---|")
# found by a wider sweep of shapes: a small bump on a rather round head can be wrong without a warning
WEAK = {f"small bump at {p}°, rounder head (ratio 1.15)": dict(long=92, short=80, bump=(p, 14)) for p in (20, 50, 90, 130)}
for group in (OVAL, ROUND, CUT, BUMP, WEAK):
    for name, kw in group.items():
        res = [straighten(head(t, **kw)) for t in tilts]
        e = np.abs([r.angle - t for r, t in zip(res, tilts)])
        w = np.array([r.warning is not None for r in res])
        print(f"| {name} | {e.mean():.2f} | {e.max():.2f} | {(e > 2).sum()} | {w.sum()} | {((e > 2) & ~w).sum()} |")
