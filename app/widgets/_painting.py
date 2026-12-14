from PySide6.QtGui import QImage, QPixmap

from app.pdf import RGBImage


def pixmap_from_rgb(rgb: RGBImage) -> QPixmap:
    h, w, ch = rgb.shape
    qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)
