import numpy as np
import pytest
from mancha.models.calibration import Calibration
from mancha.models.measurement import compute_measurements, measure_mask


def test_calibration_factor():
    cal = Calibration(units="µm", magnitude=10, pixels=100)
    assert cal.factor == 0.1


def test_calibration_factor_squared_for_area():
    cal = Calibration(units="µm", magnitude=10, pixels=100)
    assert cal.area_factor == pytest.approx(0.01)


def test_measurements_for_simple_rectangle():
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[5:15, 4:14] = 1

    m = compute_measurements(mask, 1)

    assert m.area_px == 100
    assert m.edge_cell is False


def test_complete_circle_has_circularity_one():
    y, x = np.ogrid[-50:50, -50:50]
    mask = np.zeros((100, 100), dtype=np.uint16)
    mask[x**2 + y**2 <= 40**2] = 1

    m = compute_measurements(mask, 1)

    assert m.circularity == pytest.approx(1.0, abs=0.1)


def test_edge_cell_detected():
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[0:5, 0:5] = 1

    m = compute_measurements(mask, 1)

    assert m.edge_cell is True


def test_measurements_with_calibration():
    cal = Calibration(units="µm", magnitude=10, pixels=100)
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[5:15, 4:14] = 1

    m = compute_measurements(mask, 1, calibration=cal)

    assert m.area == pytest.approx(1.0)
    assert m.area_px == 100


def test_measurements_without_calibration_are_none():
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[5:15, 4:14] = 1

    m = compute_measurements(mask, 1)

    assert m.area is None
    assert m.area_px == 100
    assert m.feret is None
    assert m.feret_min is None


def test_measure_mask_returns_measurements_keyed_by_id():
    mask = np.zeros((30, 30), dtype=np.uint16)
    mask[2:7, 2:7] = 1
    mask[10:20, 10:25] = 2

    result = measure_mask(mask, [1, 2])

    assert set(result) == {1, 2}
    assert result[1].area_px == 25
    assert result[2].area_px == 150


def test_measure_mask_raises_for_missing_id():
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[2:5, 2:5] = 1

    with pytest.raises(ValueError):
        measure_mask(mask, [99])


def test_measure_mask_matches_single_cell_measurements():
    cal = Calibration(units="µm", magnitude=10, pixels=100)
    mask = np.zeros((30, 30), dtype=np.uint16)
    mask[2:7, 2:7] = 1
    mask[10:20, 10:25] = 2

    batch = measure_mask(mask, [1, 2], calibration=cal)

    for mask_id in (1, 2):
        single = compute_measurements(mask, mask_id, calibration=cal)
        assert batch[mask_id] == single


def test_feret_of_square_pixel_block():
    cal = Calibration(units="px", magnitude=1, pixels=1)
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[5:15, 4:14] = 1

    m = compute_measurements(mask, 1, calibration=cal)

    assert m.feret_min == pytest.approx(10.0, abs=0.01)
    assert m.feret == pytest.approx(np.sqrt(200), abs=0.01)


def test_feret_of_rectangle_pixel_block():
    cal = Calibration(units="px", magnitude=1, pixels=1)
    mask = np.zeros((30, 30), dtype=np.uint16)
    mask[5:15, 3:23] = 1

    m = compute_measurements(mask, 1, calibration=cal)

    assert m.feret_min == pytest.approx(10.0, abs=0.01)
    assert m.feret == pytest.approx(np.sqrt(500), abs=0.01)


def test_feret_of_circle_is_close_to_diameter():
    cal = Calibration(units="px", magnitude=1, pixels=1)
    y, x = np.ogrid[-50:50, -50:50]
    mask = np.zeros((100, 100), dtype=np.uint16)
    mask[x**2 + y**2 <= 40**2] = 1

    m = compute_measurements(mask, 1, calibration=cal)

    assert m.feret == pytest.approx(80.0, abs=1.5)
    assert m.feret_min == pytest.approx(80.0, abs=1.5)


def test_feret_of_single_pixel_uses_unit_square():
    cal = Calibration(units="px", magnitude=1, pixels=1)
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[5, 5] = 1

    m = compute_measurements(mask, 1, calibration=cal)

    assert m.feret == pytest.approx(np.sqrt(2), abs=0.01)
    assert m.feret_min == pytest.approx(1.0, abs=0.01)


def test_feret_of_one_pixel_wide_line():
    cal = Calibration(units="px", magnitude=1, pixels=1)
    mask = np.zeros((20, 20), dtype=np.uint16)
    mask[5, 2:7] = 1

    m = compute_measurements(mask, 1, calibration=cal)

    assert m.feret == pytest.approx(np.sqrt(26), abs=0.01)
    assert m.feret_min == pytest.approx(1.0, abs=0.01)
