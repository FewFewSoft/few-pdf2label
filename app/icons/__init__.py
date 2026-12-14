from pathlib import Path

from PySide6.QtGui import QIcon


def load_icon(name: str) -> QIcon:
    return QIcon(str(Path(__file__).with_name(f"{name}.svg")))
