# ctstraight

[![tests](https://github.com/amaniselmi/ctstraight/actions/workflows/tests.yml/badge.svg)](https://github.com/amaniselmi/ctstraight/actions/workflows/tests.yml)
![version](https://img.shields.io/badge/version-0.1.1-blue)
![python](https://img.shields.io/badge/python-3.10%20to%203.14-blue)
![licence](https://img.shields.io/badge/licence-MIT-green)
![status](https://img.shields.io/badge/status-research%20use%20only-orange)

Straighten axial head CT slices that are tilted in the image plane.

`ctstraight` finds the rotation that makes the **outline of the head** most left-right symmetric, rotates the slice, and
centres the head horizontally. Only the outline is used, so a lesion inside the brain does not change the angle.

![A real head CT slice before and after straightening](assets/before_after_ct.png)

*A real slice, tilted by 14° for this example. Source: [CT of a normal brain, axial
18](https://commons.wikimedia.org/wiki/File:CT_of_a_normal_brain,_axial_18.png), Mikael Häggström, M.D., CC0, published
with written consent; cropped here. The result is good, but the package still gives a "clearly asymmetric" warning on
this slice. One example is not a validation.*

> **Research use only.** Not a medical device. Tested for consistency on real scans, but not yet against the true midline. See [Limits](#limits).

**Contents:** [Features](#features) · [Requirements](#requirements) · [Installation](#installation) ·
[Quick start](#quick-start) · [API](#api) · [Accuracy](#accuracy) · [Limits](#limits) · [Development](#development) ·
[Citation](#citation) · [Licence](#licence)

## Features

- Straightens one slice, or a whole scan with a single median angle.
- Returns the angle, the shift, and a warning when the angle may be wrong.
- Makes left-right mirror pairs for comparing the two sides of the head.
- Needs no trained model and no GPU.

## Requirements

| | Supported | Tested with |
|---|---|---|
| Python | 3.10 or later | 3.10, 3.11, 3.12, 3.13, 3.14 |
| NumPy | 1.22.4 or later | 1.22.4 to 2.5.5 |
| Pillow | 9.1 or later | 9.1.0 to 13.0.0 |
| pydicom (optional) | 3.0.1 or later | 3.0.1, 3.0.2 |

Tested on Linux only.

## Installation

The package is not on PyPI. Install it from GitHub:

```bash
pip install "git+https://github.com/amaniselmi/ctstraight.git"
```

To read DICOM files as well:

```bash
pip install "ctstraight[dicom] @ git+https://github.com/amaniselmi/ctstraight.git"
```

## Quick start

```python
from ctstraight import straighten, mirror_pair
image, angle, shift, warning = straighten(slice_uint8)   # 2-D uint8 array, already windowed
same, mirrored = mirror_pair(image)                      # the slice and its left-right mirror
```

A whole scan, from DICOM files listed in slice order:

```python
from ctstraight import dicom_to_uint8, straighten_scan
scan = straighten_scan([dicom_to_uint8(p, center=40, width=80) for p in paths])
print(scan.angle, scan.shift, scan.warnings)
```

**Always check the warning.** The image is returned even when the angle is probably wrong.

## API

| Function | Returns |
|---|---|
| `straighten(slice)` | `image, angle, shift, warning` |
| `straighten_scan(slices)` | `images, angle, shift, warnings, slice_angles` |
| `mirror_pair(image)` | the image and its left-right mirror |
| `dicom_to_uint8(path, center, width)` | a windowed uint8 slice |
| `crop_pad_resize(img, size)` | the head cropped, padded to a square, and resized |
| `midline_angle(img)` | the angle alone, for a square image |

- **`angle`**: the rotation applied, in degrees, counter-clockwise positive.
- **`shift`**: the horizontal move applied after the rotation, in pixels, positive to the right.
- **`straighten_scan`**: applies one angle and one shift to every slice, the medians over the scan. Slices with a
  warning still count; only empty slices are left out.

`warning` is `None` or a text that names one or more of these cases:

| Warning | Meaning |
|---|---|
| almost round | The outline has no clear long axis, so the angle is poorly defined. |
| cut by the image edge | Part of the head is outside the image, before or after straightening. |
| clearly asymmetric | The two sides still differ at the best angle, for example because of a scalp swelling. |
| search limit | The best angle is at 20°, so the true tilt may be larger. |
| empty | No head was found. |

## Accuracy

### Consistency on real scans

On real slices, the angle followed a known extra rotation to within 2° in **95.9%** of the tests on CAULE and **91.3%**
on CPAISD. For each dataset, 50 patients were chosen at random, with 3 slices each. Every slice was rotated by -10°, -5°,
5°, and 10°, and the change in the angle was compared with the rotation.

| Error | CAULE | CPAISD |
|---|---|---|
| **2° or less** | **95.9%** | **91.3%** |
| **5° or less** | **99.3%** | **97.2%** |
| Mean | 0.75° | 0.93° |
| Median | 1° | 0° |
| 95th percentile | 2° | 4° |
| Worst | 10° | 16° |
| Rotations tested | 558 | 505 |
| Left out: expected tilt above 18° | 42 | 95 |

This shows that the angle is **repeatable**, not that it matches the true midline. That comparison needs midlines marked
by a human reader and has not been done yet.

### Do the warnings predict errors?

**Only weakly.** This was measured on 104 patients (48 CAULE, 56 CPAISD), 3 slices each, with the same four rotations. A
slice counts as wrong if the angle was more than 2° off in at least one of them.

| | CAULE | CPAISD | Both |
|---|---|---|---|
| Slices with a warning | 82 of 144 (57%) | 118 of 168 (70%) | 200 of 312 (64%) |
| Wrong, with a warning | 7 of 82 (8.5%) | 17 of 118 (14.4%) | 24 of 200 (12.0%) |
| Wrong, without a warning | 6 of 62 (9.7%) | 1 of 50 (2.0%) | 7 of 112 (6.2%) |

The "clearly asymmetric" warning is the weak part: its asymmetry value does not separate wrong slices from right ones
(AUC 0.53, 95% interval 0.41 to 0.64; 0.5 is chance). A new threshold, chosen on the other half of the patients, did not
fix this, so the threshold is unchanged in 0.1.1.

### Known angles on synthetic heads

Synthetic heads have an exactly known angle. Each shape was tested at 77 tilts from -19° to 19°.

- **Plain ovals:** the error is at most 0.5°, which comes from the 1° search step.
- **Round, cut, and large-bump heads:** the angle is often wrong, by up to 19°. All of these slices had a warning.
- **Known gap:** on a rather round head, a small scalp bump can give an error of up to 4° **with no warning**.

The full table is printed by `python tools/measure_errors.py`.

## Limits

- **In-plane rotation only.** It cannot correct gantry tilt, or a head that is nodding or turned sideways.
- **Not validated against the true midline on real scans.** Only the consistency of the angle was measured on them.
- **Warnings are a weak guide on real slices.** They appear on most of them, and a slice without a warning can still be
  wrong.
- **Tilts up to 20°.** Larger tilts are only partly corrected, with a warning.
- **The head must be the only bright object.** Every pixel above gray level 10 counts as head, so a visible head
  holder, table, or text label changes the angle. Remove them first.
- **The outline is not the brain midline.** A naturally asymmetric skull gives a biased angle.
- **Research use only.** Do not use it for diagnosis or treatment.

## Development

```bash
git clone https://github.com/amaniselmi/ctstraight.git
cd ctstraight
pip install -e ".[test]"
pytest                            # tests
python tools/measure_errors.py    # accuracy table
python tools/make_figure.py       # picture (Pillow 10.1 or later)
```

**Expected result: 176 passed, 40 xfailed.** The 40 expected failures ask for an error of at most 2° on cut and bumped
heads, which the method does not reach. They still run, with unchanged tolerances, as a record of this limit.

Changes between versions are listed in [CHANGELOG.md](CHANGELOG.md).

## Citation

```bibtex
@software{selmi_ctstraight_2026,
  author  = {Selmi, Amani and Ben Hadj-Alouane, Nejib and Turki-Hadj Alouane, Monia},
  title   = {ctstraight: in-plane straightening of axial head CT slices},
  year    = {2026},
  version = {0.1.1},
  url     = {https://github.com/amaniselmi/ctstraight}
}
```

## Licence

[MIT](LICENSE), Copyright (c) 2026 Amani Selmi. The core functions come from
[ncct-stroke-patient-split](https://github.com/amaniselmi/ncct-stroke-patient-split).

The CT slice in `assets/` is by Mikael Häggström, M.D., under
[CC0](https://creativecommons.org/publicdomain/zero/1.0/). The repository contains no other scan and no model weights.
