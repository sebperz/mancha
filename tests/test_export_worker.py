from pathlib import Path

import numpy as np
from PIL import Image
from tifffile import imwrite

from mancha.models.calibration import Calibration
from mancha.models.image_pair import ImagePair
from mancha.models.session import Session
from mancha.workers.export_worker import ExportWorker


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


def _session_with_one_mask(tmp_path: Path) -> Session:
    session = Session.new(tmp_path)
    session.calibration = Calibration(units="px", magnitude=1, pixels=1)
    session.classify("img01", 1, session.cell_types.types[0].id)
    return session


def test_worker_emits_progress_and_finished(qtbot, tmp_path: Path):
    pair = _make_pair(tmp_path)
    worker = ExportWorker(_session_with_one_mask(tmp_path), [pair])

    updates = []
    finished = []
    errors = []
    cancelled = []
    worker.progress.connect(lambda done, total: updates.append((done, total)))
    worker.finished.connect(finished.append)
    worker.failed.connect(errors.append)
    worker.cancelled.connect(lambda: cancelled.append(True))

    worker.run()

    assert updates[0] == (0, 1)
    assert updates[-1] == (1, 1)
    assert len(finished) == 1
    assert finished[0].exists()
    assert errors == []
    assert cancelled == []


def test_worker_emits_cancelled_and_removes_partial_file(qtbot, tmp_path: Path):
    pair = _make_pair(tmp_path)
    worker = ExportWorker(_session_with_one_mask(tmp_path), [pair])

    cancelled = []
    worker.cancelled.connect(lambda: cancelled.append(True))

    worker.cancel()
    worker.run()

    assert cancelled == [True]
    assert list(tmp_path.glob("mancha-*.csv")) == []


def test_worker_emits_failed_when_mask_is_missing(qtbot, tmp_path: Path):
    pair = _make_pair(tmp_path)
    session = _session_with_one_mask(tmp_path)
    pair.mask_path.unlink()
    worker = ExportWorker(session, [pair])

    errors = []
    worker.failed.connect(errors.append)

    worker.run()

    assert len(errors) == 1
    assert "img01_masks.tif" in errors[0]
