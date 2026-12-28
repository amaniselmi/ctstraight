import sys

import numpy as np
import pytest
from PIL import Image
from synthetic_heads import head

from ctstraight import crop_pad_resize, dicom_to_uint8, midline_angle, mirror_pair, straighten, straighten_scan


def test_result_fields_and_input_untouched():
    a = head(8)
    before = a.copy()
    image, angle, shift, warning = straighten(a)
    assert image.shape == a.shape and image.dtype == np.uint8
    assert isinstance(angle, float) and isinstance(shift, int) and warning is None
    assert np.array_equal(a, before)


def test_pil_input_gives_the_same_result():
    a = head(8)
    assert np.array_equal(straighten(Image.fromarray(a)).image, straighten(a).image)


def test_non_square_slice():
    assert abs(straighten(head(10, shape=(256, 340))).angle - 10) <= 1


def test_straightened_head_matches_its_mirror():
    a = head(12, dx=10)
    def mismatch(img):
        left, right = mirror_pair(img)
        return ((left > 10) != (right > 10)).sum() / (img > 10).sum()
    assert mismatch(straighten(a).image) < 0.05 < mismatch(a)


def test_mirror_pair():
    a = np.arange(12, dtype=np.uint8).reshape(3, 4)
    same, mirror = mirror_pair(a)
    assert np.array_equal(same, a) and np.array_equal(mirror, a[:, ::-1])


def test_empty_slice():
    r = straighten(np.zeros((64, 64), np.uint8))
    assert r.angle == 0 and r.shift == 0 and "empty" in r.warning


def test_head_pushed_out_of_the_frame_warns():
    tight = crop_pad_resize(head(18, long=100, short=60))
    assert "after straightening" in (straighten(tight).warning or "")


@pytest.mark.parametrize("bad, error", [(np.zeros((8, 8, 3), np.uint8), ValueError), (np.zeros((8, 8)), TypeError)])
def test_bad_input(bad, error):
    with pytest.raises(error):
        straighten(bad)


def test_midline_angle_refuses_non_square():
    with pytest.raises(ValueError):
        midline_angle(np.zeros((10, 20), np.uint8))


def test_scan_uses_the_median_angle_and_one_shift():
    normal = [head(9, long=s, short=0.78 * s, dx=6) for s in (70, 80, 90, 95, 100)]
    odd = head(9, dx=6, bump=(50, 30))
    empty = np.zeros_like(odd)
    r = straighten_scan(normal + [odd, empty])
    assert r.images.shape == (7, 256, 256) and len(r.warnings) == 7
    assert r.angle == np.nanmedian(r.slice_angles) and abs(r.angle - 9) <= 1
    assert np.isnan(r.slice_angles[6]) and "empty" in r.warnings[6]
    assert "clearly asymmetric" in r.warnings[5] and r.warnings[0] is None
    expected = np.asarray(Image.fromarray(normal[0]).rotate(r.angle, resample=Image.BILINEAR))
    assert np.array_equal(r.images[0], np.roll(expected, r.shift, axis=1))


def test_scan_bad_input():
    with pytest.raises(ValueError):
        straighten_scan([])
    with pytest.raises(ValueError):
        straighten_scan([head(), head(shape=(256, 300))])


def test_dicom_window(tmp_path):
    pydicom = pytest.importorskip("pydicom")
    from pydicom.dataset import FileMetaDataset
    from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, generate_uid
    ds = pydicom.Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID = CTImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID = generate_uid()
    ds.Rows, ds.Columns, ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, 4, 1, "MONOCHROME2"
    ds.BitsAllocated, ds.BitsStored, ds.HighBit, ds.PixelRepresentation = 16, 16, 15, 1
    ds.RescaleSlope, ds.RescaleIntercept = 1, -1024
    hu = np.array([[-1000, 0, 40, 200]])                 # window 40/80 covers 0..80 HU
    ds.PixelData = (hu + 1024).astype("<i2").tobytes()
    ds.save_as(tmp_path / "s.dcm", enforce_file_format=True)
    assert dicom_to_uint8(tmp_path / "s.dcm", 40, 80).tolist() == [[0, 0, 128, 255]]


def test_dicom_without_pydicom(monkeypatch):
    monkeypatch.setitem(sys.modules, "pydicom", None)
    with pytest.raises(ImportError, match="pip install pydicom"):
        dicom_to_uint8("x.dcm", 40, 80)
