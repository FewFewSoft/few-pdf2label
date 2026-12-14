from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QWidget

from app.icons import load_icon
from app.styles import load_stylesheet
from app.ui.generated.ui_actions_panel import Ui_ActionsPanel


# The panel retains its controls to synchronize their enabled and displayed states.
class ActionsPanel(QFrame):  # pylint: disable=too-many-instance-attributes
    autoRequested = Signal()
    manualRequested = Signal()
    clearRequested = Signal()
    rotationRequested = Signal(int)
    exportRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ui = Ui_ActionsPanel()
        ui.setupUi(self)  # pyright: ignore[reportUnknownMemberType]
        self.setStyleSheet(load_stylesheet("actions_panel.qss"))
        self.auto_btn = ui.autoButton
        self.manual_btn = ui.manualButton
        self._selection_group = ui.selectionGroup
        self.clear_btn = ui.clearButton
        self.rotate_left = ui.rotateLeftButton
        self.rotate_right = ui.rotateRightButton
        self.save_btn = ui.accentButton
        self.label_preview = ui.labelPreview
        self.preview_zoom_out_btn = ui.previewZoomOutButton
        self.preview_zoom_in_btn = ui.previewZoomInButton
        self.preview_actual_btn = ui.previewActualButton
        self.preview_fit_btn = ui.previewFitButton
        self.preview_fit_btn.setIcon(load_icon("fit"))
        self.preview_zoom_out_btn.clicked.connect(lambda: self.label_preview.zoom(-1))
        self.preview_zoom_in_btn.clicked.connect(lambda: self.label_preview.zoom(1))
        self.preview_actual_btn.clicked.connect(lambda: self.label_preview.set_fit(False))
        self.preview_fit_btn.clicked.connect(lambda: self.label_preview.set_fit(True))
        self.label_preview.viewChanged.connect(self._update_preview_controls)

        self.set_selection_controls(has_page=False, has_selection=False, armed=False)

        self.save_btn.clicked.connect(self.exportRequested)
        self.auto_btn.clicked.connect(self.autoRequested)
        self.manual_btn.clicked.connect(self.manualRequested)
        self.clear_btn.clicked.connect(self.clearRequested)
        self.rotate_left.clicked.connect(lambda: self.rotationRequested.emit(-90))
        self.rotate_right.clicked.connect(lambda: self.rotationRequested.emit(90))

    def _update_preview_controls(self) -> None:
        preview = self.label_preview
        available = preview.original_pixmap is not None
        self.preview_actual_btn.setText(f"{preview.zoom_factor:.0%}" if available else "100%")
        self.preview_zoom_out_btn.setEnabled(available and preview.can_zoom(-1))
        self.preview_zoom_in_btn.setEnabled(available and preview.can_zoom(1))
        self.preview_actual_btn.setEnabled(available)
        self.preview_fit_btn.setEnabled(available)

    def set_selection_controls(self, *, has_page: bool, has_selection: bool, armed: bool) -> None:
        self.auto_btn.setEnabled(has_page)
        self.manual_btn.setEnabled(has_page)
        self.clear_btn.setEnabled(has_selection or armed)
        self.rotate_left.setEnabled(has_selection)
        self.rotate_right.setEnabled(has_selection)
        self.save_btn.setEnabled(has_selection)

    def mark_selection_manual(self) -> None:
        self.manual_btn.setChecked(True)

    def clear_selection_origin(self) -> None:
        button = self._selection_group.checkedButton()
        if button is not None:
            self._selection_group.setExclusive(False)
            button.setChecked(False)
            self._selection_group.setExclusive(True)
