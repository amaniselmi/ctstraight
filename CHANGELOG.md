# Changelog

## 0.2.1 (2026-12-28)

Packaging only: the code and the results are the same as in 0.2.0.

- Prepared for PyPI: upload workflow with Trusted Publishing, install commands, and absolute links in the README.
- The source archive now contains everything needed to run the tests.

## 0.2.0 (2026-12-28)

- **Changed:** the "clearly asymmetric" warning is replaced by "ambiguous angle", given when another angle at least 4°
  away fits almost as well. Code that looks for the old text must be updated. Its threshold was chosen on half of the
  CAULE and CPAISD patients and checked on the other half.
- Angles, shifts, and images are the same as in 0.1.1.
- Nine correct ovals that now get a warning, and two large scalp bumps that no longer get one, are marked as expected
  failures in the tests.
- README: shorter accuracy section.

## 0.1.1 (2026-12-28)

The straightening and the warnings behave exactly as in 0.1.0.

- Measured on real slices whether the warnings predict errors: only weakly. Recalibrating the asymmetry threshold did not
  help, so it stays at 0.05. The numbers are in the README.
- The 40 known test failures are marked as expected failures (xfail), with a reason. Tolerances are unchanged.
- Tests run on GitHub Actions for Python 3.10 to 3.14 and for the oldest supported dependencies.
- README: shorter synthetic-head section, simpler installation text, supervisors added to the citation.

## 0.1.0 (2026-12-28)

First version.

- `straighten`, `straighten_scan`, and `mirror_pair`.
- `midline_angle`, `crop_pad_resize`, and `dicom_to_uint8`, from ncct-stroke-patient-split.
- Warnings for outlines that are almost round, cut by the image edge, or clearly asymmetric, for empty slices, and for
  tilts at the 20° search limit.
- Known-angle tests on synthetic heads. 40 of them fail and record the limits of the method.
- Consistency results on real slices from CAULE and CPAISD (50 patients each).
