from math import isclose, isfinite
from pathlib import Path
from typing import cast

from PySide6.QtCore import QEvent, QMetaObject, QObject, QPointF, QRectF, QSizeF, Qt, Signal, Slot
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QHideEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPixmap,
    QResizeEvent,
    QScreen,
    QShowEvent,
    QWheelEvent,
    QWindow,
)
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QWidget
from shiboken6 import Shiboken

from app.label import LABEL_H_IN, LABEL_W_IN
from app.pdf import RGBImage
from app.settings import SafetyMargins
from app.styles import load_stylesheet
from app.widgets._painting import pixmap_from_rgb
from app.widgets._pdf_drop import pdf_paths

OVERSCROLL_PIXELS = 24
MIN_ZOOM = 0.1
MAX_ZOOM = 8.0


# Preview state consists of the image, viewport interaction, and screen subscriptions.
class LabelPreview(QLabel):  # pylint: disable=too-many-instance-attributes
    viewChanged = Signal()
    documentSelectionRequested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(load_stylesheet("label_preview.qss"))
        self.setMinimumHeight(100)
        self._background = QPixmap(str(Path(__file__).resolve().parents[1] / "artwork" / "elfew-sleeping.png"))
        self.original_pixmap: QPixmap | None = None
        self.image_size = (1, 1)
        self._zoom: float | None = None
        self._offset = QPointF()
        self._drag_position: QPointF | None = None
        self._drag_button = Qt.MouseButton.NoButton
        self._screen_connection = QMetaObject.Connection()
        self._dpi_connection = QMetaObject.Connection()
        self._safety_margins = SafetyMargins()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        self.dragMoveEvent(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if len(pdf_paths(event)) == 1:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = pdf_paths(event)
        if len(paths) == 1:
            self.documentSelectionRequested.emit(paths[0])
            event.acceptProposedAction()
        else:
            event.ignore()

    def set_safety_margins(self, margins: SafetyMargins) -> None:
        self._safety_margins = margins
        self.update()

    def set_image(self, rgb: RGBImage, *, preserve_view: bool = False) -> None:
        pixmap = pixmap_from_rgb(rgb)
        if pixmap.isNull():
            raise RuntimeError("Could not create the PDF preview image.")
        self.image_size = (rgb.shape[1], rgb.shape[0])
        self.original_pixmap = pixmap
        if preserve_view:
            self._end_drag()
            self._refresh_view()
        else:
            self.set_fit(True)

    def clear_image(self) -> None:
        self.original_pixmap = None
        self.image_size = (1, 1)
        self.set_fit(True)

    @Slot(bool)
    def set_fit(self, fit: bool) -> None:
        self._zoom = None if fit else 1.0
        self._offset = QPointF()
        self._end_drag()
        self._refresh_view()

    def showEvent(self, event: QShowEvent) -> None:  # pylint: disable=invalid-name
        super().showEvent(event)
        handle = cast(QWindow | None, self.window().windowHandle())
        if handle is not None:
            self._screen_connection = handle.screenChanged.connect(self._screen_changed)  # pylint: disable=no-member
            handle.installEventFilter(self)
        self._screen_changed(self.screen())

    def hideEvent(self, event: QHideEvent) -> None:  # pylint: disable=invalid-name
        super().hideEvent(event)
        handle = cast(QWindow | None, self.window().windowHandle())
        # Qt can destroy the native window before hiding its child widgets.
        if handle is not None and Shiboken.isValid(handle):  # pylint: disable=c-extension-no-member
            handle.removeEventFilter(self)
        QObject.disconnect(self._screen_connection)
        QObject.disconnect(self._dpi_connection)
        self._end_drag()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # pylint: disable=invalid-name
        if event.type() == QEvent.Type.DevicePixelRatioChange:
            self._refresh_view()
        return super().eventFilter(watched, event)

    @Slot(QScreen)
    def _screen_changed(self, screen: QScreen | None) -> None:
        QObject.disconnect(self._dpi_connection)
        if screen is not None:
            self._dpi_connection = screen.physicalDotsPerInchChanged.connect(
                self._refresh_view
            )  # pylint: disable=no-member
        self._refresh_view()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._refresh_view()

    def _physical_size(self) -> QSizeF:
        screen = cast(QScreen | None, self.screen())
        dpi = screen.physicalDotsPerInch() if screen is not None else 0
        # Qt already reports physical DPI in device-independent dots.
        physical_dpi = dpi if isfinite(dpi) and dpi > 0 else 96
        width, height = self.image_size
        scale = min(LABEL_W_IN * physical_dpi / width, LABEL_H_IN * physical_dpi / height)
        return QSizeF(width * scale, height * scale)

    @property
    def zoom_factor(self) -> float:
        if self._zoom is not None:
            return self._zoom
        area = self.contentsRect()
        physical = self._physical_size()
        return min(max(1, area.width()) / physical.width(), max(1, area.height()) / physical.height())

    def can_zoom(self, direction: int) -> bool:
        return self.zoom_factor < MAX_ZOOM if direction > 0 else self.zoom_factor > MIN_ZOOM

    def zoom(self, steps: float, anchor: QPointF | None = None) -> None:
        if (
            self.original_pixmap is None
            or self._drag_position is not None
            or not steps
            or not self.can_zoom(1 if steps > 0 else -1)
        ):
            return
        previous = self.zoom_factor
        factor = previous * 1.25 ** max(-40, min(40, steps))
        self._zoom = max(min(MIN_ZOOM, previous), min(max(MAX_ZOOM, previous), factor))
        center = QRectF(self.contentsRect()).center()
        if anchor is None:
            anchor = center
        self._offset = anchor - center - (anchor - center - self._offset) * (self._zoom / previous)
        self._refresh_view()

    def wheelEvent(self, event: QWheelEvent) -> None:  # pylint: disable=invalid-name
        delta = event.angleDelta().y()
        if self.original_pixmap is not None and delta:
            self.zoom(delta / 120, event.position())
            event.accept()
        else:
            super().wheelEvent(event)

    def _label_rect(self) -> QRectF:
        area = QRectF(self.contentsRect())
        size = self._physical_size()
        if self._zoom is None:
            size.scale(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
        else:
            size *= self._zoom
        target = QRectF(QPointF(), size)
        target.moveCenter(area.center())
        return target

    @Slot()
    def _refresh_view(self) -> None:
        if self.original_pixmap is not None:
            self._clamp_pan()
        self.update()
        self.viewChanged.emit()

    def _clamp_pan(self, overscroll: int = 0) -> None:
        area = self.contentsRect()
        target = self._label_rect()
        limit_x = self._pan_limit(target.width(), area.width(), overscroll)
        limit_y = self._pan_limit(target.height(), area.height(), overscroll)
        self._offset = QPointF(
            max(-limit_x, min(limit_x, self._offset.x())),
            max(-limit_y, min(limit_y, self._offset.y())),
        )

    @staticmethod
    def _pan_limit(label: float, viewport: int, overscroll: int) -> float:
        if label < viewport and not isclose(label, viewport):
            return 0
        return max(0, (label - viewport) / 2) + min(overscroll, viewport / 2)

    def paintEvent(self, event: QPaintEvent) -> None:  # pylint: disable=invalid-name
        super().paintEvent(event)
        area = self.contentsRect()
        if area.isEmpty():
            return
        painter = QPainter(self)
        painter.setClipRect(area)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self._background.isNull():
            size = QSizeF(self._background.size()).scaled(QSizeF(area.size()), Qt.AspectRatioMode.KeepAspectRatio)
            background = QRectF(QPointF(), size)
            background.moveCenter(QRectF(area).center())
            painter.drawPixmap(background, self._background, QRectF(self._background.rect()))
        if self.original_pixmap is not None:
            target = self._label_rect().translated(self._offset)
            painter.save()
            painter.setOpacity(0.9 if self._drag_position is not None else 1.0)
            painter.drawPixmap(target, self.original_pixmap, QRectF(self.original_pixmap.rect()))
            painter.restore()
            self._paint_safety_guides(painter, target)
        painter.end()

    def _paint_safety_guides(self, painter: QPainter, target: QRectF) -> None:
        top, bottom, left, right = self._safety_margins
        if not any(self._safety_margins):
            return
        x_per_mm = target.width() / (LABEL_W_IN * 25.4)
        y_per_mm = target.height() / (LABEL_H_IN * 25.4)
        inside = target.adjusted(left * x_per_mm, top * y_per_mm, -right * x_per_mm, -bottom * y_per_mm)
        bands = QPainterPath()
        bands.addRect(target)
        if not inside.isEmpty():
            # The odd-even fill leaves the interior clear and paints corners once.
            bands.addRect(inside)
        painter.fillPath(bands, QColor(255, 0, 0, 96))

    def _end_drag(self) -> None:
        was_dragging = self._drag_position is not None
        self._drag_position = None
        self._drag_button = Qt.MouseButton.NoButton
        if was_dragging:
            self.update()
        if self.original_pixmap is not None:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.unsetCursor()

    def event(self, event: QEvent) -> bool:
        if event.type() in (QEvent.Type.UngrabMouse, QEvent.Type.FocusOut, QEvent.Type.WindowDeactivate):
            self._end_drag()
        return super().event(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if (
            self.original_pixmap is None
            or self._drag_position is not None
            or event.button() not in (Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton)
        ):
            super().mousePressEvent(event)
            return
        self._drag_position = event.position()
        self._drag_button = event.button()
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self.update()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_position is None:
            super().mouseMoveEvent(event)
            return
        self._offset += event.position() - self._drag_position
        self._drag_position = event.position()
        self._clamp_pan(OVERSCROLL_PIXELS)
        self.update()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag_position is None or event.button() != self._drag_button:
            super().mouseReleaseEvent(event)
            return
        self._offset += event.position() - self._drag_position
        self._clamp_pan(OVERSCROLL_PIXELS)
        self._end_drag()
        event.accept()
