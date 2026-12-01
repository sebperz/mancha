from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from mancha.models.csv_export import ExportCancelled, export_csv
from mancha.models.image_pair import ImagePair
from mancha.models.session import Session


class ExportWorker(QObject):
    progress = Signal(int, int)
    finished = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(
        self,
        session: Session,
        pairs: list[ImagePair],
        output_folder: Path | None = None,
    ):
        super().__init__()
        self._session = session
        self._pairs = pairs
        self._output_folder = output_folder
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    @Slot()
    def run(self) -> None:
        try:
            path = export_csv(
                self._session,
                self._pairs,
                self._output_folder,
                progress=lambda done, total: self.progress.emit(done, total),
                should_cancel=lambda: self._cancelled,
            )
        except ExportCancelled:
            self.cancelled.emit()
        except Exception as exc:  # noqa: BLE001 - report any export failure
            self.failed.emit(str(exc))
        else:
            self.finished.emit(path)
