from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.widgets.pdf_viewer import PDFViewer


def test_zoom_percentage_click_resets_zoom_and_pan(qt_app: QApplication) -> None:
    viewer = PDFViewer()
    viewer.resize(640, 480)
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    viewer.set_image(np.full((300, 240, 3), 255, dtype=np.uint8))
    reset = viewer.zoom_percent_btn
    reset.click()
    viewer.zoom_in_btn.click()
    assert reset.text() == "125%"

    viewer.hand_btn.click()
    center = QRectF(preview.contentsRect()).center()
    end = center.toPoint() + QPoint(40, 20)
    left = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, left, pos=center.toPoint())
    QTest.mouseMove(preview, end)
    QTest.mouseRelease(preview, left, pos=end)
    assert preview.map_to_source(center) != QPointF(120, 150)

    QTest.mouseClick(reset, left)
    assert reset.text() == "100%"
    assert preview.scale == 1
    assert preview.map_to_source(center) == QPointF(120, 150)
    assert viewer.hand_btn.isChecked()


@pytest.mark.parametrize(("width", "height"), [(380, 720), (720, 380)])
def test_source_artwork_fits_viewport(qt_app: QApplication, width: int, height: int) -> None:
    viewer = PDFViewer()
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    preview.resize(height, width)
    preview.resize(width, height)
    background = preview.pixmap().toImage()

    original = QPixmap(str(Path(__file__).resolve().parents[1] / "app" / "artwork" / "elfew-pointing.png"))
    assert not original.isNull()
    scale = min(background.width() / original.width(), background.height() / original.height())
    fitted_width = original.width() * scale
    fitted_height = original.height() * scale
    target = QRectF(
        (background.width() - fitted_width) / 2,
        (background.height() - fitted_height) / 2,
        fitted_width,
        fitted_height,
    )
    expected = QPixmap(background.size())
    expected.fill(QColor("#201B2B"))
    with QPainter(expected) as painter:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, original, QRectF(original.rect()))
    assert background == expected.toImage()


def test_source_artwork_stays_centered_through_navigation_and_clear(
    qt_app: QApplication,
) -> None:
    viewer = PDFViewer()
    preview = viewer.preview
    assert not preview.pixmap().isNull()
    viewer.show()
    qt_app.processEvents()
    preview.resize(720, 540)
    background = preview.pixmap().toImage()

    def assert_composite(opacity: float = 1.0) -> None:
        image = preview.pixmap().toImage()
        assert image.copy(0, 0, 180, image.height()) == background.copy(0, 0, 180, image.height())
        point = preview.map_to_view(QPointF(100, 100)).toPoint() - preview.contentsRect().topLeft()
        actual = image.pixelColor(point)
        backdrop = background.pixelColor(point)
        for channel in (QColor.red, QColor.green, QColor.blue):
            assert channel(actual) == pytest.approx(255 * opacity + channel(backdrop) * (1 - opacity), abs=2)

    page = np.full((330, 220, 3), 255, dtype=np.uint8)
    viewer.set_image(page)
    preview.actual_size()
    assert_composite()
    preview.zoom(1)
    viewer.hand_btn.click()
    button = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, button, pos=QPoint(360, 270))
    assert_composite(0.9)
    QTest.mouseMove(preview, QPoint(390, 285))
    assert_composite(0.9)
    QTest.mouseRelease(preview, button, pos=QPoint(390, 285))
    assert_composite()
    viewer.set_image(np.rot90(page, -1).copy())
    preview.actual_size()
    assert_composite()
    viewer.clear_image()
    assert preview.pixmap().toImage() == background


def test_source_composite_uses_device_pixels(qt_app: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    viewer = PDFViewer()
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    monkeypatch.setattr(preview, "devicePixelRatioF", lambda: 2.0)
    composites: list[QPixmap] = []
    set_pixmap = preview.setPixmap

    def capture_pixmap(pixmap: QPixmap) -> None:
        composites.append(pixmap)
        set_pixmap(pixmap)

    # QLabel.pixmap() returns a 1x representation of the supplied pixmap.
    monkeypatch.setattr(preview, "setPixmap", capture_pixmap)
    preview.resize(721, 541)
    area = preview.contentsRect()
    background = composites[-1]
    assert background.devicePixelRatio() == 2.0
    assert background.size() == area.size() * 2

    viewer.set_image(np.full((330, 220, 3), 255, dtype=np.uint8))
    preview.actual_size()
    preview.set_selection((40, 40, 100, 100))
    image = composites[-1].toImage()

    def pixel(x: int, y: int) -> QColor:
        point = preview.map_to_view(QPointF(x, y)) - QPointF(area.topLeft())
        return image.pixelColor((point * image.devicePixelRatio()).toPoint())

    assert pixel(40, 40) == QColor("#bb86fc")
    assert pixel(80, 80) == QColor("white")
    assert pixel(20, 20).red() < 120
    outside = preview.map_to_view(QPointF(-3, 80)) - QPointF(area.topLeft())
    assert pixel(-3, 80) == background.toImage().pixelColor((outside * 2).toPoint())

    viewer.clear_image()
    assert composites[-1].toImage() == background.toImage()


def test_middle_pan_preserves_manual_arming_and_crop_coordinates(qt_app: QApplication) -> None:
    viewer = PDFViewer()
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    preview.resize(500, 400)
    viewer.set_image(np.full((300, 240, 3), 255, dtype=np.uint8))
    preview.actual_size()
    viewer.set_selection(None, armed=True)
    selections: list[tuple[int, ...]] = []
    viewer.cropSelected.connect(selections.append)
    start = preview.map_to_view(QPointF(40, 50))
    delta = QPoint(30, 20)
    middle = Qt.MouseButton.MiddleButton
    left = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, middle, pos=start.toPoint())
    assert preview.cursor().shape() == Qt.CursorShape.ClosedHandCursor
    assert viewer.cursor_btn.isChecked()
    assert viewer.manual_armed
    QTest.mousePress(preview, left, pos=start.toPoint())
    QTest.mouseMove(preview, start.toPoint() + delta)
    QTest.mouseRelease(preview, left, pos=start.toPoint() + delta)
    assert preview.cursor().shape() == Qt.CursorShape.ClosedHandCursor
    QTest.mouseRelease(preview, middle, pos=start.toPoint() + delta)
    assert preview.map_to_view(QPointF(40, 50)) == start + QPointF(delta)
    assert preview.cursor().shape() == Qt.CursorShape.ArrowCursor
    assert viewer.cursor_btn.isChecked()
    assert viewer.manual_armed
    assert not selections

    QTest.mousePress(preview, left, pos=preview.map_to_view(QPointF(40, 50)).toPoint())
    QTest.mouseRelease(preview, left, pos=preview.map_to_view(QPointF(90, 110)).toPoint())
    assert selections == [(40, 50, 50, 60)]


def assert_pan_composite(viewer: PDFViewer, background: QImage, pos: QPoint) -> None:
    preview = viewer.preview
    active = preview.pixmap().toImage()
    center = pos - preview.contentsRect().topLeft()
    backdrop = background.pixelColor(center)
    assert active.pixelColor(center).red() == pytest.approx(255 * 0.9 + backdrop.red() * 0.1, abs=2)
    assert active.pixelColor(center).green() == pytest.approx(backdrop.green() * 0.1, abs=2)
    outside = preview.map_to_view(QPointF(20, 100)).toPoint() - preview.contentsRect().topLeft()
    expected_red = (255 * 0.9 + background.pixelColor(outside).red() * 0.1) * 115 / 255
    assert active.pixelColor(outside).red() == pytest.approx(expected_red, abs=2)
    handle = preview.map_to_view(QPointF(40, 40)).toPoint() - preview.contentsRect().topLeft()
    assert active.pixelColor(handle) == QColor("#bb86fc")


@pytest.mark.parametrize("end", ["release", "escape", "ungrab", "focus", "deactivate", "replace", "clear"])
def test_middle_pan_restores_pdf_opacity(qt_app: QApplication, end: str) -> None:
    viewer = PDFViewer()
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    preview.resize(500, 400)
    background = preview.pixmap().toImage()
    page = np.zeros((300, 240, 3), dtype=np.uint8)
    page[:, :, 0] = 255
    viewer.set_image(page)
    preview.actual_size()
    crop = (40, 40, 160, 200)
    viewer.set_selection(crop)
    viewer.hand_btn.click()
    pos = preview.map_to_view(QPointF(100, 100)).toPoint()
    middle = Qt.MouseButton.MiddleButton
    idle = preview.pixmap().toImage()
    QTest.mousePress(preview, middle, pos=pos)
    assert_pan_composite(viewer, background, pos)
    if end == "release":
        QTest.mouseRelease(preview, middle, pos=pos)
    elif end == "escape":
        QTest.keyClick(preview, Qt.Key.Key_Escape)
    elif end == "ungrab":
        QApplication.sendEvent(preview, QEvent(QEvent.Type.UngrabMouse))
    elif end == "focus":
        assert preview.hasFocus()
        viewer.fit_btn.setFocus()
    elif end == "deactivate":
        QApplication.sendEvent(preview, QEvent(QEvent.Type.WindowDeactivate))
    elif end == "replace":
        viewer.set_image(page.copy())
        preview.actual_size()
    else:
        viewer.clear_image()

    assert viewer.hand_btn.isChecked()
    if end == "clear":
        assert preview.pixmap().toImage() == background
    else:
        assert preview.cursor().shape() == Qt.CursorShape.OpenHandCursor
        assert preview.crop == crop
        assert preview.pixmap().toImage() == idle
    restored = preview.pixmap().toImage()
    if end != "release":
        QTest.mouseMove(preview, pos + QPoint(20, 20))
        QTest.mouseRelease(preview, middle, pos=pos + QPoint(20, 20))
        assert preview.pixmap().toImage() == restored


@pytest.mark.parametrize(
    ("center", "outward", "bounds"),
    [
        ((100, 60), (0, -1), ((60, 0, 80, 160), (60, 159, 80, 1))),
        ((100, 160), (0, 1), ((60, 60, 80, 240), (60, 60, 80, 1))),
        ((60, 110), (-1, 0), ((0, 60, 140, 100), (139, 60, 1, 100))),
        ((140, 110), (1, 0), ((60, 60, 180, 100), (60, 60, 1, 100))),
    ],
)
@pytest.mark.parametrize("zoomed", [False, True])
def test_edge_handle_hit_area_cursor_and_bounds(
    qt_app: QApplication,
    center: tuple[int, int],
    outward: tuple[int, int],
    bounds: tuple[tuple[int, int, int, int], tuple[int, int, int, int]],
    zoomed: bool,
) -> None:
    viewer = PDFViewer()
    viewer.resize(640, 540)
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    viewer.set_image(np.full((300, 240, 3), 255, dtype=np.uint8))
    preview.actual_size()
    crop = (60, 60, 80, 100)
    viewer.set_selection(crop)
    if zoomed:
        preview.zoom(2)
        pan_start = QRectF(preview.contentsRect()).center().toPoint()
        middle = Qt.MouseButton.MiddleButton
        QTest.mousePress(preview, middle, pos=pan_start)
        QTest.mouseRelease(preview, middle, pos=pan_start + QPoint(33, 17))
    handle = preview.map_to_view(QPointF(*center)).toPoint()
    step = QPoint(*outward)
    cursor = Qt.CursorShape.SizeVerCursor if step.y() else Qt.CursorShape.SizeHorCursor
    orthogonal = QPoint(outward[1], outward[0])
    inside = handle + step * 3 + orthogonal * 3
    outside = handle + step * 7
    image = preview.pixmap().toImage()
    assert image.pixelColor(inside - preview.contentsRect().topLeft()) == QColor("#bb86fc")
    QTest.mouseMove(preview, outside)
    assert preview.cursor().shape() == Qt.CursorShape.ArrowCursor

    adjusted: list[tuple[int, ...]] = []
    viewer.cropAdjusted.connect(adjusted.append)
    left = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, left, pos=outside)
    QTest.mouseRelease(preview, left, pos=outside + step * 20)
    assert not adjusted

    QTest.mouseMove(preview, inside)
    assert preview.cursor().shape() == cursor
    for direction, expected in zip((1, -1), bounds, strict=True):
        end = inside + step * (direction * 500) + orthogonal * 20
        QTest.mousePress(preview, left, pos=inside)
        QTest.mouseMove(preview, end)
        assert preview.cursor().shape() == cursor
        sample = preview.map_to_view(QPointF(100, 110)).toPoint() - preview.contentsRect().topLeft()
        assert preview.pixmap().toImage().pixelColor(sample).red() == (255 if direction > 0 else 115)
        QTest.mouseRelease(preview, left, pos=end)
        assert adjusted[-1] == expected
        assert preview.crop == crop


def test_overlapping_handles_choose_nearest_center(qt_app: QApplication) -> None:
    viewer = PDFViewer()
    viewer.resize(640, 540)
    viewer.show()
    qt_app.processEvents()
    preview = viewer.preview
    viewer.set_image(np.full((300, 240, 3), 255, dtype=np.uint8))
    preview.actual_size()
    viewer.set_selection((60, 60, 4, 4))
    adjusted: list[tuple[int, ...]] = []
    viewer.cropAdjusted.connect(adjusted.append)
    left = Qt.MouseButton.LeftButton
    for center, cursor in (
        ((60, 60), Qt.CursorShape.SizeFDiagCursor),
        ((64, 60), Qt.CursorShape.SizeBDiagCursor),
        ((62, 60), Qt.CursorShape.SizeVerCursor),
        ((64, 62), Qt.CursorShape.SizeHorCursor),
    ):
        point = preview.map_to_view(QPointF(*center)).toPoint()
        QTest.mouseMove(preview, point)
        assert preview.cursor().shape() == cursor

    QTest.mousePress(preview, left, pos=point)
    QTest.mouseRelease(preview, left, pos=point + QPoint(10, 10))
    assert adjusted == [(60, 60, 14, 4)]
