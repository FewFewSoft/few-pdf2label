from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QPoint, QTimer
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QDoubleSpinBox

from app.main_window import MainWindow
from app.orchestrator import Orchestrator
from app.services.export import ExportService
from app.services.label import LabelService
from app.services.pdf import PdfService
from app.settings import ConfigurationStore, SafetyMargins
from app.widgets.settings_dialog import SettingsDialog

Button = QDialogButtonBox.StandardButton


def _window_with_settings(path: Path) -> MainWindow:
    window = MainWindow()
    Orchestrator(
        window,
        pdf_service=PdfService(2.2),
        label_service=LabelService(),
        export_service=ExportService(),
        settings=ConfigurationStore(path),
    )
    window.label_preview.set_image(np.full((1800, 1200, 3), 255, dtype=np.uint8))
    window.show()
    QApplication.processEvents()
    return window


def _use_dialog(window: MainWindow, action: Callable[[SettingsDialog, QDialogButtonBox], None]) -> None:
    visited: list[SettingsDialog] = []
    errors: list[Exception] = []

    def interact() -> None:
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, SettingsDialog)
        try:
            assert dialog.parentWidget() is window
            buttons = dialog.findChild(QDialogButtonBox, "buttonBox")
            assert isinstance(buttons, QDialogButtonBox)
            assert buttons.standardButtons() == Button.Ok | Button.Cancel | Button.RestoreDefaults
            action(dialog, buttons)
            visited.append(dialog)
        except Exception as error:  # pylint: disable=broad-exception-caught
            errors.append(error)
            dialog.reject()

    QTimer.singleShot(0, interact)
    window.file_panel.settings_btn.click()
    if errors:
        raise errors[0]
    assert len(visited) == 1


def _guide_color(window: MainWindow) -> tuple[int, int, int]:
    preview = window.label_preview
    area = preview.contentsRect()
    label_height = min(area.height(), area.width() * 1.5)
    sample = QPoint(area.center().x(), area.top() + round((area.height() - label_height) / 2) + 2)
    color = preview.grab().toImage().pixelColor(sample)
    return color.red(), color.green(), color.blue()


def test_settings_modal_accept_cancel_restore_and_reload(qt_app: QApplication, tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    window = _window_with_settings(path)
    panel = window.file_panel
    try:
        assert panel.settings_btn.toolTip() == "Settings"
        assert panel.settings_btn.size() == panel.remove_btn.size() == panel.add_btn.size()
        assert panel.settings_btn.geometry().right() > panel.remove_btn.geometry().right()
        assert _guide_color(window) == (255, 255, 255)

        def edit(dialog: SettingsDialog, buttons: QDialogButtonBox) -> None:
            assert dialog.margins() == (0, 0, 0, 0)
            for name, value in zip(
                ("topMargin", "bottomMargin", "leftMargin", "rightMargin"), (20, 2, 3, 4), strict=True
            ):
                field = dialog.findChild(QDoubleSpinBox, name)
                assert isinstance(field, QDoubleSpinBox)
                assert field.minimum() == 0
                assert field.singleStep() == 0.1
                assert field.suffix() == " mm"
                field.setValue(value)
            buttons.button(Button.Ok).click()

        _use_dialog(window, edit)
        red_guide = _guide_color(window)
        assert red_guide[0] == 255 and 0 < red_guide[1] == red_guide[2] < 255

        def cancel_restore(dialog: SettingsDialog, buttons: QDialogButtonBox) -> None:
            assert dialog.margins() == (20, 2, 3, 4)
            buttons.button(Button.RestoreDefaults).click()
            assert dialog.margins() == (0, 0, 0, 0)
            buttons.button(Button.Cancel).click()

        saved = path.read_bytes()
        _use_dialog(window, cancel_restore)
        assert path.read_bytes() == saved
        assert _guide_color(window) == red_guide
    finally:
        window.close()
        qt_app.processEvents()

    reopened = _window_with_settings(path)
    try:
        assert _guide_color(reopened) == red_guide

        def accept_restore(dialog: SettingsDialog, buttons: QDialogButtonBox) -> None:
            assert dialog.margins() == (20, 2, 3, 4)
            buttons.button(Button.RestoreDefaults).click()
            buttons.button(Button.Ok).click()

        _use_dialog(reopened, accept_restore)
        assert _guide_color(reopened) == (255, 255, 255)
        assert ConfigurationStore(path).load() == SafetyMargins()
        qt_app.processEvents()
    finally:
        reopened.close()


def test_invalid_configuration_uses_safe_defaults_until_accepted(qt_app: QApplication, tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    invalid = b"{ broken"
    path.write_bytes(invalid)
    window = _window_with_settings(path)

    def restore(dialog: SettingsDialog, buttons: QDialogButtonBox) -> None:
        assert dialog.margins() == SafetyMargins()
        buttons.button(Button.RestoreDefaults).click()
        buttons.button(Button.Cancel).click()

    try:
        assert _guide_color(window) == (255, 255, 255)
        assert "Could not load settings" in window.notification.message.text()
        _use_dialog(window, restore)
        assert path.read_bytes() == invalid
        assert list(tmp_path.iterdir()) == [path]
        _use_dialog(window, lambda dialog, buttons: buttons.button(Button.Ok).click())
        (backup,) = tmp_path.glob("config.json.*.invalid")
        assert backup.read_bytes() == invalid
        assert ConfigurationStore(path).load() == SafetyMargins()
    finally:
        window.close()
        qt_app.processEvents()


def test_atomic_replace_failure_preserves_saved_and_applied_settings(
    qt_app: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "config.json"
    store = ConfigurationStore(path)
    store.save(SafetyMargins(top=20))
    original = path.read_bytes()
    window = _window_with_settings(path)

    def fail_replace(source: Path, target: Path) -> None:
        assert target == path
        assert source.parent == path.parent
        assert ConfigurationStore(source).load() == SafetyMargins()
        assert path.read_bytes() == original
        raise OSError("Replacement failed")

    def try_restore(dialog: SettingsDialog, buttons: QDialogButtonBox) -> None:
        assert dialog.margins() == SafetyMargins(top=20)
        buttons.button(Button.RestoreDefaults).click()
        buttons.button(Button.Ok).click()

    def cancel(dialog: SettingsDialog, buttons: QDialogButtonBox) -> None:
        assert dialog.margins() == SafetyMargins(top=20)
        buttons.button(Button.Cancel).click()

    try:
        previous_guide = _guide_color(window)
        with monkeypatch.context() as patch:
            patch.setattr("app.settings.os.replace", fail_replace)
            _use_dialog(window, try_restore)
        assert "Replacement failed" in window.notification.message.text()
        assert _guide_color(window) == previous_guide
        assert path.read_bytes() == original
        assert list(tmp_path.iterdir()) == [path]
        _use_dialog(window, cancel)
    finally:
        window.close()
        qt_app.processEvents()
