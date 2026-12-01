from pathlib import Path

import numpy as np
from PIL import Image
from tifffile import imwrite

from mancha.models.calibration import Calibration
from mancha.models.image_pair import ImagePair
from mancha.models.session import Session
from mancha.widgets.main_window import MainWindow


def _make_pair(tmp_path: Path, stem: str = "img01") -> ImagePair:
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    mask = np.zeros((10, 10), dtype=np.uint16)
    mask[2:5, 2:5] = 1
    Image.fromarray(image).save(tmp_path / f"{stem}.jpg")
    imwrite(tmp_path / f"{stem}_masks.tif", mask)
    return ImagePair(
        source_path=tmp_path / f"{stem}.jpg",
        mask_path=tmp_path / f"{stem}_masks.tif",
        stem=stem,
    )


def test_export_runs_in_background_and_reports_finished(qtbot, tmp_path: Path):
    pair = _make_pair(tmp_path)
    session = Session.new(tmp_path)
    session.calibration = Calibration(units="px", magnitude=1, pixels=1)
    session.classify("img01", 1, session.cell_types.types[0].id)

    window = MainWindow()
    qtbot.addWidget(window)
    window._session = session
    window._pairs = [pair]

    window._on_export_csv()

    qtbot.waitUntil(
        lambda: "Exported:" in window.statusBar().currentMessage(),
        timeout=10000,
    )
    assert list(tmp_path.glob("mancha-*.csv"))
    assert window._export_thread is None
