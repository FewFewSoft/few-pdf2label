import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app.main_window import MainWindow
from app.orchestrator import Orchestrator
from app.services.export import ExportService
from app.services.label import LabelService
from app.services.pdf import PdfService
from app.settings import ConfigurationError, ConfigurationStore, checkout_config_path
from app.styles import load_stylesheet


def main() -> int:
    application = QApplication([sys.argv[0]])
    application.setApplicationName("few-pdf2label")
    application.setOrganizationName("FewFewSoft")
    application.setStyle("Fusion")
    application.setStyleSheet(load_stylesheet("tooltip.qss"))
    try:
        settings = ConfigurationStore(checkout_config_path())
    except (ConfigurationError, OSError) as error:
        QMessageBox.critical(None, "Configuration Error", str(error))
        return 1
    window = MainWindow()
    # The window owns the controller through Qt parenting.
    Orchestrator(
        window,
        pdf_service=PdfService(2.2),
        label_service=LabelService(),
        export_service=ExportService(),
        settings=settings,
    )
    window.show()
    return application.exec()
