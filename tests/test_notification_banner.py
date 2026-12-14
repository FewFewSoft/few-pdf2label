from collections.abc import Iterator
from html import escape
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QApplication

from app.widgets import notification_banner
from app.widgets.notification_banner import NotificationBanner


@pytest.fixture(name="banner")
def make_banner(qt_app: QApplication) -> Iterator[NotificationBanner]:
    widget = NotificationBanner()
    try:
        yield widget
    finally:
        widget.close()
        qt_app.processEvents()


def test_notification_visibility_replacement_and_close(banner: NotificationBanner) -> None:
    assert banner.isHidden()
    assert not banner.sizePolicy().retainSizeWhenHidden()

    banner.success("Saved")
    assert banner.isVisible()
    assert banner.message.text() == "Saved"
    assert banner.message.wordWrap()
    assert banner.message.toolTip() == ""
    banner.warning("No selection")
    assert banner.message.text() == "No selection"
    banner.error("<Invalid PDF>")
    assert banner.message.text() == "&lt;Invalid PDF&gt;"

    banner.close_button.click()
    assert banner.isHidden()
    assert banner.message.text() == ""


@pytest.mark.parametrize("outcome", ["selected", "missing", "launch error"])
def test_notification_export_link(
    banner: NotificationBanner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outcome: str
) -> None:
    output = tmp_path / "parcel & label.pdf"
    output.touch()
    calls: list[list[str]] = []

    def launch(args: list[str], *, shell: bool) -> None:
        assert shell is False
        calls.append(args)
        if outcome == "launch error":
            raise OSError("Explorer unavailable")

    monkeypatch.setattr(notification_banner, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(notification_banner.subprocess, "Popen", launch)

    banner.success("Exported:", output)
    assert banner.message.text() == f'Exported: <a style="color:#e5ccff" href="reveal">{escape(output.name)}</a>'
    assert not banner.message.wordWrap()
    assert banner.message.toolTip() == f"<qt>{escape(str(output))}</qt>"
    if outcome == "missing":
        output.unlink()
    # PySide exposes the bound signal at runtime.
    banner.message.linkActivated.emit("reveal")  # pylint: disable=no-member

    expected = ["explorer.exe", "/select,", str(output)]
    assert calls == ([] if outcome == "missing" else [expected])
    if outcome == "selected":
        assert 'href="reveal"' in banner.message.text()
        banner.warning("Replaced")
    elif outcome == "missing":
        assert "no longer available" in banner.message.text()
    else:
        assert "Explorer unavailable" in banner.message.text()
    assert 'href="reveal"' not in banner.message.text()
    assert banner.message.wordWrap()
    assert banner.message.toolTip() == ""
    banner.message.linkActivated.emit("reveal")  # pylint: disable=no-member
    assert calls == ([] if outcome == "missing" else [expected])


def test_dismiss_export_link(banner: NotificationBanner, tmp_path: Path) -> None:
    banner.success("Exported:", tmp_path / "parcel.pdf")
    banner.close_button.click()

    assert banner.isHidden()
    assert banner.message.text() == ""
    assert banner.message.toolTip() == ""
