import csv
from datetime import date
from pathlib import Path
from typing import Callable

from mancha.models.session import Session
from mancha.models.image_pair import ImagePair
from mancha.models.measurement import measure_mask
from mancha.models.naming import cell_name
from tifffile import imread

COLUMNS = [
    "image", "mask_id", "cell_type", "cell_name",
    "area", "major_axis", "minor_axis",
    "feret", "feret_min", "perimeter",
    "circularity", "calibration", "edge_cell",
]


class ExportCancelled(Exception):
    """Raised when the user cancels an in-progress CSV export."""


def export_csv(
    session: Session,
    pairs: list[ImagePair],
    output_folder: Path | None = None,
    progress: Callable[[int, int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> Path:
    output_folder = output_folder or session.folder
    filename = f"mancha-{date.today().strftime('%Y%m%d')}.csv"
    output_path = output_folder / filename

    cal_str = ""
    if session.calibration:
        cal_str = f"{session.calibration.factor} {session.calibration.units}/px"

    total = sum(
        len(session.classifications.get(pair.stem, {})) for pair in pairs
    )
    done = 0
    if progress:
        progress(done, total)

    try:
        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()

            for pair in pairs:
                classifications = session.classifications.get(pair.stem, {})
                if not classifications:
                    continue

                if should_cancel and should_cancel():
                    raise ExportCancelled()

                cached = session.measurements.get_many(
                    pair.stem, classifications.keys()
                )
                missing = [
                    int(mask_id)
                    for mask_id in classifications
                    if int(mask_id) not in cached
                ]
                if missing:
                    if should_cancel and should_cancel():
                        raise ExportCancelled()
                    masks = imread(pair.mask_path)
                    computed = measure_mask(
                        masks, missing, session.calibration
                    )
                    session.measurements.put_many(pair.stem, computed)
                    cached.update(computed)

                for mask_id, cell_type_id in classifications.items():
                    if should_cancel and should_cancel():
                        raise ExportCancelled()

                    ct = session.cell_types.get(cell_type_id)
                    cell_type_name = ct.name if ct else cell_type_id

                    m = cached[int(mask_id)]

                    writer.writerow({
                        "image": pair.source_path.name,
                        "mask_id": str(mask_id),
                        "cell_type": cell_type_name,
                        "cell_name": cell_name(cell_type_name, mask_id),
                        "area": f"{m.area:.2f}" if m.area else "",
                        "major_axis": f"{m.major_axis:.2f}" if m.major_axis else "",
                        "minor_axis": f"{m.minor_axis:.2f}" if m.minor_axis else "",
                        "feret": f"{m.feret:.2f}" if m.feret else "",
                        "feret_min": f"{m.feret_min:.2f}" if m.feret_min else "",
                        "perimeter": f"{m.perimeter:.2f}" if m.perimeter else "",
                        "circularity": f"{m.circularity:.4f}",
                        "calibration": cal_str,
                        "edge_cell": str(m.edge_cell),
                    })

                    done += 1
                    if progress:
                        progress(done, total)
    except ExportCancelled:
        output_path.unlink(missing_ok=True)
        raise

    return output_path
