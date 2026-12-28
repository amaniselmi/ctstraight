"""Synthetic heads drawn from formulas: no patient data, and no image rotation, so the true angle is exact."""
import numpy as np

SIZE = 256


def head(tilt=0.0, long=100, short=78, dx=0.0, dy=0.0, bump=None, shape=(SIZE, SIZE)):
    """Head whose correct straightening rotation is `tilt` degrees counter-clockwise (it leans clockwise by `tilt`).

    long, short: half axes in pixels. dx, dy: offset of the head centre from the image centre (right, down).
    bump: (position, radius): a round scalp swelling centred on the outline, `position` degrees clockwise from the
    top of the head."""
    t = np.deg2rad(tilt)
    y, x = np.mgrid[:shape[0], :shape[1]].astype(float)
    x, y = x - (shape[1] - 1) / 2 - dx, y - (shape[0] - 1) / 2 - dy
    right, up = x * np.cos(t) + y * np.sin(t), x * np.sin(t) - y * np.cos(t)     # head coordinates
    r = np.hypot(right / short, up / long)
    img = np.zeros(shape, np.uint8)
    if bump:
        p = np.deg2rad(bump[0])
        img[np.hypot(right - short * np.sin(p), up - long * np.cos(p)) <= bump[1]] = 110
    img[r <= 1] = 90                                                             # scalp
    img[r <= 0.95] = 255                                                         # skull
    img[r <= 0.87] = 120                                                         # brain
    for side in (-1, 1):                                                         # ventricles
        img[np.hypot((right - side * 9) / 6, (up - 5) / 24) <= 1] = 60
    img[(np.abs(right) < 1.2) & (r <= 0.87) & (up > 32)] = 170                   # falx, marks the front
    return img


TILTS = [-18, -12.5, -7, -3.3, 0, 2.5, 5, 9.7, 15, 19]

# name -> arguments of head()
OVAL = {"oval": {}, "oval, off centre": dict(dx=14, dy=-9), "oval, less long (ratio 1.15)": dict(long=92, short=80)}
ROUND = {"round (ratio 1.00)": dict(long=88, short=88), "almost round (ratio 1.05)": dict(long=92, short=87.6)}
CUT = {"cut at the side": dict(dx=75), "cut at the top": dict(dy=-60), "cut at a corner": dict(dx=70, dy=-50)}
BUMP = {"small scalp bump": dict(bump=(50, 14)), "large scalp bump": dict(bump=(50, 30)),
        "large bump at the side": dict(bump=(90, 30))}
