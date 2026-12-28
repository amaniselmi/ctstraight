"""Known-angle tests. The tolerances were fixed before the first run.

The 40 cases in KNOWN_FAILURES miss their tolerance, the 9 in FALSE_WARNINGS get a warning although the angle is
right, and the 2 in MISSED_WARNINGS get none despite a large bump. They are real limits of the method, marked xfail and still run.
The marks are strict: if one of them starts to pass, pytest fails and the list must be updated."""
import numpy as np
import pytest
from synthetic_heads import BUMP, CUT, OVAL, ROUND, TILTS, head

from ctstraight import straighten

OVAL_TOL = 1.0      # degrees: one step of the angle search
HARD_TOL = 2.0      # degrees, for the cut and scalp-bump heads


# head -> tilts where the angle is more than HARD_TOL wrong
KNOWN_FAILURES = {
    "cut at the side": [-18, -12.5, -7, -3.3, 5, 9.7, 15, 19],
    "cut at the top": [-18, -12.5, -3.3, 19],
    "cut at a corner": [-18, -12.5, -3.3, 2.5, 5, 9.7, 15, 19],
    "small scalp bump": [15],
    "large scalp bump": [-18, -12.5, -7, -3.3, 0, 2.5, 5, 9.7, 15],
    "large bump at the side": [-18, -12.5, -7, -3.3, 0, 2.5, 5, 9.7, 15, 19],
}


# head -> tilts where a correct angle still gets a warning (since 0.2.0)
FALSE_WARNINGS = {"oval, less long (ratio 1.15)": [-18, -12.5, -7, -3.3, 2.5, 5, 9.7, 15, 19]}
# head -> tilts where a large bump gets no warning (since 0.2.0)
MISSED_WARNINGS = {"large scalp bump": [15, 19]}


def cases(group, xfail=None, known_failures=KNOWN_FAILURES):
    """All tilts of each head. With xfail (a reason), the known failures are marked as expected failures."""
    def marks(name, t):
        known = xfail and t in known_failures.get(name, [])
        return [pytest.mark.xfail(raises=AssertionError, strict=True, reason=xfail)] if known else []
    return [pytest.param(kw, t, id=f"{name}, {t:+} deg", marks=marks(name, t))
            for name, kw in group.items() for t in TILTS]


@pytest.mark.parametrize("kw, tilt", cases(OVAL))
def test_oval_angle(kw, tilt):
    assert abs(straighten(head(tilt, **kw)).angle - tilt) <= OVAL_TOL


@pytest.mark.parametrize("kw, tilt", cases(
    OVAL, xfail="known limit: on a rather round oval the gap warning fires although the angle is right",
    known_failures=FALSE_WARNINGS))
def test_oval_has_no_warning(kw, tilt):
    assert straighten(head(tilt, **kw)).warning is None


@pytest.mark.parametrize("kw, tilt", cases(ROUND))
def test_round_warns(kw, tilt):
    assert "almost round" in (straighten(head(tilt, **kw)).warning or "")


@pytest.mark.parametrize("kw, tilt", cases(CUT))
def test_cut_warns(kw, tilt):
    assert "cut by the image edge" in (straighten(head(tilt, **kw)).warning or "")


@pytest.mark.parametrize("kw, tilt", cases(
    CUT, xfail="known limit: part of the outline is missing, so the symmetry search is more than 2 degrees off"))
def test_cut_angle(kw, tilt):
    assert abs(straighten(head(tilt, **kw)).angle - tilt) <= HARD_TOL


@pytest.mark.parametrize("kw, tilt", cases(
    {k: v for k, v in BUMP.items() if k.startswith("large")},
    xfail="known limit: near the end of the search range the gap warning can miss a large bump",
    known_failures=MISSED_WARNINGS))
def test_large_bump_warns(kw, tilt):
    assert "ambiguous angle" in (straighten(head(tilt, **kw)).warning or "")


@pytest.mark.parametrize("kw, tilt", cases(
    BUMP, xfail="known limit: a one-sided scalp bump pulls the symmetry search more than 2 degrees off"))
def test_bump_angle(kw, tilt):
    assert abs(straighten(head(tilt, **kw)).angle - tilt) <= HARD_TOL


@pytest.mark.parametrize("tilt", [-30, 26])
def test_tilt_outside_the_search_range_warns(tilt):
    assert "search limit" in (straighten(head(tilt)).warning or "")


@pytest.mark.parametrize("tilt", TILTS)
def test_shift(tilt):
    dx, dy, t = 14, -9, np.deg2rad(tilt)
    expected = -(dx * np.cos(t) + dy * np.sin(t))        # head centre after the rotation, sent back to the middle
    assert abs(straighten(head(tilt, dx=dx, dy=dy)).shift - expected) <= 1.0
