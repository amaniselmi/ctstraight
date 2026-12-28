# ctstraight

Straightens axial head CT slices that are tilted in the image plane. It finds the rotation that makes the **outline of
the head** most left-right symmetric, rotates the slice, and centres the head horizontally. Only the outline is used,
so a lesion inside the brain does not change the angle.

**Research use only. Not a medical device. Not validated on real scans.**

![A tilted synthetic head before and after straightening](assets/before_after.png)

*Synthetic head drawn from formulas, not a patient.*

## Example

```python
from ctstraight import straighten, mirror_pair
image, angle, shift, warning = straighten(slice_uint8)   # 2-D uint8 array, already windowed
same, mirrored = mirror_pair(image)                      # the slice and its left-right mirror
```

## Install

From a copy of this folder (the package is not on PyPI):

```
pip install .            # NumPy and Pillow
pip install ".[dicom]"   # also pydicom, only for dicom_to_uint8
```

## Functions

| Function | Returns |
|---|---|
| `straighten(slice)` | `image, angle, shift, warning` |
| `straighten_scan(slices)` | `images, angle, shift, warnings, slice_angles` |
| `mirror_pair(image)` | the image and its left-right mirror |
| `dicom_to_uint8(path, center, width)` | a windowed uint8 slice |
| `crop_pad_resize(img, size)` | the head cropped, padded to a square, and resized |
| `midline_angle(img)` | the angle alone, for a square image |

- `angle` is the rotation applied, in degrees, counter-clockwise positive.
- `shift` is the horizontal move applied after the rotation, in pixels, positive to the right.
- `warning` is `None` or a text. It is set when the outline is almost round, cut by the image edge, or clearly
  asymmetric. It is also set when the slice is empty, or when the angle reaches the 20° search limit.
- `straighten_scan` applies one angle and one shift to the whole scan: the medians over its slices. Slices with a
  warning still count; only empty slices are left out.

**Always check `warning`.** The image is returned even when the angle is probably wrong.

## Measured errors

Synthetic heads, 77 known tilts from -19° to 19° per row. Reproduce with `python tools/measure_errors.py`.

| Synthetic head | Mean error | Worst error | Error > 2° | Slices with a warning | Error > 2° and no warning |
|---|---|---|---|---|---|
| oval | 0.25 | 0.50 | 0 | 0 | 0 |
| oval, off centre | 0.25 | 0.50 | 0 | 0 | 0 |
| oval, less long (ratio 1.15) | 0.25 | 0.50 | 0 | 0 | 0 |
| round (ratio 1.00) | 9.62 | 19.00 | 68 | 77 | 0 |
| almost round (ratio 1.05) | 0.40 | 1.50 | 0 | 77 | 0 |
| cut at the side | 5.10 | 10.00 | 62 | 77 | 0 |
| cut at the top | 1.29 | 3.50 | 14 | 77 | 0 |
| cut at a corner | 5.19 | 11.00 | 55 | 77 | 0 |
| small scalp bump | 0.74 | 3.50 | 5 | 8 | 0 |
| large scalp bump | 7.21 | 10.00 | 74 | 77 | 0 |
| large bump at the side | 7.99 | 10.00 | 77 | 77 | 0 |
| small bump at 20°, rounder head (ratio 1.15) | 1.06 | 3.50 | 15 | 5 | 10 |
| small bump at 50°, rounder head (ratio 1.15) | 0.95 | 4.00 | 16 | 6 | 13 |
| small bump at 90°, rounder head (ratio 1.15) | 2.36 | 5.50 | 46 | 51 | 16 |
| small bump at 130°, rounder head (ratio 1.15) | 0.95 | 4.00 | 16 | 6 | 13 |

- **Plain ovals:** the error is at most 0.5°, which comes from the 1° search step.
- **Round, cut, and large-bump heads:** the angle is often wrong, by up to 19°. All of these slices had a warning.
- **Known gap:** on a rather round head, a small scalp bump can give an error of more than 2° **with no warning**
  (last four rows).

Some known-angle tests **fail on purpose**: they ask for an error of at most 2° on cut and bumped heads, and the method
does not reach it. They are kept as a record of this limit. Run them with `pip install -e ".[test]"` and `pytest`.

## Limits

- **In-plane rotation only.** It cannot correct gantry tilt, or a head that is nodding or turned sideways.
- **Not validated on real scans.** All numbers above are from synthetic heads, and the warning thresholds were set by
  hand.
- **Tilts up to 20°.** Larger tilts are not corrected.
- **The head must be the only bright object.** Every pixel above gray level 10 counts as head, so a visible head
  holder, table, or text label changes the angle. Remove them first.
- **The outline is not the brain midline.** A naturally asymmetric skull gives a biased angle.
- **Research use only.** Do not use it for diagnosis or treatment.

## Origin and licence

MIT, Copyright (c) 2026 Amani Selmi. The core functions come from
[ncct-stroke-patient-split](https://github.com/amaniselmi/ncct-stroke-patient-split). This package contains no patient
data and no model weights.
