from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSignalBlocker, QSizeF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QCursor,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QWidget

from app.icons import load_icon
from app.label import Crop
from app.pdf import RGBImage
from app.styles import load_stylesheet
from app.ui.generated.ui_pdf_viewer import Ui_PDFViewer
from app.widgets._painting import pixmap_from_rgb
from app.widgets._pdf_drop import pdf_paths


@dataclass(frozen=True)
class PreviewDrag:
    start: QPointF
    offset: QPointF
    crop: Crop | None = None
    handle: tuple[int, int] | None = None
    button: Qt.MouseButton = Qt.MouseButton.LeftButton


# The viewport tracks image geometry and transient mouse interactions.
class _SourcePreview(QLabel):  # pylint: disable=too-many-instance-attributes
    cropSelected = Signal(tuple)
    cropAdjusted = Signal(tuple)
    viewChanged = Signal()
    documentSelectionRequested = Signal(str)
    HANDLE_SIZE = 8

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(load_stylesheet("preview.qss"))
        self._background = QPixmap(str(Path(__file__).resolve().parents[1] / "artwork" / "elfew-pointing.png"))
        self.original_pixmap: QPixmap | None = None
        self.image_size = (1, 1)
        self.manual_armed = False
        self.hand_active = False
        self.crop: Crop | None = None
        self._drag: PreviewDrag | None = None
        self._scale: float | None = None
        self._offset = QPointF()
        self._refresh()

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

    def set_image(self, rgb: RGBImage) -> None:
        pixmap = pixmap_from_rgb(rgb)
        if pixmap.isNull():
            raise RuntimeError("Could not create the PDF preview image.")
        self.image_size = (rgb.shape[1], rgb.shape[0])
        self.original_pixmap = pixmap
        self.fit_view()

    def clear_image(self) -> None:
        self.original_pixmap = None
        self.image_size = (1, 1)
        self.manual_armed = False
        self.unsetCursor()
        self.crop = None
        self._drag = None
        self._scale = None
        self._offset = QPointF()
        self._refresh()
        self.viewChanged.emit()

    def set_selection(self, crop: Crop | None, *, armed: bool = False) -> None:
        self.crop = crop
        self.manual_armed = armed
        self._drag = None
        if armed:
            self.set_hand(False)
        self._restore_cursor()
        self._refresh()

    def set_hand(self, active: bool) -> None:
        self.hand_active = active
        self._drag = None
        if active:
            self.manual_armed = False
        self._restore_cursor()
        self._refresh()
        self.viewChanged.emit()

    @property
    def scale(self) -> float:
        if self._scale is not None:
            return self._scale
        width, height = self.image_size
        area = self.contentsRect()
        return min(max(1, area.width()) / width, max(1, area.height()) / height)

    def can_zoom(self, direction: int) -> bool:
        return self.scale < 8 if direction > 0 else self.scale > 0.1

    def _display_rect(self) -> QRectF:
        width, height = self.image_size
        rect = QRectF(0, 0, width * self.scale, height * self.scale)
        rect.moveCenter(QRectF(self.contentsRect()).center() + self._offset)
        return rect

    def map_to_source(self, point: QPointF) -> QPointF:
        return (point - self._display_rect().topLeft()) / self.scale

    def map_to_view(self, point: QPointF) -> QPointF:
        return self._display_rect().topLeft() + point * self.scale

    def fit_view(self) -> None:
        self._reset_view(None)

    def actual_size(self) -> None:
        self._reset_view(1.0)

    def _reset_view(self, scale: float | None) -> None:
        self._scale = scale
        self._offset = QPointF()
        self._drag = None
        self._restore_cursor()
        self._refresh()
        self.viewChanged.emit()

    def _pan_to(self, offset: QPointF) -> None:
        area = self.contentsRect()
        page = self._display_rect()
        # Keep a strip of the page visible on both axes.
        x_limit = (area.width() + page.width()) / 2 - min(24, area.width(), page.width())
        y_limit = (area.height() + page.height()) / 2 - min(24, area.height(), page.height())
        self._offset = QPointF(min(x_limit, max(-x_limit, offset.x())), min(y_limit, max(-y_limit, offset.y())))

    def _is_panning(self) -> bool:
        return self._drag is not None and (self.hand_active or self._drag.button == Qt.MouseButton.MiddleButton)

    def _restore_cursor(self, point: QPointF | None = None) -> None:
        if self.hand_active and self.original_pixmap is not None:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            return
        if point is None:
            point = QPointF(self.mapFromGlobal(QCursor.pos()))
        handle = self._handle_at(point)
        if handle is None:
            self.unsetCursor()
            return
        horizontal, vertical = handle
        if horizontal == 0:
            shape = Qt.CursorShape.SizeVerCursor
        elif vertical == 0:
            shape = Qt.CursorShape.SizeHorCursor
        elif horizontal == vertical:
            shape = Qt.CursorShape.SizeFDiagCursor
        else:
            shape = Qt.CursorShape.SizeBDiagCursor
        self.setCursor(shape)

    def _cancel_drag(self) -> None:
        self._drag = None
        self._restore_cursor()
        self._refresh()

    def zoom(self, steps: float, anchor: QPointF | None = None) -> None:
        if self.original_pixmap is None or self._drag is not None or not self.can_zoom(1 if steps > 0 else -1):
            return
        scale = max(min(0.1, self.scale), min(max(8.0, self.scale), self.scale * 1.25 ** max(-40, min(40, steps))))
        if anchor is None:
            anchor = QRectF(self.contentsRect()).center()
        source = self.map_to_source(anchor)
        self._scale = scale
        self._pan_to(self._offset + anchor - self.map_to_view(source))
        self._restore_cursor()
        self._refresh()
        self.viewChanged.emit()

    def wheelEvent(self, event: QWheelEvent) -> None:  # pylint: disable=invalid-name
        delta = event.angleDelta().y()
        if self.original_pixmap is not None and delta:
            self.zoom(delta / 120, event.position())
            event.accept()
        else:
            super().wheelEvent(event)

    def _crop_rect(self, crop: Crop) -> QRectF:
        x, y, width, height = crop
        return QRectF(self.map_to_view(QPointF(x, y)), self.map_to_view(QPointF(x + width, y + height)))

    def _handles(self, rect: QRectF) -> tuple[tuple[tuple[int, int], QRectF], ...]:
        left, right, top, bottom = rect.left(), rect.right(), rect.top(), rect.bottom()
        center = rect.center()
        half = self.HANDLE_SIZE / 2
        # The signs identify the moving edges. Zero leaves that axis unchanged.
        return tuple(
            (direction, QRectF(x - half, y - half, self.HANDLE_SIZE, self.HANDLE_SIZE))
            for direction, x, y in (
                ((-1, -1), left, top),
                ((1, -1), right, top),
                ((-1, 1), left, bottom),
                ((1, 1), right, bottom),
                ((0, -1), center.x(), top),
                ((0, 1), center.x(), bottom),
                ((-1, 0), left, center.y()),
                ((1, 0), right, center.y()),
            )
        )

    def _handle_at(self, point: QPointF) -> tuple[int, int] | None:
        if self.original_pixmap is None or self.crop is None or self.manual_armed:
            return None
        if not QRectF(self.contentsRect()).contains(point):
            return None
        # Resolve overlapping handles by distance, keeping corners first on ties.
        hits = (
            ((rect.center().x() - point.x()) ** 2 + (rect.center().y() - point.y()) ** 2, direction)
            for direction, rect in self._handles(self._crop_rect(self.crop))
            if rect.adjusted(-1, -1, 1, 1).contains(point)
        )
        nearest = min(hits, key=lambda hit: hit[0], default=None)
        return nearest[1] if nearest is not None else None

    def _refresh(self, draft: Crop | None = None) -> None:
        area = self.contentsRect()
        if area.isEmpty():
            return
        density = self.devicePixelRatioF()
        canvas = QPixmap(area.size() * density)
        canvas.setDevicePixelRatio(density)
        canvas.fill(QColor("#201B2B"))
        painter = QPainter(canvas)
        painter.translate(-area.x(), -area.y())
        painter.setClipRect(area)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self._background.isNull():
            background_size = QSizeF(self._background.size()).scaled(
                QSizeF(area.size()), Qt.AspectRatioMode.KeepAspectRatio
            )
            background = QRectF(0, 0, background_size.width(), background_size.height())
            background.moveCenter(QRectF(area).center())
            painter.drawPixmap(background, self._background, QRectF(self._background.rect()))
        page = self._display_rect()
        if self.original_pixmap is not None:
            painter.save()
            painter.setOpacity(0.9 if self._is_panning() else 1.0)
            painter.drawPixmap(page, self.original_pixmap, QRectF(self.original_pixmap.rect()))
            painter.restore()
        crop = self.crop if draft is None else draft
        if crop is not None:
            rect = self._crop_rect(crop)
            opening = rect.intersected(page)
            if not opening.isEmpty():
                mask = QPainterPath()
                mask.setFillRule(Qt.FillRule.OddEvenFill)
                mask.addRect(page)
                mask.addRect(opening)
                painter.fillPath(mask, QColor(0, 0, 0, 140))
            painter.setPen(QPen(QColor("#bb86fc"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)
            if not self.manual_armed:
                painter.setBrush(QColor("#bb86fc"))
                for _, handle in self._handles(rect):
                    painter.drawRect(handle)
        painter.end()
        self.setPixmap(canvas)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._pan_to(self._offset)
        if self._drag is None:
            self._restore_cursor()
        self._refresh()
        self.viewChanged.emit()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.DevicePixelRatioChange:
            self._refresh()
        if (
            event.type()
            in (
                QEvent.Type.UngrabMouse,
                QEvent.Type.FocusOut,
                QEvent.Type.WindowDeactivate,
                QEvent.Type.Hide,
            )
            and self._drag is not None
        ):
            self._cancel_drag()
        if (
            event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
            and self._is_panning()
        ):
            self._cancel_drag()
            event.accept()
            return True
        return super().event(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self.original_pixmap is None:
            return
        button = event.button()
        point = event.position()
        if button == Qt.MouseButton.MiddleButton or (
            button == Qt.MouseButton.LeftButton and self.hand_active and self._drag is None
        ):
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._drag = PreviewDrag(point, self._offset, button=button)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self._refresh()
            event.accept()
            return
        if button != Qt.MouseButton.LeftButton or self._drag is not None:
            return
        if self.crop is not None:
            rect = self._crop_rect(self.crop)
            handle = self._handle_at(point)
            if handle is not None:
                self._restore_cursor(point)
                self._drag = PreviewDrag(point, self._offset, self.crop, handle)
            elif rect.contains(point):
                self._drag = PreviewDrag(point, self._offset, self.crop)
            return
        if not self.manual_armed:
            return
        self._drag = PreviewDrag(point, self._offset)

    def _drag_crop(self, drag: PreviewDrag, end: QPointF) -> Crop | None:
        width, height = self.image_size
        if drag.crop is None:
            selection = QRectF(drag.start, end).normalized().intersected(self._display_rect())
            if selection.width() <= 5 or selection.height() <= 5:
                return None
            start = self.map_to_source(selection.topLeft())
            stop = self.map_to_source(selection.bottomRight())
            left, top = max(0, round(start.x())), max(0, round(start.y()))
            right, bottom = min(width, round(stop.x())), min(height, round(stop.y()))
            return (left, top, right - left, bottom - top) if right > left and bottom > top else None
        x, y, w, h = drag.crop
        delta = (end - drag.start) / self.scale
        dx, dy = round(delta.x()), round(delta.y())
        if drag.handle is None:
            return min(width - w, max(0, x + dx)), min(height - h, max(0, y + dy)), w, h
        right, bottom = x + w, y + h
        horizontal, vertical = drag.handle
        if horizontal > 0:
            right = min(width, max(x + 1, right + dx))
        elif horizontal < 0:
            x = max(0, min(right - 1, x + dx))
        if vertical > 0:
            bottom = min(height, max(y + 1, bottom + dy))
        elif vertical < 0:
            y = max(0, min(bottom - 1, y + dy))
        return x, y, right - x, bottom - y

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        drag = self._drag
        if drag is None:
            self._restore_cursor(event.position())
            return
        if self._is_panning():
            self._pan_to(drag.offset + event.position() - drag.start)
            self._refresh()
        else:
            self._refresh(self._drag_crop(drag, event.position()))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        drag = self._drag
        if drag is None or event.button() != drag.button:
            return
        panning = self._is_panning()
        self._drag = None
        if panning:
            self._pan_to(drag.offset + event.position() - drag.start)
            event.accept()
        else:
            crop = self._drag_crop(drag, event.position())
            if crop is not None and crop != drag.crop:
                signal = self.cropSelected if self.manual_armed else self.cropAdjusted
                signal.emit(crop)
        self._restore_cursor(event.position())
        self._refresh()


# The viewer retains its controls to synchronize them with the viewport.
class PDFViewer(QWidget):  # pylint: disable=too-many-instance-attributes
    cropSelected = Signal(tuple)
    cropAdjusted = Signal(tuple)
    handToggled = Signal()
    pageChanged = Signal(int)
    sourceRotationRequested = Signal(int)
    documentSelectionRequested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ui = Ui_PDFViewer()
        ui.setupUi(self)  # pyright: ignore[reportUnknownMemberType]
        self._ui = ui
        self.setStyleSheet(load_stylesheet("pdf_toolbar.qss"))
        self.previous_btn = ui.previousButton
        self.next_btn = ui.nextButton
        self.page_number = ui.pageNumber
        self.zoom_out_btn = ui.zoomOutButton
        self.zoom_percent_btn = ui.zoomPercentButton
        self.zoom_in_btn = ui.zoomInButton
        self.cursor_btn = ui.cursorButton
        self.hand_btn = ui.handButton
        self.fit_btn = ui.fitButton
        self.cursor_btn.setIcon(load_icon("pointer"))
        self.hand_btn.setIcon(load_icon("hand"))
        self.fit_btn.setIcon(load_icon("fit"))
        self.preview = _SourcePreview()
        self.preview.setObjectName("pdfPreview")
        self.preview.documentSelectionRequested.connect(self.documentSelectionRequested)
        self.preview.cropSelected.connect(self.cropSelected)
        self.preview.cropAdjusted.connect(self.cropAdjusted)
        self.preview.viewChanged.connect(self._update_view_controls)
        self.set_page_controls(0, 0)
        self.previous_btn.clicked.connect(lambda: self.page_number.stepBy(-1))
        self.next_btn.clicked.connect(lambda: self.page_number.stepBy(1))
        self.page_number.valueChanged.connect(self.pageChanged)  # pylint: disable=no-member
        self.zoom_out_btn.clicked.connect(lambda: self.preview.zoom(-1))
        self.zoom_in_btn.clicked.connect(lambda: self.preview.zoom(1))
        self.zoom_percent_btn.clicked.connect(self.preview.actual_size)
        self.fit_btn.clicked.connect(self.preview.fit_view)
        self.cursor_btn.clicked.connect(lambda: self._toggle_hand(False))
        self.hand_btn.clicked.connect(lambda: self._toggle_hand(True))
        ui.rotateSourceLeftButton.clicked.connect(lambda: self.sourceRotationRequested.emit(-90))
        ui.rotateSourceRightButton.clicked.connect(lambda: self.sourceRotationRequested.emit(90))
        self._update_view_controls()
        ui.sourceLayout.addWidget(self.preview, 1)

    @property
    def manual_armed(self) -> bool:
        return self.preview.manual_armed

    def set_image(self, rgb: RGBImage) -> None:
        self.preview.set_image(rgb)

    def clear_image(self) -> None:
        self.preview.clear_image()

    def set_selection(self, crop: Crop | None, *, armed: bool = False) -> None:
        self.preview.set_selection(crop, armed=armed)

    def set_page_controls(self, page_count: int, number: int) -> None:
        with QSignalBlocker(self.page_number):
            self.page_number.setSpecialValueText("" if page_count else " ")
            self.page_number.setRange(int(page_count > 0), page_count)
            self.page_number.setValue(number)
            self.page_number.setEnabled(page_count > 0)
        self._update_page_arrows(self.page_number.value())

    def _update_page_arrows(self, number: int) -> None:
        self.previous_btn.setEnabled(number > self.page_number.minimum())
        self.next_btn.setEnabled(number < self.page_number.maximum())

    def _update_view_controls(self) -> None:
        has_image = self.preview.original_pixmap is not None
        self.zoom_percent_btn.setText(f"{self.preview.scale:.0%}" if has_image else "100%")
        self.zoom_out_btn.setEnabled(has_image and self.preview.can_zoom(-1))
        self.zoom_in_btn.setEnabled(has_image and self.preview.can_zoom(1))
        for button in (self.zoom_percent_btn, self.cursor_btn, self.hand_btn, self.fit_btn):
            button.setEnabled(has_image)
        self._ui.rotateSourceLeftButton.setEnabled(has_image)
        self._ui.rotateSourceRightButton.setEnabled(has_image)
        active_button = self.hand_btn if self.preview.hand_active else self.cursor_btn
        active_button.setChecked(True)

    def _toggle_hand(self, active: bool) -> None:
        if active == self.preview.hand_active:
            return
        self.preview.set_hand(active)
        self.handToggled.emit()
