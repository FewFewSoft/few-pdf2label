import os
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image
from PySide6.QtCore import QObject, QStandardPaths, Slot
from PySide6.QtWidgets import QDialog

from app.label import Crop
from app.main_window import MainWindow
from app.pdf import RenderedPage
from app.services.export import ExportService
from app.services.label import LabelService
from app.services.pdf import PdfService
from app.settings import ConfigurationError, ConfigurationStore, SafetyMargins
from app.widgets.settings_dialog import SettingsDialog


# The controller keeps explicit widget references and owns document and selection state.
class Orchestrator(QObject):  # pylint: disable=too-many-instance-attributes
    def __init__(
        self,
        window: MainWindow,
        *,
        pdf_service: PdfService,
        label_service: LabelService,
        export_service: ExportService,
        settings: ConfigurationStore,
    ) -> None:
        super().__init__(window)
        self._pdf_service = pdf_service
        self._label_service = label_service
        self._export_service = export_service
        self.file_panel = window.file_panel
        self.pdf_viewer = window.pdf_viewer
        self.label_preview = window.label_preview
        self.actions_panel = window.actions_panel
        self.notification = window.notification
        self._settings = settings
        try:
            self._margins = settings.load()
        except ConfigurationError as error:
            self._margins = SafetyMargins()
            self.notification.error(str(error))
        self.label_preview.set_safety_margins(self._margins)

        self._source: str | None = None
        self._page_count = 0
        self._page_index = 0
        self.rendered_page: RenderedPage | None = None
        self.current_crop: Crop | None = None
        self.rotation = 0

        self.file_panel.pathsAdded.connect(self.add_pdf_paths)
        self.file_panel.currentFileChanged.connect(self.load_selected)
        self.file_panel.settingsRequested.connect(self._open_settings)
        self.pdf_viewer.documentSelectionRequested.connect(self.import_and_select_pdf)
        self.label_preview.documentSelectionRequested.connect(self.import_and_select_pdf)
        self.pdf_viewer.cropSelected.connect(self.set_manual_crop)
        self.pdf_viewer.cropAdjusted.connect(self.adjust_crop)
        self.pdf_viewer.handToggled.connect(self._on_hand_toggled)
        self.pdf_viewer.pageChanged.connect(self.change_page)
        self.pdf_viewer.sourceRotationRequested.connect(self.rotate_source)
        self.actions_panel.exportRequested.connect(self.save_current)
        self.actions_panel.autoRequested.connect(self.auto_select)
        self.actions_panel.manualRequested.connect(self.arm_manual_selection)
        self.actions_panel.clearRequested.connect(self.clear_selection)
        self.actions_panel.rotationRequested.connect(self.rotate_preview)

    @Slot()
    def _open_settings(self) -> None:
        dialog = SettingsDialog(self._margins, self.file_panel.window())
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted:
                margins = dialog.margins()
                backup = self._settings.save(margins)
                self._margins = margins
                self.label_preview.set_safety_margins(margins)
                if backup is not None:
                    self.notification.success(f"Settings saved. The invalid file was preserved at:\n{backup}")
        except ConfigurationError as error:
            self.notification.error(str(error))
        finally:
            dialog.deleteLater()

    @Slot(list)
    def add_pdf_paths(self, paths: Sequence[str]) -> None:
        if not paths:
            return
        existing = {os.path.normcase(os.path.abspath(p)) for p in self.file_panel.file_paths()}
        for p in paths:
            key = os.path.normcase(os.path.abspath(p))
            if self._pdf_service.is_candidate(p) and key not in existing:
                self.file_panel.add_file_row(p)
                existing.add(key)
        self.file_panel.select_first_if_needed()

    @Slot(str)
    def import_and_select_pdf(self, path: str) -> None:
        if self._pdf_service.is_candidate(path):
            self.file_panel.select_pdf(path)

    @Slot()
    def load_selected(self) -> None:
        self._source = None
        self._page_count = 0
        self._page_index = 0
        self._invalidate_render()
        self._update_page_controls()
        source = self.file_panel.current_path()
        if source is None:
            return
        # Report PDF library and file errors through the banner at the UI boundary.
        try:
            self._page_count = self._pdf_service.page_count(source)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            self.notification.error(f"Could not open PDF.\n{exc}")
            return
        self._source = source
        self._update_page_controls()
        self._render_page(source, self._page_index)

    @Slot(int)
    def change_page(self, number: int) -> None:
        source = self._source
        if source is None or not 1 <= number <= self._page_count or number == self._page_index + 1:
            return
        self._page_index = number - 1
        self._invalidate_render()
        self._update_page_controls()
        self._render_page(source, self._page_index)

    def _update_page_controls(self) -> None:
        number = self._page_index + 1 if self._page_count else 0
        self.pdf_viewer.set_page_controls(self._page_count, number)

    def _invalidate_render(self) -> None:
        self.rendered_page = None
        self.current_crop = None
        self.rotation = 0
        self.pdf_viewer.clear_image()
        self.label_preview.clear_image()
        self.actions_panel.clear_selection_origin()
        self._update_selection_controls()

    @Slot()
    def _on_hand_toggled(self) -> None:
        if self.current_crop is None and not self.pdf_viewer.manual_armed:
            self.actions_panel.clear_selection_origin()
        self._update_selection_controls()

    def _update_selection_controls(self) -> None:
        self.actions_panel.set_selection_controls(
            has_page=self.rendered_page is not None,
            has_selection=self.current_crop is not None,
            armed=self.pdf_viewer.manual_armed,
        )

    def _render_page(self, source: str, index: int) -> None:
        # Either rendering or displaying the page can fail after navigation.
        try:
            rendered = self._pdf_service.render(source, index)
            self.pdf_viewer.set_image(rendered.rgb)
            self.rendered_page = rendered
            self._update_selection_controls()
        except Exception as e:  # pylint: disable=broad-exception-caught
            self._invalidate_render()
            self.notification.error(f"Could not render PDF page.\n{e}")

    @Slot(int)
    def rotate_source(self, degrees: int) -> None:
        page = self.rendered_page
        if page is None:
            return
        try:
            rotated = replace(page, rgb=np.rot90(page.rgb, -(degrees // 90)).copy())
            self.pdf_viewer.set_selection(None)
            self.pdf_viewer.set_image(rotated.rgb)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            self._invalidate_render()
            self.notification.error(f"Could not rotate PDF page.\n{exc}")
            return
        self.rendered_page = rotated
        self.actions_panel.manual_btn.click()

    def _reset_selection(self, *, armed: bool = False) -> None:
        self.current_crop = None
        self.rotation = 0
        self.pdf_viewer.set_selection(None, armed=armed)
        self._update_selection_controls()
        self.label_preview.clear_image()

    @Slot()
    def auto_select(self) -> None:
        page = self.rendered_page
        if page is None:
            return
        self._reset_selection()
        # Detection failures leave the selection cleared and report the library error.
        try:
            crop = self._label_service.detect(page)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            self.actions_panel.clear_selection_origin()
            self.notification.error(f"Could not detect a label.\n{exc}")
            return
        if crop is None:
            self.actions_panel.clear_selection_origin()
            self.notification.warning("No label detected. Use Manual to select one.")
            return
        self._apply_crop(crop)

    @Slot()
    def arm_manual_selection(self) -> None:
        page = self.rendered_page
        if page is None:
            return
        self._reset_selection(armed=True)

    @Slot(tuple)
    def set_manual_crop(self, crop: Crop) -> None:
        if self.rendered_page is None or not self.pdf_viewer.manual_armed:
            return
        self._apply_crop(crop)

    @Slot(tuple)
    def adjust_crop(self, crop: Crop) -> None:
        if self.rendered_page is not None and self.current_crop is not None:
            self.actions_panel.mark_selection_manual()
            self._apply_crop(crop, preserve_view=True)

    def _apply_crop(self, crop: Crop, *, preserve_view: bool = False) -> None:
        self.current_crop = crop
        self._refresh_label(preserve_view=preserve_view)

    def _refresh_label(self, *, preserve_view: bool) -> None:
        # Conversion and Qt display failures both invalidate the selected label.
        try:
            self.label_preview.set_image(np.asarray(self.current_label()).copy(), preserve_view=preserve_view)
            self.pdf_viewer.set_selection(self.current_crop)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            self.clear_selection()
            self.notification.error(f"Could not preview label.\n{exc}")
            return
        self._update_selection_controls()

    @Slot(int)
    def rotate_preview(self, degrees: int) -> None:
        if self.current_crop is None:
            return
        self.rotation = (self.rotation + degrees) % 360
        self._refresh_label(preserve_view=True)

    def current_label(self) -> Image.Image:
        return self._label_service.generate(self.rendered_page, self.current_crop, self.rotation)

    @Slot()
    def clear_selection(self) -> None:
        if self.rendered_page is None:
            return
        self._reset_selection()
        self.actions_panel.clear_selection_origin()

    @Slot()
    def save_current(self) -> None:
        if self.rendered_page is not None and self.current_crop is not None:
            self._save_pdf(self.rendered_page.source)

    def _save_pdf(self, source_path: str) -> None:
        # Export crosses the PDF, image, Qt path and filesystem boundaries.
        try:
            now = datetime.now()
            downloads = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
            if not downloads:
                raise OSError("Could not locate your Downloads folder.")
            output = self._export_service.write(self.current_label(), source_path, Path(downloads), now)
            self.notification.success("Exported:", output)
        except Exception as e:  # pylint: disable=broad-exception-caught
            self.notification.error(f"Could not save label.\n{e}")
