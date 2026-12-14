from PySide6.QtCore import Slot
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QWidget

from app.settings import SafetyMargins
from app.ui.generated.ui_settings_dialog import Ui_SettingsDialog


class SettingsDialog(QDialog):
    def __init__(self, margins: SafetyMargins, parent: QWidget) -> None:
        super().__init__(parent)
        ui = Ui_SettingsDialog()
        ui.setupUi(self)  # pyright: ignore[reportUnknownMemberType]
        self._fields = (ui.topMargin, ui.bottomMargin, ui.leftMargin, ui.rightMargin)
        self._set_margins(margins)
        ui.buttonBox.accepted.connect(self.accept)  # pylint: disable=no-member
        ui.buttonBox.rejected.connect(self.reject)  # pylint: disable=no-member
        ui.buttonBox.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(self._restore_defaults)

    def margins(self) -> SafetyMargins:
        return SafetyMargins(*(field.value() for field in self._fields))

    def _set_margins(self, margins: SafetyMargins) -> None:
        for field, value in zip(self._fields, margins, strict=True):
            field.setValue(value)

    @Slot()
    def _restore_defaults(self) -> None:
        self._set_margins(SafetyMargins())
