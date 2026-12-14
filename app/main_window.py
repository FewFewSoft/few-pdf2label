from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMainWindow

from app.styles import load_stylesheet
from app.ui.generated.ui_main_window import Ui_MainWindow

ASSET_DIR = Path(__file__).resolve().parent


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        ui = Ui_MainWindow()
        ui.setupUi(self)  # pyright: ignore[reportUnknownMemberType]
        self.notification = ui.notificationBanner
        self.file_panel = ui.filePanel
        self.pdf_viewer = ui.pdfViewer
        self.actions_panel = ui.actionsPanel
        self.label_preview = self.actions_panel.label_preview

        splitter = ui.splitter
        splitter.setStretchFactor(1, 1)
        self.setStyleSheet(load_stylesheet("default.qss"))
        self._ui = ui
        ui.labelArtwork.load_artwork("elfew-winking.png")
        ui.labelSection.installEventFilter(self)
        ui.labelArtwork.set_preferred_width(ui.labelSection.width())

        icon_path = ASSET_DIR / "few-pdf2label.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # Keep the file list at its normal width initially, but allow expansion.
        QTimer.singleShot(
            0, splitter, lambda: splitter.setSizes([255, max(420, splitter.width() - 255 - 275 - 24), 275])
        )

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        ui = self._ui
        if watched is ui.labelSection and event.type() == QEvent.Type.Resize:
            ui.labelArtwork.set_preferred_width(ui.labelSection.width())
        return super().eventFilter(watched, event)
