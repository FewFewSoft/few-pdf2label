from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QPaintEvent, QPainter, QPixmap
from PySide6.QtWidgets import QWidget


class ArtworkLabel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._artwork = QPixmap()
        self._preferred_width = 0

    def set_preferred_width(self, width: int) -> None:
        if width != self._preferred_width:
            self._preferred_width = width
            self.updateGeometry()

    def sizeHint(self) -> QSize:
        return QSize(self._preferred_width, 0)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, 0)

    def load_artwork(self, filename: str) -> None:
        path = Path(__file__).resolve().parents[1] / "artwork" / filename
        artwork = QPixmap(str(path))
        if artwork.isNull():
            return
        with Image.open(path) as image:
            # Exclude nearly transparent noise scattered around the silhouette.
            alpha = image.convert("RGBA").getchannel("A")
            bounds = alpha.point([0] * 16 + [255] * 240).getbbox()
        if bounds is not None:
            left, top, right, bottom = bounds
            self._artwork = artwork.copy(left, top, right - left, bottom - top)
            self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        if self._artwork.isNull() or self.size().isEmpty():
            return
        size = self._artwork.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        target = QRect((self.width() - size.width()) // 2, self.height() - size.height(), size.width(), size.height())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(target, self._artwork)
