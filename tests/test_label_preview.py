from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFocusEvent, QPainter, QPixmap, QScreen, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QSplitter, QVBoxLayout

from app.main_window import MainWindow
from app.settings import SafetyMargins
from app.widgets.label_preview import LabelPreview


class InspectableLabelPreview(LabelPreview):
    @property
    def centered_label_rect(self) -> QRectF:
        return self._label_rect()

    @property
    def pan_offset(self) -> QPointF:
        return self._offset


@pytest.mark.parametrize("width,height", [(205, 379), (504, 151)])
def test_empty_preview_contains_original_artwork_and_restores_it_on_clear(
    qt_app: QApplication, width: int, height: int
) -> None:
    preview = LabelPreview()
    try:
        preview.resize(width, height)
        preview.show()
        qt_app.processEvents()
        area = preview.contentsRect()
        empty = preview.grab(area)
        original = QPixmap(str(Path(__file__).resolve().parents[1] / "assets/references/assets/elfew-sleeping.png"))
        assert not original.isNull()
        scale = min(area.width() / original.width(), area.height() / original.height())
        fitted_width = original.width() * scale
        fitted_height = original.height() * scale
        target = QRectF(
            (area.width() - fitted_width) / 2,
            (area.height() - fitted_height) / 2,
            fitted_width,
            fitted_height,
        )
        background = QColor("#201b2b")
        expected = QPixmap(empty.size())
        expected.setDevicePixelRatio(empty.devicePixelRatio())
        expected.fill(background)
        painter = QPainter(expected)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, original, QRectF(original.rect()))
        painter.end()
        assert empty.toImage() == expected.toImage()

        preview.set_image(np.full((180, 120, 3), 255, dtype=np.uint8))
        fit_image = preview.grab(area).toImage()
        assert fit_image != empty.toImage()
        assert fit_image.pixelColor(0, 0) == background
        assert fit_image.pixelColor(fit_image.width() // 2, fit_image.height() // 2) == QColor("white")

        preview.set_safety_margins(SafetyMargins(top=10))
        preview.clear_image()
        assert preview.grab(area).toImage() == empty.toImage()
    finally:
        preview.close()


@pytest.mark.parametrize("button", [Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton])
@pytest.mark.parametrize(
    "end", ["release", QEvent.Type.UngrabMouse, QEvent.Type.WindowDeactivate, QEvent.Type.FocusOut, "replace", "clear"]
)
def test_preview_composites_only_label_during_pan(
    qt_app: QApplication, button: Qt.MouseButton, end: str | QEvent.Type
) -> None:
    preview = InspectableLabelPreview()
    try:
        preview.resize(400, 300)
        preview.show()
        qt_app.processEvents()
        area = preview.contentsRect()
        background = preview.grab(area)
        rgb = np.full((180, 120, 3), 255, dtype=np.uint8)
        preview.set_image(rgb)
        preview.set_safety_margins(SafetyMargins(left=10))

        def assert_composite(opacity: float) -> None:
            label = preview.original_pixmap
            assert label is not None
            target = preview.centered_label_rect.translated(preview.pan_offset - QPointF(area.topLeft()))
            expected = background.copy()
            painter = QPainter(expected)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setOpacity(opacity)
            painter.drawPixmap(target, label, QRectF(label.rect()))
            painter.setOpacity(1)
            guide_width = target.width() * 10 / 101.6
            painter.fillRect(QRectF(target.x(), target.y(), guide_width, target.height()), QColor(255, 0, 0, 96))
            painter.end()
            assert preview.grab(area).toImage() == expected.toImage()

        assert_composite(1)
        preview.zoom(1)
        assert_composite(1)
        center = area.center()
        QTest.mousePress(preview, button, pos=center)
        assert_composite(0.9)
        moved = center + QPoint(0, 20)
        QTest.mouseMove(preview, moved)
        assert preview.pan_offset.y() == 20
        assert_composite(0.9)

        if isinstance(end, QEvent.Type):
            event = QFocusEvent(end) if end == QEvent.Type.FocusOut else QEvent(end)
            QApplication.sendEvent(preview, event)
        elif end == "replace":
            preview.set_image(rgb, preserve_view=True)
        elif end == "clear":
            preview.clear_image()
        else:
            QTest.mouseRelease(preview, button, pos=moved)

        if end == "clear":
            assert preview.grab(area).toImage() == background.toImage()
            preview.set_image(rgb)
        assert_composite(1)
        if end != "release":
            QTest.mouseRelease(preview, button, pos=moved)
    finally:
        preview.close()


def test_preview_in_constrained_window(qt_app: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    def physical_dpi(_screen: QScreen) -> float:
        return 100.0

    monkeypatch.setattr(QScreen, "physicalDotsPerInch", physical_dpi)
    window = MainWindow()
    window.resize(1150, 650)
    window.show()
    try:
        qt_app.processEvents()
        actions = window.actions_panel
        preview = window.label_preview
        splitter = window.findChild(QSplitter)
        assert isinstance(splitter, QSplitter)
        splitter.setSizes([255, 660, 200])
        qt_app.processEvents()
        assert actions.width() <= 240
        toolbar = (
            actions.preview_zoom_out_btn,
            actions.preview_zoom_in_btn,
            actions.preview_actual_btn,
            actions.preview_fit_btn,
        )
        assert all(not button.isEnabled() for button in toolbar)
        assert all(left.geometry().right() < right.geometry().left() for left, right in zip(toolbar, toolbar[1:]))
        assert all(actions.rect().contains(button.geometry()) for button in toolbar)
        controls_layout = actions.findChild(QVBoxLayout, "controlsLayout")
        assert isinstance(controls_layout, QVBoxLayout)
        assert preview.geometry().bottom() + controls_layout.spacing() + 1 == actions.save_btn.geometry().top()
        initial_height = preview.height()
        assert initial_height > preview.minimumHeight()

        assert not actions.preview_fit_btn.icon().isNull()
        assert actions.preview_fit_btn.icon().pixmap(16, 16).toImage() == (
            window.pdf_viewer.fit_btn.icon().pixmap(16, 16).toImage()
        )
        preview.set_image(np.full((1800, 1200, 3), 255, dtype=np.uint8))
        fit_zoom = preview.zoom_factor
        fit_percentage = f"{fit_zoom:.0%}"
        assert actions.preview_actual_btn.text() == fit_percentage
        actions.preview_zoom_in_btn.click()
        assert actions.preview_actual_btn.text() == f"{preview.zoom_factor:.0%}"
        assert actions.preview_actual_btn.text() != fit_percentage
        actions.preview_zoom_out_btn.click()
        assert preview.zoom_factor == pytest.approx(fit_zoom)
        assert actions.preview_actual_btn.text() == f"{preview.zoom_factor:.0%}"
        actions.preview_actual_btn.click()
        assert actions.preview_actual_btn.text() == "100%"
        center = preview.contentsRect().center()
        button = Qt.MouseButton.LeftButton
        QTest.mousePress(preview, button, pos=center)
        QTest.mouseRelease(preview, button, pos=center + QPoint(400, 400))

        def edge_color(inset: int) -> str:
            image = preview.grab().toImage()
            point = preview.contentsRect().topLeft() + QPoint(inset, inset)
            return image.pixelColor((QPointF(point) * image.devicePixelRatio()).toPoint()).name()

        assert edge_color(8) == "#201b2b"
        assert edge_color(30) == "#ffffff"
        window.resize(window.width(), window.height() + 160)
        qt_app.processEvents()
        assert preview.height() > initial_height
        assert edge_color(8) == "#ffffff"
    finally:
        window.close()


def test_physical_preview_geometry_and_mouse_navigation(qt_app: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    dpi = 100.0

    def physical_dpi(_screen: QScreen) -> float:
        return dpi

    monkeypatch.setattr(QScreen, "physicalDotsPerInch", physical_dpi)
    preview = InspectableLabelPreview()
    preview.resize(500, 300)
    preview.show()
    qt_app.processEvents()
    preview.set_image(np.full((1800, 1200, 3), 255, dtype=np.uint8))

    area = QRectF(preview.contentsRect())
    center = area.center().toPoint()
    button = Qt.MouseButton.LeftButton
    fit = preview.centered_label_rect
    assert fit.center() == area.center()
    assert fit.height() == area.height()
    assert fit.width() == pytest.approx(fit.height() * 2 / 3)
    assert preview.cursor().shape() == Qt.CursorShape.OpenHandCursor
    QTest.mousePress(preview, button, pos=center)
    QTest.mouseRelease(preview, button, pos=center + QPoint(40, 40))
    assert preview.pan_offset == QPointF(0, 24)

    preview.set_fit(False)
    actual = preview.centered_label_rect
    assert (actual.width(), actual.height()) == (400, 600)
    assert preview.cursor().shape() == Qt.CursorShape.OpenHandCursor
    QTest.mousePress(preview, button, pos=center)
    assert preview.cursor().shape() == Qt.CursorShape.ClosedHandCursor
    QTest.mouseMove(preview, center + QPoint(80, int((actual.height() - area.height()) / 2)))
    assert actual.translated(preview.pan_offset).top() == area.top()
    QTest.mouseMove(preview, center + QPoint(80, 400))
    QTest.mouseRelease(preview, button, pos=center + QPoint(80, 400))
    assert preview.cursor().shape() == Qt.CursorShape.OpenHandCursor
    assert preview.pan_offset.x() == 0
    assert actual.translated(preview.pan_offset).top() == area.top() + 24

    dpi = 50
    preview.screen().physicalDotsPerInchChanged.emit(dpi)
    assert preview.centered_label_rect.height() == 300
    assert preview.pan_offset.y() == (300 - area.height()) / 2

    dpi = float("nan")
    handle = preview.windowHandle()
    handle.screenChanged.emit(preview.screen())
    assert preview.centered_label_rect.size().toTuple() == (384, 576)
    assert preview.pan_offset.y() == (300 - area.height()) / 2

    preview.set_fit(True)
    assert preview.centered_label_rect == fit
    assert preview.pan_offset.isNull()
    assert preview.cursor().shape() == Qt.CursorShape.OpenHandCursor
    preview.close()


@pytest.mark.parametrize("direction", [-1, 1])
@pytest.mark.parametrize("button", [Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton])
def test_preview_pan_includes_mouse_release_position(
    qt_app: QApplication, monkeypatch: pytest.MonkeyPatch, direction: int, button: Qt.MouseButton
) -> None:
    def physical_dpi(_screen: QScreen) -> float:
        return 100.0

    monkeypatch.setattr(QScreen, "physicalDotsPerInch", physical_dpi)
    preview = InspectableLabelPreview()
    preview.resize(300, 300)
    preview.show()
    qt_app.processEvents()
    preview.set_image(np.full((1800, 1200, 3), 255, dtype=np.uint8))
    preview.set_fit(False)
    center = preview.contentsRect().center()
    QTest.mousePress(preview, button, pos=center)
    QTest.mouseRelease(preview, button, pos=center + QPoint(direction * 140, -40))
    ordinary_limit = (preview.centered_label_rect.width() - preview.contentsRect().width()) / 2
    assert preview.pan_offset == QPointF(direction * (ordinary_limit + 24), -40)
    area = preview.contentsRect()
    edge = area.left() if direction > 0 else area.right()
    painted = preview.grab().toImage()
    dpr = painted.devicePixelRatio()
    assert painted.pixelColor(int((edge + direction * 8) * dpr), int(center.y() * dpr)).name() == "#201b2b"
    assert painted.pixelColor(int((edge + direction * 30) * dpr), int(center.y() * dpr)).name() == "#ffffff"
    preview.close()


def test_safety_guides_are_independent_painted_bands(qt_app: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    def physical_dpi(_screen: QScreen) -> float:
        return 100.0

    monkeypatch.setattr(QScreen, "physicalDotsPerInch", physical_dpi)
    preview = InspectableLabelPreview()
    preview.resize(300, 310)
    preview.show()
    qt_app.processEvents()
    preview.set_image(np.full((1800, 1200, 3), 255, dtype=np.uint8))
    pixmap = preview.original_pixmap
    assert pixmap is not None
    original = pixmap.toImage()

    preview.set_safety_margins(SafetyMargins(top=10, bottom=20, left=30, right=0))
    rect = preview.centered_label_rect
    painted = preview.grab().toImage()
    dpr = painted.devicePixelRatio()
    center_x, center_y = rect.center().toTuple()

    def color(x: float, y: float) -> tuple[int, int, int, int]:
        pixel = painted.pixelColor(int(x * dpr), int(y * dpr))
        return pixel.red(), pixel.green(), pixel.blue(), pixel.alpha()

    guide = color(center_x, rect.top() + 10)
    assert guide[0] == 255 and 0 < guide[1] == guide[2] < 255
    assert color(center_x, rect.bottom() - 30) == guide
    assert color(rect.left() + 40, center_y) == guide
    assert color(rect.left() + 10, rect.top() + 10) == guide
    for x, y in (
        (center_x, rect.top() + 28),
        (center_x, rect.bottom() - 50),
        (rect.left() + 70, center_y),
        (rect.right() - 3, center_y),
    ):
        assert color(x, y) == (255, 255, 255, 255)

    preview.set_safety_margins(SafetyMargins(top=10, bottom=20, left=30, right=12))
    painted = preview.grab().toImage()
    assert color(rect.right() - 15, center_y) == guide
    assert color(rect.right() - 32, center_y) == (255, 255, 255, 255)

    preview.set_fit(False)
    center = preview.contentsRect().center()
    button = Qt.MouseButton.LeftButton
    QTest.mousePress(preview, button, pos=center)
    QTest.mouseRelease(preview, button, pos=center + QPoint(-140, 148))
    rect = preview.centered_label_rect.translated(preview.pan_offset)
    painted = preview.grab().toImage()
    assert color(rect.right() - 15, rect.top() + 50) == guide
    assert color(rect.right() - 60, rect.top() + 15) == guide
    assert color(rect.right() - 60, rect.top() + 50) == (255, 255, 255, 255)
    assert preview.original_pixmap is pixmap
    assert pixmap.toImage() == original
    preview.close()


def test_preview_wheel_anchor_and_zoom_bounds(qt_app: QApplication) -> None:
    preview = InspectableLabelPreview()
    try:
        preview.resize(280, 300)
        preview.show()
        qt_app.processEvents()
        preview.set_image(np.full((180, 120, 3), 255, dtype=np.uint8))
        preview.zoom(4)
        before = preview.centered_label_rect
        point = preview.contentsRect().center() + QPoint(35, -45)
        anchor = QPointF(point)
        wheel = QWheelEvent(
            anchor,
            QPointF(preview.mapToGlobal(point)),
            QPoint(),
            QPoint(0, 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(preview, wheel)
        assert wheel.isAccepted()
        after = preview.centered_label_rect.translated(preview.pan_offset)
        assert after.width() == pytest.approx(before.width() * 1.25)
        assert (anchor.x() - after.left()) / after.width() == pytest.approx(
            (anchor.x() - before.left()) / before.width()
        )
        assert (anchor.y() - after.top()) / after.height() == pytest.approx(
            (anchor.y() - before.top()) / before.height()
        )
        preview.set_image(np.zeros((180, 120, 3), dtype=np.uint8), preserve_view=True)
        assert preview.centered_label_rect.translated(preview.pan_offset) == after

        preview.zoom(100)
        assert preview.zoom_factor == 8
        assert not preview.can_zoom(1)
        preview.zoom(-100)
        assert preview.zoom_factor == 0.1
        assert not preview.can_zoom(-1)
        assert preview.pan_offset.isNull()
    finally:
        preview.close()
