import subprocess
import sys
from html import escape
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QWidget

from app.styles import load_stylesheet
from app.ui.generated.ui_notification_banner import Ui_NotificationBanner


class NotificationBanner(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ui = Ui_NotificationBanner()
        ui.setupUi(self)  # pyright: ignore[reportUnknownMemberType]
        self.message = ui.message
        self.close_button = ui.closeButton
        self._file_path: Path | None = None

        self.message.linkActivated.connect(self._reveal_file)  # pylint: disable=no-member
        self.close_button.clicked.connect(self.clear)
        self.clear()

    def success(self, message: str, file_path: str | Path | None = None) -> None:
        self._show_message(message, "success", Path(file_path).absolute() if file_path is not None else None)

    def warning(self, message: str) -> None:
        self._show_message(message, "warning")

    def error(self, message: str) -> None:
        self._show_message(message, "error")

    def clear(self) -> None:
        self.hide()
        self.message.clear()
        self.message.setToolTip("")
        self._file_path = None

    def _show_message(self, message: str, severity: str, file_path: Path | None = None) -> None:
        self._file_path = file_path
        content = escape(message).replace("\n", "<br>")
        if file_path is not None:
            content += f' <a style="color:#e5ccff" href="reveal">{escape(file_path.name)}</a>'
        self.message.setWordWrap(file_path is None)
        self.message.setToolTip(f"<qt>{escape(str(file_path))}</qt>" if file_path is not None else "")
        self.setProperty("severity", severity)
        self.setStyleSheet(load_stylesheet("notification_banner.qss"))
        self.message.setText(content)
        self.show()

    def _reveal_file(self, link: str) -> None:
        path = self._file_path
        if link != "reveal" or path is None:
            return

        try:
            if not path.is_file():
                self.error(f"The exported PDF is no longer available:\n{path}")
                return
            if sys.platform == "win32":
                command = ["explorer.exe", "/select,", str(path)]
                subprocess.Popen(command, shell=False)  # pylint: disable=consider-using-with
            elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent))):
                raise OSError("Could not launch the file manager.")
        except OSError as exc:
            self.error(f"Could not reveal the exported PDF:\n{path}\n{exc}")
