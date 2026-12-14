from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.orchestrator import Orchestrator
from app.services.export import ExportService
from app.services.label import LabelService
from app.services.pdf import PdfService
from app.settings import ConfigurationStore


@pytest.fixture(name="qt_app")
def make_qt_app(monkeypatch: pytest.MonkeyPatch) -> Iterator[QApplication]:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    application = QApplication([])
    try:
        yield application
    finally:
        application.shutdown()


@pytest.fixture(name="desktop_session")
def make_desktop_session(qt_app: QApplication, tmp_path: Path) -> Iterator[tuple[MainWindow, Orchestrator]]:
    main = MainWindow()
    try:
        yield main, Orchestrator(
            main,
            pdf_service=PdfService(2.2),
            label_service=LabelService(),
            export_service=ExportService(),
            settings=ConfigurationStore(tmp_path / "conf" / "config.json"),
        )
    finally:
        main.close()
        qt_app.processEvents()
