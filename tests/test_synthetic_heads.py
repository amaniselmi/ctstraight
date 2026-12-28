"""Known-angle tests. The tolerances were fixed before the first run; a failure here is a real limit of the method."""
import numpy as np
import pytest
from synthetic_heads import BUMP, CUT, OVAL, ROUND, TILTS, head

from ctstraight import straighten

OVAL_TOL = 1.0      # degrees: one step of the angle search
HARD_TOL = 2.0      # degrees, for the cut and scalp-bump heads


def cases(group):
    return [pytest.param(kw, t, id=f"{name}, {t:+} deg") for name, kw in group.items() for t in TILTS]


@pytest.mark.parametrize("kw, tilt", cases(OVAL))
def test_oval_angle(kw, tilt):
    assert abs(straighten(head(tilt, **kw)).angle - tilt) <= OVAL_TOL


@pytest.mark.parametrize("kw, tilt", cases(OVAL))
def test_oval_has_no_warning(kw, tilt):
    assert straighten(head(tilt, **kw)).warning is None


@pytest.mark.parametrize("kw, tilt", cases(ROUND))
def test_round_warns(kw, tilt):
    assert "almost round" in (straighten(head(tilt, **kw)).warning or "")


@pytest.mark.parametrize("kw, tilt", cases(CUT))
def test_cut_warns(kw, tilt):
    assert "cut by the image edge" in (straighten(head(tilt, **kw)).warning or "")


@pytest.mark.parametrize("kw, tilt", cases(CUT))
def test_cut_angle(kw, tilt):
    assert abs(straighten(head(tilt, **kw)).angle - tilt) <= HARD_TOL


@pytest.mark.parametrize("kw, tilt", cases({k: v for k, v in BUMP.items() if k.startswith("large")}))
def test_large_bump_warns(kw, tilt):
    assert "clearly asymmetric" in (straighten(head(tilt, **kw)).warning or "")


@pytest.mark.parametrize("kw, tilt", cases(BUMP))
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
