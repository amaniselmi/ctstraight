"""Head straightening from the outline of the head.

crop_pad_resize, midline_angle and the rotate-then-centre step come from train.py, and dicom_to_uint8 from data.py, of
https://github.com/amaniselmi/ncct-stroke-patient-split (MIT, Copyright (c) 2026 Amani Selmi).
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np
from PIL import Image

LEVEL = 10             # gray level above which a pixel belongs to the head
MAX_DEG = 20           # the angle search covers -MAX_DEG .. +MAX_DEG

# Warning thresholds. MIN_GAP was chosen on real slices (CAULE, CPAISD), the two others by hand on synthetic shapes.
ROUND_RATIO = 1.10     # long axis / short axis of the outline below this: almost round
EDGE_CONTACT = 0.15    # share of the head's width (or height) lying on an image edge above this: cut
MIN_GAP = 0.018        # mismatch of the best competing angle minus that of the best angle, below this: ambiguous
RIVAL_DEG = 4          # a competing angle is at least this many degrees away from the best one


class SliceResult(NamedTuple):
    image: np.ndarray      # straightened slice, uint8, same shape as the input
    angle: float           # rotation applied, degrees, counter-clockwise positive (the head tilt is -angle)
    shift: int             # horizontal shift applied after the rotation, pixels, positive to the right
    warning: str | None    # why the angle may be wrong, or None


class ScanResult(NamedTuple):
    images: np.ndarray         # straightened slices, uint8, (n, height, width)
    angle: float               # the one rotation applied to every slice: median of slice_angles
    shift: int                 # the one shift applied to every slice: median of the slice shifts
    warnings: list             # one entry per slice: str or None
    slice_angles: np.ndarray   # angle found on each slice alone; NaN for an empty slice


# ---------------------------------------------------------------------------------------------- from the source repo
def dicom_to_uint8(path, center, width):
    """Read a DICOM slice, convert to Hounsfield Units, apply the window, return uint8. Needs pydicom."""
    try:
        import pydicom
    except ImportError as e:
        raise ImportError("dicom_to_uint8 needs pydicom: pip install pydicom") from e
    ds = pydicom.dcmread(str(path))
    hu = ds.pixel_array.astype(np.float32)
    hu = hu * float(getattr(ds, "RescaleSlope", 1)) + float(getattr(ds, "RescaleIntercept", 0))
    lo, hi = center - width / 2, center + width / 2
    img = (np.clip(hu, lo, hi) - lo) / (hi - lo)
    return (img * 255).round().astype(np.uint8)


def crop_pad_resize(img, size=None, level=LEVEL):
    """Crop to the head (pixels > level), pad to a square with black, resize to `size` (None: no resize)."""
    a = np.asarray(img)
    ys, xs = np.nonzero(a > level)
    if len(ys):
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    s = max(h, w)
    sq = np.zeros((s, s), np.uint8)
    sq[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = a
    return sq if size is None else np.asarray(Image.fromarray(sq).resize((size, size), Image.BILINEAR))


def _head_mask(a, level=LEVEL):
    return (np.asarray(a) > level).astype(np.float32)


def _center_shift(m):
    """Horizontal shift (pixels) that puts the centre of the mask on the image centre."""
    col = m.sum(0)
    if col.sum() <= 0:
        return 0.0
    return float((m.shape[1] - 1) / 2 - (col * np.arange(m.shape[1])).sum() / col.sum())


def _shift_x(a, dx):
    """Shift horizontally by dx pixels (rounded), filling with 0 (no wrap-around)."""
    dx = int(round(dx))
    out = np.zeros_like(a)
    if dx > 0:
        out[:, dx:] = a[:, :-dx]
    elif dx < 0:
        out[:, :dx] = a[:, -dx:]
    else:
        out = a.copy()
    return out


def _search_angle(img, max_deg=MAX_DEG, step=1, small=96, level=LEVEL):
    """Grid search: rotate the mask, centre it, compare it with its left-right flip. Returns (angle, gap):
    the gap is how much worse the best competing angle fits (small: two different angles fit almost equally well)."""
    m0 = Image.fromarray((_head_mask(img, level) * 255).astype(np.uint8)).resize((small, small), Image.BILINEAR)
    best, best_err, tried = 0.0, np.inf, []
    for ang in np.arange(-max_deg, max_deg + step, step):
        m = np.asarray(m0.rotate(float(ang), resample=Image.BILINEAR), np.float32) / 255
        if m.sum() <= 0:
            continue
        m = _shift_x(m, _center_shift(m))
        err = np.abs(m - m[:, ::-1]).sum() / m.sum()
        tried.append((float(ang), float(err)))
        if err < best_err - 1e-9 or (abs(err - best_err) <= 1e-9 and abs(ang) < abs(best)):
            best, best_err = float(ang), float(err)
    rivals = [err for ang, err in tried if abs(ang - best) >= RIVAL_DEG]
    return best, min(rivals) - best_err if rivals else np.inf


def midline_angle(img, max_deg=MAX_DEG, step=1, small=96):
    """Rotation (degrees) that makes the HEAD OUTLINE most left-right symmetric.

    Only the binary head mask is used, so a lesion inside the brain cannot bias the angle. The image must be square
    (it is resized to small x small): use crop_pad_resize first. `straighten` does this for you."""
    a = np.asarray(img)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError(f"midline_angle needs a square 2-D image, got shape {a.shape}; use crop_pad_resize first")
    return _search_angle(a, max_deg, step, small)[0]


# ---------------------------------------------------------------------------------------------- new in this package
def _as_slice(a):
    a = np.asarray(a)
    if a.ndim != 2:
        raise ValueError(f"expected one 2-D gray slice, got shape {a.shape}")
    if a.dtype != np.uint8:
        raise TypeError(f"expected a windowed uint8 slice, got {a.dtype}; window the HU values first "
                        "(see dicom_to_uint8)")
    return a


def _axis_ratio(m):
    """Long axis / short axis of the ellipse with the same second moments as the mask."""
    ys, xs = np.nonzero(m)
    if len(ys) < 3:
        return 1.0
    lo, hi = np.linalg.eigvalsh(np.cov(np.stack([xs, ys])))
    return float(np.sqrt(hi / lo)) if lo > 1e-9 else np.inf


def _edge_contact(m):
    """Largest share of the head's width (height) that lies on the top/bottom (left/right) image edge."""
    ys, xs = np.nonzero(m)
    if not len(ys):
        return 0.0
    h, w = np.ptp(ys) + 1, np.ptp(xs) + 1
    return float(max(m[0].sum() / w, m[-1].sum() / w, m[:, 0].sum() / h, m[:, -1].sum() / h))


def _estimate(a):
    """Angle of one slice and the list of reasons to distrust it. Angle is NaN if the slice is empty."""
    m = _head_mask(a)
    if not m.any():
        return float("nan"), ["empty: no pixel above the head threshold"]
    angle, gap = _search_angle(crop_pad_resize(a))
    why = []
    ratio, contact = _axis_ratio(m), _edge_contact(m)
    if ratio < ROUND_RATIO:
        why.append(f"almost round: axis ratio {ratio:.2f}, the angle is poorly defined")
    if contact > EDGE_CONTACT:
        why.append("cut by the image edge: the outline is incomplete")
    if gap < MIN_GAP:
        why.append(f"ambiguous angle: another angle, at least {RIVAL_DEG} degrees away, fits almost as well")
    if abs(angle) >= MAX_DEG:
        why.append(f"search limit: the best angle is at {MAX_DEG} degrees, the true tilt may be larger")
    return angle, why


def _rotate(a, angle):
    return np.asarray(Image.fromarray(a).rotate(angle, resample=Image.BILINEAR)) if angle else a


def _finish(rotated, shift, before, why):
    """Shift, and add a warning if this pushed a head that was complete out of the frame."""
    out = _shift_x(rotated, shift)
    if _edge_contact(_head_mask(before)) <= EDGE_CONTACT < _edge_contact(_head_mask(out)):
        why = why + ["cut by the image edge after straightening: pad the slice first"]
    return out, "; ".join(why) or None


def straighten(slice):
    """Straighten one windowed uint8 slice (2-D array or gray PIL image). Returns a SliceResult."""
    a = _as_slice(slice)
    angle, why = _estimate(a)
    if np.isnan(angle):
        return SliceResult(a.copy(), 0.0, 0, "; ".join(why))
    r = _rotate(a, angle)
    shift = int(round(_center_shift(_head_mask(r))))
    image, warning = _finish(r, shift, a, why)
    return SliceResult(image, angle, shift, warning)


def straighten_scan(slices):
    """Straighten all slices of one scan with one angle: the median of the angles found on each slice.

    The shift is also one value (the median), so the slices stay aligned with each other. Slices with a warning still
    count in the medians; only empty slices, which have no outline, are left out. Returns a ScanResult."""
    arrs = [_as_slice(s) for s in slices]
    if not arrs:
        raise ValueError("no slices")
    if len({a.shape for a in arrs}) != 1:
        raise ValueError("all slices of a scan must have the same shape")
    angles, whys = zip(*(_estimate(a) for a in arrs))
    angles = np.array(angles)
    full = ~np.isnan(angles)
    angle = float(np.median(angles[full])) if full.any() else 0.0
    rotated = [_rotate(a, angle) for a in arrs]
    shifts = [_center_shift(_head_mask(r)) for r, ok in zip(rotated, full) if ok]
    shift = int(round(float(np.median(shifts)))) if shifts else 0
    images, warnings = zip(*(_finish(r, shift, a, w) for r, a, w in zip(rotated, arrs, whys)))
    return ScanResult(np.stack(images), angle, shift, list(warnings), angles)


def mirror_pair(image):
    """Return (image, its left-right mirror). On a straightened slice, pixel (y, x) of the two arrays shows
    opposite sides of the head. The mirror line is the image centre."""
    a = np.asarray(image)
    if a.ndim != 2:
        raise ValueError(f"expected one 2-D image, got shape {a.shape}")
    return a.copy(), a[:, ::-1].copy()
