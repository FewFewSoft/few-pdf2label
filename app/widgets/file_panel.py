import os
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal, Slot
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QListWidgetItem, QPushButton, QWidget

from app.icons import load_icon
from app.styles import load_stylesheet
from app.ui.generated.ui_file_panel import Ui_FilePanel


class FilePanel(QWidget):
    pathsAdded = Signal(list)
    currentFileChanged = Signal()
    settingsRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ui = Ui_FilePanel()
        ui.setupUi(self)  # pyright: ignore[reportUnknownMemberType]
        ui.accentButton.setIcon(load_icon("add"))
        ui.removeButton.setIcon(load_icon("remove"))
        ui.settingsButton.setIcon(load_icon("settings"))
        self._pdf_icon = load_icon("pdf")
        self.add_btn = ui.accentButton
        self.remove_btn = ui.removeButton
        self.settings_btn = ui.settingsButton
        self.file_list = ui.fileList

        self.add_btn.clicked.connect(self._choose_pdfs)
        self.remove_btn.clicked.connect(self._remove_selected)
        self.settings_btn.clicked.connect(self.settingsRequested)
        self.file_list.pdfsDropped.connect(self.pathsAdded)
        self.file_list.currentRowChanged.connect(self._notify_current_file_changed)
        self.file_list.itemSelectionChanged.connect(self._update_remove_button)  # pylint: disable=no-member

    def _choose_pdfs(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Select PDF files", "", "PDF documents (*.pdf)")
        self.pathsAdded.emit(paths)

    @Slot(int)
    def _notify_current_file_changed(self, _row: int) -> None:
        self.currentFileChanged.emit()

    @staticmethod
    def _item_path(item: QListWidgetItem) -> str:
        path: object = item.data(Qt.ItemDataRole.UserRole)
        assert isinstance(path, str)
        return path

    def current_path(self) -> str | None:
        row = self.file_list.currentRow()
        return self._item_path(self.file_list.item(row)) if row >= 0 else None

    def file_paths(self) -> list[str]:
        return [self._item_path(self.file_list.item(row)) for row in range(self.file_list.count())]

    def select_first_if_needed(self) -> None:
        if self.file_list.count() and self.file_list.currentRow() < 0:
            self.file_list.setCurrentRow(0)

    def select_pdf(self, path: str) -> None:
        key = os.path.normcase(os.path.abspath(path))
        for row, existing in enumerate(self.file_paths()):
            if os.path.normcase(os.path.abspath(existing)) == key:
                self.file_list.setCurrentRow(row)
                return
        self.add_file_row(path)
        self.file_list.setCurrentRow(self.file_list.count() - 1)

    def add_file_row(self, path: str) -> None:
        item = QListWidgetItem()
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setSizeHint(QSize(230, 52))
        self.file_list.addItem(item)
        row = QWidget()
        row.setStyleSheet(load_stylesheet("file_row.qss"))
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 2, 6, 2)
        layout.setSpacing(4)
        name = QPushButton(self._pdf_icon, Path(path).name)
        name.setIconSize(QSize(24, 24))
        name.setToolTip(path)
        name.setStyleSheet(load_stylesheet("file_name.qss"))
        name.clicked.connect(lambda checked=False, entry=item: self.file_list.setCurrentItem(entry))
        layout.addWidget(name, 1)
        self.file_list.setItemWidget(item, row)
        self.file_list.refresh_hint()

    def _remove_file_item(self, item: QListWidgetItem) -> None:
        row = self.file_list.row(item)
        if row < 0:
            return
        was_current = row == self.file_list.currentRow()
        with QSignalBlocker(self.file_list):
            self.file_list.takeItem(row)
            count = self.file_list.count()
            if was_current and count:
                self.file_list.setCurrentRow(min(row, count - 1))
        self.file_list.refresh_hint()
        self._update_remove_button()
        if was_current or not count:
            self.currentFileChanged.emit()

    def _update_remove_button(self) -> None:
        self.remove_btn.setEnabled(bool(self.file_list.selectedItems()))

    def _remove_selected(self) -> None:
        for item in self.file_list.selectedItems():
            self._remove_file_item(item)
