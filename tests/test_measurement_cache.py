from mancha.models.measurement import Measurements
from mancha.models.measurement_cache import MeasurementCache


def _measurement(area_px: float) -> Measurements:
    return Measurements(
        area_px=area_px,
        area=None,
        major_axis=None,
        minor_axis=None,
        feret=None,
        feret_min=None,
        perimeter=None,
        circularity=1.0,
        edge_cell=False,
    )


def test_cache_returns_stored_measurement():
    cache = MeasurementCache()
    measurement = _measurement(42)

    cache.put("img_01", 3, measurement)

    assert cache.get("img_01", 3) == measurement
    assert cache.get("img_01", 4) is None
    assert cache.get("other", 3) is None


def test_get_many_returns_only_cached_ids():
    cache = MeasurementCache()
    first = _measurement(10)
    second = _measurement(20)
    cache.put("img_01", 1, first)
    cache.put("img_01", 2, second)

    result = cache.get_many("img_01", [1, 2, 3])

    assert result == {1: first, 2: second}


def test_clear_removes_every_measurement():
    cache = MeasurementCache()
    cache.put("img_01", 1, _measurement(10))

    cache.clear()

    assert cache.get("img_01", 1) is None
