from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.spatial import ConvexHull, QhullError
from skimage.measure import regionprops

from mancha.models.calibration import Calibration

# Each pixel is a unit square, so a region's boundary extends half a pixel
# beyond its pixel centres.
_PIXEL_CORNERS = np.array([
    [-0.5, -0.5],
    [-0.5, 0.5],
    [0.5, -0.5],
    [0.5, 0.5],
])


@dataclass
class Measurements:
    area_px: float
    area: float | None
    major_axis: float | None
    minor_axis: float | None
    feret: float | None
    feret_min: float | None
    perimeter: float | None
    circularity: float
    edge_cell: bool


def measure_mask(
    mask_array: np.ndarray,
    mask_ids: Iterable[int],
    calibration: Calibration | None = None,
) -> dict[int, Measurements]:
    """Measure the given Mask IDs from a label image in a single pass."""
    regions = {region.label: region for region in regionprops(mask_array)}
    height, width = mask_array.shape

    results: dict[int, Measurements] = {}
    for mask_id in mask_ids:
        label = int(mask_id)
        region = regions.get(label)
        if region is None:
            raise ValueError(f"No region found for mask_id {label} in array")
        results[label] = _measure_region(region, (height, width), calibration)
    return results


def compute_measurements(
    mask_array: np.ndarray,
    mask_id: int,
    calibration: Calibration | None = None,
) -> Measurements:
    return measure_mask(mask_array, [mask_id], calibration)[int(mask_id)]


def _measure_region(
    region,
    shape: tuple[int, int],
    calibration: Calibration | None,
) -> Measurements:
    area_px = float(region.area)
    perimeter = float(region.perimeter)
    circularity = (
        (4 * np.pi * area_px) / (perimeter * perimeter)
        if perimeter > 0
        else 1.0
    )

    height, width = shape
    bbox = region.bbox
    edge_cell = (
        bbox[0] == 0 or bbox[1] == 0
        or bbox[2] == height or bbox[3] == width
    )

    factor = calibration.factor if calibration else None
    area_factor = calibration.area_factor if calibration else None

    if factor is not None:
        feret, feret_min = _feret_diameters(region.coords)
    else:
        feret = feret_min = None

    return Measurements(
        area_px=area_px,
        area=area_px * area_factor if area_factor else None,
        major_axis=float(region.axis_major_length) * factor if factor else None,
        minor_axis=float(region.axis_minor_length) * factor if factor else None,
        feret=feret * factor if feret is not None else None,
        feret_min=feret_min * factor if feret_min is not None else None,
        perimeter=perimeter * factor if factor else None,
        circularity=circularity,
        edge_cell=edge_cell,
    )


def _feret_diameters(coords: np.ndarray) -> tuple[float, float]:
    """Return (maximum, minimum) Feret diameters for pixel-square geometry."""
    if len(coords) == 0:
        return 0.0, 0.0

    points = coords[:, ::-1].astype(float)
    vertices = _convex_vertices(points)
    expanded = _convex_vertices(
        (vertices[:, None, :] + _PIXEL_CORNERS[None, :, :]).reshape(-1, 2)
    )
    return _polygon_diameter(expanded), _polygon_min_width(expanded)


def _convex_vertices(points: np.ndarray) -> np.ndarray:
    if len(points) < 3:
        return points
    try:
        return points[ConvexHull(points).vertices]
    except QhullError:
        # Collinear points: keep the endpoints.
        return np.array([points[0], points[-1]])


def _cross(origin: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    return float(
        (a[0] - origin[0]) * (b[1] - origin[1])
        - (a[1] - origin[1]) * (b[0] - origin[0])
    )


def _polygon_diameter(polygon: np.ndarray) -> float:
    """Maximum distance between two points of a convex polygon."""
    count = len(polygon)
    if count < 2:
        return 0.0

    best = 0.0
    j = 1
    for i in range(count):
        a = polygon[i]
        b = polygon[(i + 1) % count]
        while (
            abs(_cross(a, b, polygon[(j + 1) % count]))
            > abs(_cross(a, b, polygon[j])) + 1e-12
        ):
            j = (j + 1) % count
        best = max(
            best,
            float(np.hypot(*(a - polygon[j]))),
            float(np.hypot(*(b - polygon[j]))),
        )
    return best


def _polygon_min_width(polygon: np.ndarray) -> float:
    """Minimum width of a convex polygon (minimum Feret diameter)."""
    count = len(polygon)
    if count < 3:
        return 0.0

    best = float("inf")
    j = 1
    for i in range(count):
        a = polygon[i]
        b = polygon[(i + 1) % count]
        edge = b - a
        length = float(np.hypot(*edge))
        if length == 0:
            continue
        while (
            abs(_cross(a, b, polygon[(j + 1) % count]))
            > abs(_cross(a, b, polygon[j])) + 1e-12
        ):
            j = (j + 1) % count
        width = abs(_cross(a, b, polygon[j])) / length
        best = min(best, width)
    return best
