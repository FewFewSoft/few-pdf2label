from pathlib import Path

from PySide6.QtGui import QDropEvent


def pdf_paths(event: QDropEvent) -> list[str]:
    mime = event.mimeData()
    if not mime.hasUrls():
        return []
    urls = mime.urls()
    if not urls or any(not u.isLocalFile() or Path(u.toLocalFile()).suffix.lower() != ".pdf" for u in urls):
        return []
    return [u.toLocalFile() for u in urls]
