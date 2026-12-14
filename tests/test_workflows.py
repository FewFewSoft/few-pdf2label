from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pymupdf as fitz
import pytest
from PIL import Image
from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, QRectF, QStandardPaths, Qt, QUrl
from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QPixmap, QWheelEvent
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QPushButton, QWidget

from app import label, orchestrator, pdf
from app.label import DPI, Crop
from app.main_window import MainWindow
from app.pdf import RGBImage
from app.services.label import LabelService
from app.settings import SafetyMargins
from app.widgets._painting import pixmap_from_rgb


@pytest.fixture(name="window")
def session_window(desktop_session: tuple[MainWindow, orchestrator.Orchestrator]) -> MainWindow:
    return desktop_session[0]


@pytest.fixture(name="controller")
def session_controller(
    desktop_session: tuple[MainWindow, orchestrator.Orchestrator],
) -> orchestrator.Orchestrator:
    return desktop_session[1]


def make_pdf(path: Path, pages: int = 1, marked: bool = False) -> Path:
    with fitz.open() as document:
        for index in range(pages):
            page = document.new_page(width=100 + index * 10, height=150)
            if marked:
                page.draw_rect(fitz.Rect(5, 5, 15, 20), fill=(0, 0, 0))  # pyright: ignore[reportUnknownMemberType]
        document.save(path)  # pyright: ignore[reportUnknownMemberType]
    return path


def test_file_drop_loads_only_local_pdfs(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    source = make_pdf(tmp_path / "source.PDF")
    second = make_pdf(tmp_path / "second.pdf")
    file_list = window.file_panel.file_list
    mime = QMimeData()
    pdf_url = QUrl.fromLocalFile(str(source))
    second_url = QUrl.fromLocalFile(str(second))
    for urls, accepted, expected in (
        ([pdf_url, QUrl("https://example.com/remote.pdf")], False, []),
        ([pdf_url, second_url, pdf_url], True, [str(source), str(second)]),
        ([second_url], True, [str(source), str(second)]),
    ):
        mime.setUrls(urls)
        event = QDropEvent(
            QPointF(), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
        )
        file_list.dropEvent(event)
        assert event.isAccepted() == accepted
        assert window.file_panel.file_paths() == expected
    assert controller.rendered_page is not None
    assert controller.rendered_page.source == str(source)


@pytest.mark.parametrize("target", ["source", "label"])
def test_preview_drop_selects_document_through_file_panel(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path, target: str
) -> None:
    first = make_pdf(tmp_path / "first.pdf")
    second = make_pdf(tmp_path / "second.PDF")
    preview = window.pdf_viewer.preview if target == "source" else window.label_preview
    file_panel = window.file_panel
    requests = QSignalSpy(preview.documentSelectionRequested)
    changes = QSignalSpy(file_panel.currentFileChanged)

    def drop(urls: list[QUrl], *, accepted: bool) -> None:
        mime = QMimeData()
        mime.setUrls(urls)
        enter = QDragEnterEvent(
            QPointF(), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
        )
        QApplication.sendEvent(preview, enter)
        assert enter.isAccepted() == accepted
        if accepted:
            event = QDropEvent(
                QPointF(), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
            )
            QApplication.sendEvent(preview, event)
            assert event.isAccepted()

    first_url = QUrl.fromLocalFile(str(first))
    second_url = QUrl.fromLocalFile(str(second))
    drop([first_url, second_url], accepted=False)
    drop([QUrl("https://example.com/remote.pdf")], accepted=False)
    assert requests.count() == changes.count() == 0

    for index, source in enumerate((first, second, first), start=1):
        drop([QUrl.fromLocalFile(str(source))], accepted=True)
        assert requests.count() == changes.count() == index
        assert file_panel.current_path() == str(source)
        assert controller.rendered_page is not None
        assert controller.rendered_page.source == str(source)

    drop([first_url], accepted=True)
    assert requests.count() == 4
    assert changes.count() == 3
    assert file_panel.file_paths() == [str(first), str(second)]


def test_page_navigation_and_file_removal(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    assert not window.file_panel.remove_btn.isEnabled()
    assert not window.pdf_viewer.page_number.isEnabled()
    assert not window.pdf_viewer.previous_btn.isEnabled()
    assert not window.pdf_viewer.next_btn.isEnabled()

    source = make_pdf(tmp_path / "source.pdf", pages=3)
    controller.add_pdf_paths([str(source)])
    assert window.file_panel.remove_btn.isEnabled()
    assert window.pdf_viewer.page_number.text() == "1"
    assert not window.pdf_viewer.previous_btn.isEnabled()
    assert window.pdf_viewer.next_btn.isEnabled()

    window.pdf_viewer.page_number.selectAll()
    QTest.keyClicks(window.pdf_viewer.page_number, "3")
    QTest.keyClick(window.pdf_viewer.page_number, Qt.Key.Key_Return)
    assert window.pdf_viewer.page_number.text() == "3"
    assert controller.rendered_page is not None and controller.rendered_page.index == 2
    assert window.pdf_viewer.previous_btn.isEnabled()
    assert not window.pdf_viewer.next_btn.isEnabled()

    window.pdf_viewer.page_number.selectAll()
    QTest.keyClicks(window.pdf_viewer.page_number, "9")
    QTest.keyClick(window.pdf_viewer.page_number, Qt.Key.Key_Return)
    assert window.pdf_viewer.page_number.text() == "3"
    window.pdf_viewer.previous_btn.click()
    assert window.pdf_viewer.page_number.text() == "2"

    window.file_panel.file_list.clearSelection()
    assert not window.file_panel.remove_btn.isEnabled()
    window.file_panel.file_list.item(0).setSelected(True)
    window.file_panel.remove_btn.click()
    assert not window.file_panel.file_paths()
    assert not window.file_panel.remove_btn.isEnabled()
    assert not window.pdf_viewer.page_number.isEnabled()
    assert not window.pdf_viewer.previous_btn.isEnabled()
    assert not window.pdf_viewer.next_btn.isEnabled()


def test_source_rotation_rearms_selection_and_rotates_crop_coordinates(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = make_pdf(tmp_path / "source.pdf", pages=2, marked=True)
    original_file = source.read_bytes()
    viewer = window.pdf_viewer
    actions = window.actions_panel
    right = viewer.findChild(QPushButton, "rotateSourceRightButton")
    left = viewer.findChild(QPushButton, "rotateSourceLeftButton")
    assert right is not None and left is not None
    assert not right.isEnabled() and not left.isEnabled()

    detected_pages: list[pdf.RenderedPage] = []

    def detect(_service: LabelService, page: pdf.RenderedPage) -> Crop:
        detected_pages.append(page)
        return (15, 15, 50, 60)

    monkeypatch.setattr(LabelService, "detect", detect)
    controller.add_pdf_paths([str(source)])
    original = controller.rendered_page
    assert original is not None
    actions.auto_btn.click()
    assert actions.auto_btn.isChecked() and actions.save_btn.isEnabled()
    viewer.hand_btn.click()

    right.click()
    rotated = controller.rendered_page
    assert rotated is not None and rotated is not original
    np.testing.assert_array_equal(rotated.rgb, np.rot90(original.rgb, -1))
    assert viewer.preview.image_size == (rotated.rgb.shape[1], rotated.rgb.shape[0])
    assert detected_pages == [original]
    assert controller.current_crop is None and viewer.preview.crop is None
    assert not actions.save_btn.isEnabled() and not actions.preview_actual_btn.isEnabled()
    assert actions.manual_btn.isChecked() and not actions.auto_btn.isChecked()
    assert viewer.manual_armed and viewer.cursor_btn.isChecked()

    viewer.preview.resize(480, 540)
    viewer.zoom_percent_btn.click()
    start = viewer.preview.map_to_view(QPointF(20, 25)).toPoint()
    end = viewer.preview.map_to_view(QPointF(70, 85)).toPoint()
    drag_preview(viewer.preview, start, end)
    edge = viewer.preview.map_to_view(QPointF(45, 25)).toPoint()
    drag_preview(viewer.preview, edge, edge + QPoint(15, -10))
    assert controller.current_crop == (20, 15, 50, 70)
    np.testing.assert_array_equal(controller.current_label(), label.crop_to_4x6(rotated.rgb, (20, 15, 50, 70)))

    actions.auto_btn.click()
    assert len(detected_pages) == 2 and detected_pages[-1] is rotated
    left.click()
    restored = controller.rendered_page
    assert restored is not None
    np.testing.assert_array_equal(restored.rgb, original.rgb)

    right.click()
    viewer.next_btn.click()
    viewer.previous_btn.click()
    reloaded = controller.rendered_page
    assert reloaded is not None
    np.testing.assert_array_equal(reloaded.rgb, original.rgb)
    assert not viewer.manual_armed and source.read_bytes() == original_file


def test_non_pdf_source_clears_previous_label(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    source = make_pdf(tmp_path / "source.pdf")
    invalid = tmp_path / "image.pdf"
    image = BytesIO()
    Image.new("RGB", (16, 16)).save(image, format="PNG")
    invalid.write_bytes(image.getvalue())

    window.file_panel.pathsAdded.emit([str(source), str(invalid)])
    window.actions_panel.manual_btn.click()
    window.pdf_viewer.cropSelected.emit((0, 0, 100, 100))
    assert window.actions_panel.save_btn.isEnabled()

    window.file_panel.file_list.setCurrentRow(1)

    assert controller.rendered_page is None
    assert controller.current_crop is None
    assert window.pdf_viewer.preview.original_pixmap is None
    assert window.label_preview.original_pixmap is None
    assert not window.pdf_viewer.page_number.isEnabled()
    assert not window.actions_panel.save_btn.isEnabled()
    assert "Could not open PDF." in window.notification.message.text()


def test_removing_current_file_loads_replacement_at_same_row(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    first, second, third = [str(make_pdf(tmp_path / name)) for name in ("first.pdf", "second.pdf", "third.pdf")]
    window.file_panel.pathsAdded.emit([first, second, third, second])
    assert window.file_panel.file_paths() == [first, second, third]
    window.file_panel.file_list.setCurrentRow(1)
    window.actions_panel.manual_btn.click()
    window.pdf_viewer.cropSelected.emit((0, 0, 100, 100))
    assert window.actions_panel.save_btn.isEnabled()

    window.file_panel.remove_btn.click()

    assert window.file_panel.file_paths() == [first, third]
    assert controller.rendered_page is not None
    assert controller.rendered_page.source == third
    assert controller.current_crop is None
    assert not window.actions_panel.save_btn.isEnabled()


def test_switch_page_then_file_resets_crop_and_updates_render(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    first = make_pdf(tmp_path / "first.pdf", pages=2)
    second = make_pdf(tmp_path / "second.pdf")
    controller.add_pdf_paths([str(first), str(second)])
    preview = window.pdf_viewer.preview
    first_page = preview.pixmap().toImage()

    window.actions_panel.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 100))
    assert preview.pixmap().toImage() != first_page
    controller.rotate_preview(90)
    window.pdf_viewer.next_btn.click()

    rendered = controller.rendered_page
    assert rendered is not None
    assert (rendered.source, rendered.index, rendered.rgb.shape[1]) == (str(first), 1, 242)
    assert controller.current_crop is None
    assert not window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert window.label_preview.original_pixmap is None
    assert controller.rotation == 0
    assert not window.pdf_viewer.preview.manual_armed
    assert not window.actions_panel.clear_btn.isEnabled()

    window.actions_panel.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 100))
    window.file_panel.file_list.setCurrentRow(1)

    rendered = controller.rendered_page
    assert rendered is not None
    assert (rendered.source, rendered.index, rendered.rgb.shape[1]) == (str(second), 0, 220)
    assert controller.current_crop is None
    assert not window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert not window.actions_panel.save_btn.isEnabled()
    assert not window.pdf_viewer.preview.manual_armed
    assert preview.pixmap().toImage() == first_page


@pytest.mark.parametrize("failure", ["open", "render"])
def test_failed_selection_blocks_stale_output(
    window: MainWindow,
    controller: orchestrator.Orchestrator,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    first = make_pdf(tmp_path / "first.pdf", pages=2)
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"Invalid PDF")
    window.pdf_viewer.clear_image()
    background = window.pdf_viewer.preview.pixmap().toImage()
    controller.add_pdf_paths([str(first), str(broken)])
    window.actions_panel.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 100))
    assert window.actions_panel.save_btn.isEnabled()
    original_render = pdf.render_page

    if failure == "open":
        window.file_panel.file_list.setCurrentRow(1)
        expected = "Could not open PDF"
    else:

        def fail_render(_page: fitz.Page, _scale: float) -> RGBImage:
            raise RuntimeError("Render failed")

        monkeypatch.setattr(pdf, "render_page", fail_render)
        window.pdf_viewer.next_btn.click()
        expected = "Could not render PDF page"

    assert not window.notification.isHidden()
    assert expected in window.notification.message.text()
    assert controller.rendered_page is None
    assert controller.current_crop is None
    assert not window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert window.pdf_viewer.preview.original_pixmap is None
    assert not background.isNull() and window.pdf_viewer.preview.pixmap().toImage() == background
    assert window.label_preview.original_pixmap is None
    assert not window.actions_panel.save_btn.isEnabled()
    assert not window.actions_panel.clear_btn.isEnabled()
    with pytest.raises(ValueError, match="Select a label"):
        controller.current_label()
    controller.save_current()
    assert not window.notification.isHidden()
    assert expected in window.notification.message.text()

    if failure == "render":
        assert window.pdf_viewer.page_number.value() == 2
        assert window.pdf_viewer.previous_btn.isEnabled()
        monkeypatch.setattr(pdf, "render_page", original_render)
        window.pdf_viewer.previous_btn.click()
        assert controller.rendered_page is not None
        assert controller.rendered_page.index == 0
        assert not window.actions_panel.save_btn.isEnabled()


def test_failed_preview_clears_previous_label(
    window: MainWindow,
    controller: orchestrator.Orchestrator,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window.file_panel.pathsAdded.emit([str(make_pdf(tmp_path / "source.pdf"))])
    preview = window.pdf_viewer.preview
    unmasked = preview.pixmap().toImage()
    window.actions_panel.manual_btn.click()
    window.pdf_viewer.cropSelected.emit((0, 0, 100, 100))
    assert window.actions_panel.save_btn.isEnabled()

    def fail_preview(_rgb: RGBImage, *, preserve_view: bool) -> None:
        raise RuntimeError("Preview failed")

    monkeypatch.setattr(window.label_preview, "set_image", fail_preview)
    window.actions_panel.rotate_right.click()

    assert controller.rendered_page is not None
    assert controller.current_crop is None
    assert not window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert controller.rotation == 0
    assert window.pdf_viewer.preview.crop is None
    assert preview.pixmap().toImage() == unmasked
    assert window.label_preview.original_pixmap is None
    assert not window.actions_panel.save_btn.isEnabled()
    assert "Could not preview label" in window.notification.message.text()


def assert_export_matches_preview(output: Path, preview: QPixmap | None) -> None:
    with fitz.open(output) as document:
        assert len(document) == 1
        assert document[0].rect == fitz.Rect(0, 0, 288, 432)
        exported = pdf.render_page(document[0], DPI / 72)
        assert exported.shape == (1800, 1200, 3)
        assert preview is not None
        assert pixmap_from_rgb(exported).toImage() == preview.toImage()


@pytest.mark.parametrize("destination", ["downloads", "collision", "missing", "file"])
def test_export_destination(
    window: MainWindow,
    controller: orchestrator.Orchestrator,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    destination: str,
) -> None:
    source = make_pdf(tmp_path / "shipping.label.PDF", marked=True)
    original = source.read_bytes()
    downloads = tmp_path / "Downloads"
    output = downloads / "20261213140506007_shipping.label.pdf"
    existing = b"Existing destination"
    if destination == "collision":
        downloads.mkdir()
        output.write_bytes(existing)
    elif destination == "file":
        downloads.write_bytes(existing)

    def download_location(location: QStandardPaths.StandardLocation) -> str:
        assert location == QStandardPaths.StandardLocation.DownloadLocation
        return "" if destination == "missing" else str(downloads)

    def fixed_now() -> datetime:
        return datetime(2026, 12, 13, 14, 5, 6, 7899)

    monkeypatch.setattr(orchestrator, "datetime", SimpleNamespace(now=fixed_now))
    monkeypatch.setattr(QStandardPaths, "writableLocation", download_location)
    controller.add_pdf_paths([str(source)])
    window.actions_panel.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 150))
    window.actions_panel.rotate_right.click()
    window.label_preview.resize(180, 160)
    window.label_preview.set_safety_margins(SafetyMargins(top=10, bottom=15, left=5, right=20))
    window.actions_panel.preview_actual_btn.click()
    window.actions_panel.preview_zoom_in_btn.click()
    drag_preview(window.label_preview, QPoint(80, 80), QPoint(120, 110))
    assert window.actions_panel.save_btn.text() == "Export PDF"
    window.actions_panel.save_btn.click()

    assert source.read_bytes() == original
    assert not (source.parent / output.name).exists()
    if destination == "downloads":
        assert not window.notification.isHidden()
        message = window.notification.message
        assert message.text().startswith("Exported: ")
        assert f'href="reveal">{escape(output.name)}</a>' in message.text()
        assert message.toolTip() == f"<qt>{escape(str(output))}</qt>"
        assert list(downloads.iterdir()) == [output]
        assert_export_matches_preview(output, window.label_preview.original_pixmap)
    else:
        assert not window.notification.isHidden()
        message = window.notification.message.text()
        assert "Could not save label" in message
        assert 'href="reveal"' not in message
        if destination == "collision":
            assert "already exists" in message and str(output) in message
            assert list(downloads.iterdir()) == [output]
            assert output.read_bytes() == existing
        elif destination == "missing":
            assert "Downloads" in message
            assert not downloads.exists()
        else:
            assert str(downloads) in message
            assert downloads.read_bytes() == existing


@pytest.mark.parametrize(
    "failure_case",
    [
        ("no match", "No label detected"),
        ("detection", "Could not detect a label"),
        ("preview", "Could not preview label"),
    ],
)
def test_auto_runs_only_on_click_and_resets_after_failure(
    window: MainWindow,
    controller: orchestrator.Orchestrator,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure_case: tuple[str, str],
) -> None:
    failure, message = failure_case
    calls: list[RGBImage] = []
    crop = (10, 20, 90, 120)

    def detect(rgb: RGBImage) -> Crop | None:
        calls.append(rgb)
        if len(calls) == 1:
            return crop
        if failure == "detection":
            raise RuntimeError("Detection failed")
        if failure == "preview":
            return (0, 0, 0, 0)
        return None

    monkeypatch.setattr(label, "detect_label_crop", detect)
    controller.add_pdf_paths([str(make_pdf(tmp_path / "source.pdf", pages=2))])
    window.pdf_viewer.next_btn.click()
    page = controller.rendered_page
    assert page is not None
    assert not calls
    assert window.actions_panel.auto_btn.isCheckable()
    assert window.actions_panel.manual_btn.isCheckable()
    assert not window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert not window.pdf_viewer.preview.manual_armed
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    window.pdf_viewer.zoom_percent_btn.click()
    unmasked = preview.pixmap().toImage()

    window.actions_panel.manual_btn.click()
    window.actions_panel.auto_btn.click()
    assert len(calls) == 1 and calls[0] is page.rgb
    assert controller.current_crop == crop
    assert window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert preview.pixmap().toImage() != unmasked
    assert not window.pdf_viewer.preview.manual_armed
    assert window.label_preview.image_size == controller.current_label().size
    assert window.actions_panel.save_btn.isEnabled()

    start = preview.map_to_view(QPointF(55, 80)).toPoint()
    drag_preview(preview, start, start + QPoint(5, 5))
    assert controller.current_crop == (15, 25, 90, 120)
    assert window.actions_panel.manual_btn.isChecked()
    assert not window.actions_panel.auto_btn.isChecked()
    assert not preview.manual_armed

    window.actions_panel.auto_btn.click()
    assert len(calls) == 2 and calls[1] is page.rgb
    assert controller.current_crop is None
    assert preview.pixmap().toImage() == unmasked
    assert window.pdf_viewer.preview.image_size == (242, 330)
    assert message in window.notification.message.text()
    assert not window.actions_panel.auto_btn.isChecked()
    assert not window.actions_panel.manual_btn.isChecked()
    assert not window.actions_panel.clear_btn.isEnabled()
    assert not window.actions_panel.save_btn.isEnabled()


def test_clear_selection_button_has_text(window: MainWindow) -> None:
    assert window.actions_panel.clear_btn.text() == "Clear"
    assert window.actions_panel.clear_btn.icon().isNull()


def test_manual_drag_is_one_shot_and_clear_disarms(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    controller.add_pdf_paths([str(make_pdf(tmp_path / "source.pdf"))])
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    button = Qt.MouseButton.LeftButton

    def drag(start: QPoint, end: QPoint) -> None:
        QTest.mousePress(preview, button, pos=start)
        QTest.mouseMove(preview, end)
        QTest.mouseRelease(preview, button, pos=end)

    first = QPoint(110, 110)
    second = QPoint(230, 270)
    third = QPoint(290, 330)
    drag(first, second)
    assert controller.current_crop is None

    window.actions_panel.manual_btn.click()
    assert window.actions_panel.manual_btn.isChecked()
    drag(first, first)
    assert preview.manual_armed
    drag(first, second)
    crop = controller.current_crop
    assert crop is not None
    assert not preview.manual_armed
    assert window.actions_panel.manual_btn.isChecked()
    assert preview.image_size == (220, 330)
    assert window.actions_panel.save_btn.isEnabled()

    window.actions_panel.rotate_right.click()
    assert controller.rotation == 90
    assert window.label_preview.image_size == controller.current_label().size
    drag(third, second)
    assert controller.current_crop == crop

    window.actions_panel.manual_btn.click()
    assert window.actions_panel.manual_btn.isChecked()
    assert preview.manual_armed
    assert preview.image_size == (220, 330)
    drag(second, third)
    assert controller.current_crop is not None and controller.current_crop != crop
    assert controller.rotation == 0

    window.actions_panel.clear_btn.click()
    assert controller.current_crop is None
    assert preview.image_size == (220, 330)
    assert window.label_preview.original_pixmap is None
    assert not window.actions_panel.save_btn.isEnabled()
    assert not window.actions_panel.clear_btn.isEnabled()
    assert not window.actions_panel.manual_btn.isChecked()

    window.actions_panel.manual_btn.click()
    QTest.mousePress(preview, button, pos=first)
    window.actions_panel.clear_btn.click()
    QTest.mouseRelease(preview, button, pos=second)
    assert controller.current_crop is None
    assert not preview.manual_armed
    assert not window.actions_panel.manual_btn.isChecked()


def drag_preview(preview: QWidget, start: QPoint, end: QPoint) -> None:
    button = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, button, pos=start)
    QTest.mouseMove(preview, end)
    QTest.mouseRelease(preview, button, pos=end)


def test_crop_mask_tracks_draft_and_view(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    window.pdf_viewer.clear_image()
    background = preview.pixmap().toImage()
    controller.add_pdf_paths([str(make_pdf(tmp_path / "source.pdf"))])
    preview.actual_size()
    unmasked = preview.pixmap().toImage()
    rendered = controller.rendered_page
    assert rendered is not None
    source_pixels = rendered.rgb.tobytes()
    clean_page = pixmap_from_rgb(rendered.rgb).toImage()

    def point(x: int, y: int) -> QPoint:
        return preview.map_to_view(QPointF(x, y)).toPoint()

    def pixel(x: int, y: int) -> QColor:
        return preview.pixmap().toImage().pixelColor(point(x, y) - preview.contentsRect().topLeft())

    window.actions_panel.manual_btn.click()
    assert preview.pixmap().toImage() == unmasked
    button = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, button, pos=point(50, 60))
    QTest.mouseMove(preview, point(53, 63))
    assert preview.pixmap().toImage() == unmasked
    QTest.mouseMove(preview, point(150, 180))
    assert controller.current_crop is None
    assert pixel(100, 120).red() == 255
    assert pixel(25, 120).red() == pytest.approx(115, abs=2)
    assert pixel(-3, 120) == background.pixelColor(point(-3, 120) - preview.contentsRect().topLeft())
    assert pixel(50, 100) == QColor("#bb86fc")
    QTest.mouseMove(preview, point(53, 63))
    assert preview.pixmap().toImage() == unmasked
    QTest.mouseMove(preview, point(150, 180))
    QTest.mouseRelease(preview, button, pos=point(150, 180))
    assert controller.current_crop == (50, 60, 100, 120)
    assert pixel(48, 58) == QColor("#bb86fc")

    QTest.mousePress(preview, button, pos=point(100, 120))
    QTest.mouseMove(preview, point(140, 120))
    assert pixel(65, 120).red() == pytest.approx(115, abs=2)
    assert pixel(170, 120).red() == 255
    QTest.mouseRelease(preview, button, pos=point(140, 120))
    QTest.mousePress(preview, button, pos=point(190, 180))
    QTest.mouseMove(preview, point(160, 150))
    assert pixel(175, 130).red() == pytest.approx(115, abs=2)
    QTest.mouseRelease(preview, button, pos=point(160, 150))

    preview.zoom(1)
    window.pdf_viewer.hand_btn.click()
    drag_preview(preview, point(120, 100), point(155, 125))
    assert pixel(120, 100).red() == 255
    assert pixel(25, 120).red() == pytest.approx(115, abs=2)
    assert pixel(-3, 120) == background.pixelColor(point(-3, 120) - preview.contentsRect().topLeft())
    window.actions_panel.clear_btn.click()
    assert pixel(25, 120).red() == 255
    assert rendered.rgb.tobytes() == source_pixels
    assert preview.original_pixmap is not None
    assert preview.original_pixmap.toImage() == clean_page


def test_lost_mouse_grab_clears_draft_mask(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    controller.add_pdf_paths([str(make_pdf(tmp_path / "source.pdf"))])
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    window.actions_panel.manual_btn.click()
    unmasked = preview.pixmap().toImage()
    button = Qt.MouseButton.LeftButton
    end = QPoint(230, 270)
    QTest.mousePress(preview, button, pos=QPoint(110, 110))
    QTest.mouseMove(preview, end)
    assert preview.pixmap().toImage() != unmasked
    QApplication.sendEvent(preview, QEvent(QEvent.Type.UngrabMouse))
    assert preview.pixmap().toImage() == unmasked
    QTest.mouseRelease(preview, button, pos=end)
    assert controller.current_crop is None
    assert preview.manual_armed


def test_zoom_pan_and_navigation_reset(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    first = make_pdf(tmp_path / "source.pdf", pages=2)
    second = make_pdf(tmp_path / "second.pdf")
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    assert not window.pdf_viewer.zoom_in_btn.isEnabled()
    controller.add_pdf_paths([str(first), str(second)])
    fitted = preview.scale
    assert fitted == pytest.approx(preview.contentsRect().height() / 330)

    window.pdf_viewer.zoom_percent_btn.click()
    assert window.pdf_viewer.zoom_percent_btn.text() == "100%"
    anchor = QRectF(preview.contentsRect()).center() + QPointF(20, 40)
    source_point = preview.map_to_source(anchor)
    wheel = QWheelEvent(
        anchor,
        anchor,
        QPoint(),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(preview, wheel)
    assert wheel.isAccepted()
    assert window.pdf_viewer.zoom_percent_btn.text() == "125%"
    assert preview.map_to_source(anchor) == source_point

    window.actions_panel.manual_btn.click()
    window.pdf_viewer.hand_btn.click()
    assert not preview.manual_armed
    assert not window.actions_panel.clear_btn.isEnabled()
    assert not window.actions_panel.manual_btn.isChecked()
    drag_preview(preview, anchor.toPoint(), anchor.toPoint() + QPoint(40, 20))
    assert preview.map_to_view(source_point) == anchor + QPointF(40, 20)
    assert controller.current_crop is None
    window.actions_panel.manual_btn.click()
    assert not window.pdf_viewer.hand_btn.isChecked()
    assert preview.scale == 1.25

    for _ in range(30):
        window.pdf_viewer.zoom_in_btn.click()
    assert preview.scale == 8
    assert not window.pdf_viewer.zoom_in_btn.isEnabled()
    for _ in range(30):
        window.pdf_viewer.zoom_out_btn.click()
    assert preview.scale == 0.1
    assert not window.pdf_viewer.zoom_out_btn.isEnabled()

    window.pdf_viewer.fit_btn.click()
    assert preview.scale == fitted
    center = QRectF(preview.contentsRect()).center()
    assert preview.map_to_source(center) == QPointF(110, 165)

    for change in (window.pdf_viewer.next_btn.click, lambda: window.file_panel.file_list.setCurrentRow(1)):
        window.pdf_viewer.zoom_percent_btn.click()
        window.actions_panel.manual_btn.click()
        controller.set_manual_crop((20, 30, 60, 90))
        window.pdf_viewer.hand_btn.click()
        drag_preview(preview, center.toPoint(), center.toPoint() + QPoint(40, 20))
        change()
        assert preview.scale == fitted
        assert window.pdf_viewer.hand_btn.isChecked() and not window.pdf_viewer.cursor_btn.isChecked()
        assert not preview.manual_armed
        assert controller.current_crop is None
        assert preview.map_to_source(center) == QPointF(preview.image_size[0] / 2, 165)


def test_source_cursor_exits_hand_mode_without_moving_the_view(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    viewer = window.pdf_viewer
    assert not viewer.cursor_btn.isEnabled()
    assert viewer.cursor_btn.isChecked()
    controller.add_pdf_paths([str(make_pdf(tmp_path / "source.pdf"))])
    assert viewer.cursor_btn.isChecked()

    viewer.zoom_percent_btn.click()
    viewer.hand_btn.click()
    viewer.hand_btn.click()
    assert viewer.hand_btn.isChecked()
    assert not viewer.cursor_btn.isChecked()
    assert viewer.preview.cursor().shape() == Qt.CursorShape.OpenHandCursor
    center = QRectF(viewer.preview.contentsRect()).center()
    drag_preview(viewer.preview, center.toPoint(), center.toPoint() + QPoint(40, 20))
    source_point = viewer.preview.map_to_source(center)
    assert not viewer.cursor_btn.isChecked()

    viewer.cursor_btn.click()
    viewer.cursor_btn.click()
    assert viewer.cursor_btn.isChecked()
    assert not viewer.hand_btn.isChecked()
    assert not viewer.preview.hand_active
    assert viewer.preview.map_to_source(center) == source_point
    QTest.keyPress(viewer.preview, Qt.Key.Key_Space)
    try:
        drag_preview(viewer.preview, center.toPoint(), center.toPoint() + QPoint(40, 20))
        assert viewer.cursor_btn.isChecked()
        assert viewer.preview.map_to_source(center) == source_point
    finally:
        QTest.keyRelease(viewer.preview, Qt.Key.Key_Space)


@pytest.mark.parametrize(("east", "south"), [(False, False), (False, True), (True, False), (True, True)])
def test_manual_crop_resizes_each_dimension_independently(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path, east: bool, south: bool
) -> None:
    controller.add_pdf_paths([str(make_pdf(tmp_path / "source.pdf"))])
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    window.pdf_viewer.zoom_percent_btn.click()

    def point(x: int, y: int) -> QPoint:
        return preview.map_to_view(QPointF(x, y)).toPoint()

    window.actions_panel.manual_btn.click()
    drag_preview(preview, point(60, 80), point(100, 140))
    assert controller.current_crop == (60, 80, 40, 60)
    x, y = (100 if east else 60), (140 if south else 80)
    resized_x = x + (20 if east else -20)
    drag_preview(preview, point(x, y), point(resized_x, y))
    assert controller.current_crop == (60 if east else 40, 80, 60, 60)

    drag_preview(preview, point(resized_x, y), point(resized_x, y + (30 if south else -30)))
    assert controller.current_crop == (60 if east else 40, 80 if south else 50, 60, 90)


def test_adjusted_crop_drives_preview_and_export(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = make_pdf(tmp_path / "source.pdf", marked=True)
    downloads = tmp_path / "downloads"

    def download_location(_location: QStandardPaths.StandardLocation) -> str:
        return str(downloads)

    monkeypatch.setattr(QStandardPaths, "writableLocation", download_location)
    controller.add_pdf_paths([str(source)])
    preview = window.pdf_viewer.preview
    preview.resize(480, 540)
    window.pdf_viewer.zoom_percent_btn.click()
    window.pdf_viewer.zoom_in_btn.click()

    # Locate source pixels in the viewport at the current zoom and pan.
    def point(x: int, y: int) -> QPoint:
        return preview.map_to_view(QPointF(x, y)).toPoint()

    window.pdf_viewer.hand_btn.click()
    drag_preview(preview, QPoint(240, 270), QPoint(275, 300))
    window.actions_panel.manual_btn.click()
    drag_preview(preview, point(60, 60), point(120, 150))
    assert controller.current_crop == (60, 60, 60, 90)
    window.actions_panel.rotate_right.click()
    before = controller.current_label().tobytes()

    window.pdf_viewer.hand_btn.click()
    drag_preview(preview, point(90, 105), point(110, 125))
    assert controller.current_crop == (60, 60, 60, 90)
    window.pdf_viewer.cursor_btn.click()

    drag_preview(preview, point(90, 105), point(-30, -30))
    assert controller.current_crop == (0, 0, 60, 90)
    drag_preview(preview, point(60, 90), point(300, 400))
    assert controller.current_crop == (0, 0, 220, 330)
    drag_preview(preview, point(0, 0), point(20, 40))
    assert controller.current_crop == (20, 40, 200, 290)
    drag_preview(preview, point(20, 40), point(230, 340))
    assert controller.current_crop == (219, 329, 1, 1)
    drag_preview(preview, point(219, 329), point(99, 149))
    assert controller.current_crop == (99, 149, 121, 181)
    drag_preview(preview, point(150, 200), point(50, 50))
    drag_preview(preview, point(121, 90), point(145, 110))
    assert controller.current_crop == (0, 0, 145, 181)
    assert controller.rotation == 90
    assert not preview.manual_armed
    assert window.actions_panel.manual_btn.isChecked()
    assert controller.current_label().tobytes() != before
    rendered = controller.rendered_page
    assert rendered is not None
    expected = LabelService().generate(rendered, (0, 0, 145, 181), 90)
    assert window.actions_panel.save_btn.isEnabled()
    window.actions_panel.save_btn.click()

    (output,) = downloads.glob("*.pdf")
    with fitz.open(output) as document:
        assert document[0].rect == fitz.Rect(0, 0, 288, 432)
        exported = pdf.render_page(document[0], DPI / 72)
    assert exported.shape == (1800, 1200, 3)
    assert exported.tobytes() == expected.tobytes()
    assert window.label_preview.original_pixmap is not None
    assert pixmap_from_rgb(exported).toImage() == window.label_preview.original_pixmap.toImage()


def test_label_preview_modes_follow_selection_lifecycle(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    actions = window.actions_panel
    fit = actions.preview_fit_btn
    actual = actions.preview_actual_btn
    assert not fit.isEnabled()
    assert not actual.isEnabled()

    source = make_pdf(tmp_path / "source.pdf", pages=2, marked=True)
    other = make_pdf(tmp_path / "other.pdf")
    controller.add_pdf_paths([str(source), str(other)])
    assert not actual.isEnabled()
    actions.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 150))
    assert fit.isEnabled() and actual.isEnabled()
    fit_percentage = actual.text()

    label_bytes = controller.current_label().tobytes()
    actual.click()
    assert actual.text() == "100%"
    drag_preview(window.label_preview, QPoint(50, 50), QPoint(80, 90))
    fit.click()
    assert actual.text() == fit_percentage
    assert controller.current_label().tobytes() == label_bytes

    actual.click()
    actions.preview_zoom_in_btn.click()
    controller.adjust_crop((10, 10, 100, 150))
    assert actual.text() == "125%"
    actions.rotate_right.click()
    assert actual.text() == "125%"
    actions.manual_btn.click()
    assert not fit.isEnabled() and not actual.isEnabled()
    controller.set_manual_crop((0, 0, 100, 150))
    assert actual.text() == fit_percentage and actual.isEnabled()

    actual.click()
    controller.change_page(2)
    assert not fit.isEnabled() and not actual.isEnabled()
    actions.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 150))
    actual.click()
    window.file_panel.file_list.setCurrentRow(1)
    assert not fit.isEnabled() and not actual.isEnabled()


def test_source_and_label_preview_navigation_are_independent(
    window: MainWindow, controller: orchestrator.Orchestrator, tmp_path: Path
) -> None:
    window.show()
    QApplication.processEvents()
    source = make_pdf(tmp_path / "source.pdf", marked=True)
    controller.add_pdf_paths([str(source)])
    actions = window.actions_panel
    actions.manual_btn.click()
    controller.set_manual_crop((0, 0, 100, 150))
    fit = actions.preview_fit_btn
    actual = actions.preview_actual_btn
    viewer = window.pdf_viewer
    preview = viewer.preview
    fit_percentage = actual.text()
    actual.click()
    assert actual.text() == "100%"
    drag_preview(window.label_preview, QPoint(50, 50), QPoint(80, 90))
    label_view = window.label_preview.grab().toImage()
    viewer.zoom_percent_btn.click()
    viewer.zoom_in_btn.click()
    viewer.hand_btn.click()
    center = preview.contentsRect().center()
    source_origin = preview.map_to_view(QPointF())
    drag_preview(preview, center, center + QPoint(40, 20))
    assert preview.map_to_view(QPointF()) == source_origin + QPointF(40, 20)
    assert window.label_preview.grab().toImage() == label_view
    viewer.fit_btn.click()
    assert window.label_preview.grab().toImage() == label_view

    source_scale = preview.scale
    source_origin = preview.map_to_view(QPointF())
    drag_preview(window.label_preview, QPoint(50, 50), QPoint(80, 90))
    fit.click()
    assert actual.text() == fit_percentage
    assert viewer.hand_btn.isChecked()
    assert preview.scale == source_scale
    assert preview.map_to_view(QPointF()) == source_origin
    assert controller.current_crop == (0, 0, 100, 150)
