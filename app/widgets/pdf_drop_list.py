from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent, QResizeEvent
from PySide6.QtWidgets import QListWidget, QWidget

from app.icons import load_icon
from app.styles import load_stylesheet
from app.ui.generated.ui_pdf_drop_hint import Ui_PdfDropHint
from app.widgets._pdf_drop import pdf_paths


class PdfDropList(QListWidget):
    """File list with PDF drag-and-drop and a centered empty-state hint."""

    pdfsDropped = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.DragDropMode.DropOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.hint = QWidget(self.viewport())
        ui = Ui_PdfDropHint()
        ui.setupUi(self.hint)  # pyright: ignore[reportUnknownMemberType]
        self.hint.setStyleSheet(load_stylesheet("pdf_drop_hint.qss"))
        self.hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        ui.hintLayout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        file_icon = load_icon("pdf")
        ui.fileIcon.setPixmap(file_icon.pixmap(QSize(36, 36), self.devicePixelRatioF()))
        self.model().rowsInserted.connect(self.refresh_hint)
        self.model().rowsRemoved.connect(self.refresh_hint)
        self.refresh_hint()

    def refresh_hint(self, *_args: object) -> None:
        self.hint.setVisible(self.count() == 0)
        self.position_hint()

    def position_hint(self) -> None:
        area = self.viewport().rect()
        width = min(max(120, area.width() - 24), 225)
        height = 190
        self.hint.setGeometry((area.width() - width) // 2, (area.height() - height) // 2, width, height)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.position_hint()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if pdf_paths(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if pdf_paths(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = pdf_paths(event)
        if paths:
            self.pdfsDropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()
