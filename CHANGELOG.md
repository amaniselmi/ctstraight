# Changelog

## 0.1.0 (2026-12-28)

First version.

- `straighten`, `straighten_scan`, and `mirror_pair`.
- `midline_angle`, `crop_pad_resize`, and `dicom_to_uint8`, from ncct-stroke-patient-split.
- Warnings for outlines that are almost round, cut by the image edge, or clearly asymmetric, for empty slices, and for
  tilts at the 20° search limit.
- Known-angle tests on synthetic heads. 40 of them fail and record the limits of the method.
- Consistency results on real slices from CAULE and CPAISD (50 patients each).
