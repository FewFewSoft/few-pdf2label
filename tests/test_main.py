import gc
from pathlib import Path

import pymupdf as fitz
import pytest
from PIL import Image
from PySide6.QtCore import QCoreApplication, QDeadlineTimer, QEvent, QEventLoop, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSplitter, QWidget

from app import main
from app.main_window import MainWindow
from app.orchestrator import Orchestrator
from app.services.export import ExportService
from app.services.label import LabelService
from app.services.pdf import PdfService
from app.settings import ConfigurationStore
from app.styles import load_stylesheet
from app.widgets.artwork_label import ArtworkLabel


def test_window_owns_generated_panels_and_custom_previews(qt_app: QApplication) -> None:
    window = MainWindow()
    try:
        central = window.centralWidget()
        splitter = window.findChild(QSplitter)
        assert isinstance(splitter, QSplitter)
        assert splitter.parentWidget() is central
        assert splitter.widget(0) is window.file_panel.parentWidget()
        assert splitter.widget(1) is window.pdf_viewer.parentWidget()
        assert splitter.widget(2) is window.actions_panel.parentWidget()
        assert window.notification.parentWidget() is window.findChild(QWidget, "headerBand")
        assert window.pdf_viewer.preview.parentWidget() is window.pdf_viewer
        assert window.label_preview.parentWidget() is window.actions_panel
    finally:
        window.deleteLater()
        QCoreApplication.sendPostedEvents(window, QEvent.Type.DeferredDelete)
        qt_app.processEvents()


def test_application_styled_widgets_have_square_corners(qt_app: QApplication) -> None:
    window = MainWindow()
    try:
        window.show()
        qt_app.processEvents()
        for widget in (window.pdf_viewer.preview, window.actions_panel, window.label_preview):
            assert widget.mask().isEmpty()

        styles_dir = Path(__file__).resolve().parents[1] / "app" / "styles"
        for stylesheet in styles_dir.glob("*.qss"):
            assert "border-radius" not in load_stylesheet(stylesheet.name), stylesheet.name
    finally:
        window.close()


def test_window_can_be_deleted_before_initial_layout(qt_app: QApplication, capsys: pytest.CaptureFixture[str]) -> None:
    window = MainWindow()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(window, QEvent.Type.DeferredDelete)
    qt_app.processEvents()
    assert capsys.readouterr().err == ""


def test_pdf_toolbar_places_pagination_left_and_navigation_right(qt_app: QApplication) -> None:
    window = MainWindow()
    viewer = window.pdf_viewer
    try:
        window.show()
        qt_app.processEvents()
        rotate_left = viewer.findChild(QPushButton, "rotateSourceLeftButton")
        rotate_right = viewer.findChild(QPushButton, "rotateSourceRightButton")
        assert isinstance(rotate_left, QPushButton)
        assert isinstance(rotate_right, QPushButton)
        assert rotate_left.text() == "Left"
        assert rotate_right.text() == "Right"
        for width in (viewer.minimumSizeHint().width(), 750):
            viewer.resize(width, 420)
            qt_app.processEvents()
            controls = (
                viewer.previous_btn,
                viewer.page_number,
                viewer.next_btn,
                rotate_left,
                rotate_right,
                viewer.cursor_btn,
                viewer.hand_btn,
                viewer.zoom_out_btn,
                viewer.zoom_in_btn,
                viewer.zoom_percent_btn,
                viewer.fit_btn,
            )
            for first, second in zip(controls, controls[1:]):
                assert first.geometry().right() < second.geometry().left()
            assert viewer.previous_btn.geometry().left() == viewer.rect().left()
            assert viewer.fit_btn.geometry().right() == viewer.rect().right()
        for control in controls:
            assert window.actions_panel.findChild(type(control), control.objectName()) is None
    finally:
        window.deleteLater()
        QCoreApplication.sendPostedEvents(window, QEvent.Type.DeferredDelete)
        qt_app.processEvents()


def test_only_retained_panel_headings_are_present(qt_app: QApplication) -> None:
    window = MainWindow()
    try:
        window.show()
        qt_app.processEvents()
        for name in ("fileTitle", "sourceTitle", "labelTitle", "outputTitle"):
            assert window.findChild(QLabel, name) is None
        for name, title in (("selectionTitle", "Selection"), ("rotationTitle", "Rotate"), ("previewTitle", "Preview")):
            heading = window.findChild(QLabel, name)
            assert isinstance(heading, QLabel)
            assert heading.text() == title
        artwork = window.findChild(ArtworkLabel, "labelArtwork")
        assert isinstance(artwork, ArtworkLabel)
        assert artwork.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    finally:
        window.close()


def _visible_artwork(widget: ArtworkLabel) -> QRect:
    image = QImage(widget.size(), QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    widget.render(image, QPoint(), renderFlags=QWidget.RenderFlag.DrawChildren)
    bounds = QRect()
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixelColor(x, y).alpha() >= 16:
                bounds |= QRect(x, y, 1, 1)
    assert bounds.isValid()
    return bounds.translated(widget.mapTo(widget.window(), QPoint()))


def _source_artwork_size() -> QSize:
    original = Path(__file__).resolve().parents[1] / "app" / "artwork" / "elfew-winking.png"
    with Image.open(original) as image:
        bounds = image.getchannel("A").point([0] * 16 + [255] * 240).getbbox()
        assert bounds is not None
        left, top, right, bottom = bounds
    return QSize(right - left, bottom - top)


def _check_artwork_fit(wink: ArtworkLabel, area: QRect, source_size: QSize) -> None:
    bounds = _visible_artwork(wink)
    assert area.contains(bounds)
    assert abs(bounds.center().x() - area.center().x()) <= 1
    assert bounds.bottom() == area.bottom()
    expected = source_size.scaled(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
    assert abs(bounds.width() - expected.width()) <= 1
    assert abs(bounds.height() - expected.height()) <= 1


def test_artwork_visible_geometry_at_normal_and_minimum_sizes(qt_app: QApplication) -> None:
    window = MainWindow()
    try:
        window.show()
        qt_app.processEvents()
        panel = window.actions_panel
        header = window.findChild(QWidget, "headerBand")
        wink = window.findChild(ArtworkLabel, "labelArtwork")
        assert isinstance(header, QWidget)
        assert panel.findChild(QLabel, "sleepingArtwork") is None
        assert isinstance(wink, ArtworkLabel)
        source_size = _source_artwork_size()
        assert panel.width() == 275

        splitter = window.findChild(QSplitter)
        assert isinstance(splitter, QSplitter)
        normal_size = window.size()
        for size, panel_width in (
            (normal_size, 275),
            (normal_size, 310),
            (window.minimumSize(), 1),
            (QSize(1600, 900), 310),
            (normal_size, 275),
        ):
            window.resize(size)
            splitter.setSizes([255, splitter.width() - 255 - panel_width, panel_width])
            qt_app.processEvents()
            panel_rect = panel.rect().translated(panel.mapTo(window, panel.rect().topLeft()))
            wink_rect = wink.rect().translated(wink.mapTo(window, QPoint()))
            assert (wink_rect.left(), wink_rect.right()) == (panel_rect.left(), panel_rect.right())
            assert wink_rect.top() == header.y()
            assert wink_rect.bottom() + 1 == panel_rect.top()
            assert header.height() == 112
            _check_artwork_fit(wink, wink_rect, source_size)
            qt_app.processEvents()
            assert wink_rect == wink.rect().translated(wink.mapTo(window, QPoint()))
            assert panel_rect == panel.rect().translated(panel.mapTo(window, QPoint()))
            assert panel_rect.top() == window.file_panel.mapTo(window, window.file_panel.rect().topLeft()).y()
            assert panel_rect.top() == window.pdf_viewer.mapTo(window, window.pdf_viewer.rect().topLeft()).y()
            export_bottom = panel.save_btn.mapTo(window, panel.save_btn.rect().bottomLeft()).y()
            assert 0 < panel_rect.bottom() - export_bottom < 24
            assert window.label_preview.height() >= window.label_preview.minimumHeight()

        # A multiline banner makes the header tall enough to exercise width-limited fit.
        window.notification.error("\n".join(["Export failed"] * 9))
        qt_app.processEvents()
        wink_rect = wink.rect().translated(wink.mapTo(window, QPoint()))
        assert wink_rect.height() > source_size.scaled(wink_rect.size(), Qt.AspectRatioMode.KeepAspectRatio).height()
        assert wink_rect.bottom() + 1 == panel.mapTo(window, QPoint()).y()
        _check_artwork_fit(wink, wink_rect, source_size)
        window.notification.clear()
        qt_app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, QDeadlineTimer(1000))

        preview_height = window.label_preview.height()
        window.resize(window.width(), window.height() + 120)
        qt_app.processEvents()
        assert window.label_preview.height() == preview_height + 120

    finally:
        window.close()


def test_header_layout_follows_title_and_notification_content(qt_app: QApplication) -> None:
    window = MainWindow()
    try:
        window.show()
        qt_app.processEvents()
        header = window.findChild(QWidget, "headerBand")
        wink = window.findChild(ArtworkLabel, "labelArtwork")
        splitter = window.findChild(QSplitter)
        assert isinstance(header, QWidget)
        assert isinstance(splitter, QSplitter)
        header_layout = header.layout()
        assert isinstance(header_layout, QHBoxLayout)
        stack = window.findChild(QWidget, "brandStack")
        assert isinstance(stack, QWidget)
        title_row = window.findChild(QHBoxLayout, "titleRow")
        assert isinstance(title_row, QHBoxLayout)
        assert title_row.indexOf(stack) >= 0
        assert isinstance(wink, ArtworkLabel)
        assert header_layout.indexOf(wink) == 1
        title = window.findChild(QLabel, "brandTitle")
        subtitle = window.findChild(QLabel, "brandSubtitle")
        assert isinstance(title, QLabel)
        assert isinstance(subtitle, QLabel)
        assert header.height() == header.sizeHint().height() == 112
        assert wink.height() == header.height()
        assert abs(stack.geometry().center().y() - title_row.geometry().center().y()) <= 1
        header_rect = header.rect().translated(header.mapTo(window, header.rect().topLeft()))
        splitter_rect = splitter.rect().translated(splitter.mapTo(window, splitter.rect().topLeft()))
        assert (header_rect.left(), header_rect.right()) == (splitter_rect.left(), splitter_rect.right())
        assert title.parentWidget() is subtitle.parentWidget() is stack
        assert title.x() == subtitle.x() == stack.x() == 0
        assert title.geometry().bottom() + 1 == subtitle.geometry().top()

        window.notification.success("Saved")
        qt_app.processEvents()
        assert window.notification.isVisible()
        assert window.notification.y() - title_row.geometry().bottom() - 1 == 12
        assert window.notification.geometry().right() < wink.geometry().left()
        assert splitter.y() == header.y() + window.notification.geometry().bottom() + 1
        assert header.height() == 112 + window.notification.height()
        window.notification.close_button.click()
        qt_app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, QDeadlineTimer(1000))
        assert splitter.y() == header.y() + header.height()
        assert header.height() == 112

        title.setStyleSheet("font-size: 105px;")
        qt_app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, QDeadlineTimer(1000))
        assert stack.height() > 100
        assert header.height() == wink.height() == stack.height() + 12
    finally:
        window.close()


def test_pdf_controls_and_file_rows_have_icons(qt_app: QApplication) -> None:
    window = MainWindow()
    window.show()
    qt_app.processEvents()
    files = window.file_panel
    viewer = window.pdf_viewer
    for button in (
        files.add_btn,
        files.remove_btn,
        files.settings_btn,
        viewer.cursor_btn,
        viewer.hand_btn,
        viewer.fit_btn,
    ):
        assert not button.icon().pixmap(16, 16).isNull()
        assert button.accessibleName() == button.toolTip()
        assert button.toolTip()
    for button in (viewer.cursor_btn, viewer.hand_btn):
        assert not button.text()
        assert button.isCheckable()
    assert not viewer.fit_btn.text()
    assert viewer.fit_btn.toolTip() == "Fit page to view"
    assert not files.remove_btn.isEnabled()

    hint_icon = files.file_list.hint.findChild(QLabel, "fileIcon")
    assert isinstance(hint_icon, QLabel)
    assert not hint_icon.pixmap().isNull()
    icons: list[int] = []
    for index, path in enumerate(("first.pdf", "second.pdf")):
        files.add_file_row(path)
        row = files.file_list.itemWidget(files.file_list.item(index))
        assert row is not None
        name = row.findChild(QPushButton)
        assert isinstance(name, QPushButton)
        assert not name.icon().pixmap(16, 16).isNull()
        assert name.toolTip() == path
        icons.append(name.icon().cacheKey())
    assert icons[0] == icons[1]
    window.close()


def test_splitter_preserves_toolbar_and_preview_header_width(qt_app: QApplication) -> None:
    window = MainWindow()
    try:
        window.resize(window.minimumSize())
        window.show()
        qt_app.processEvents()
        splitter = window.findChild(QSplitter)
        assert isinstance(splitter, QSplitter)
        splitter.setSizes([window.width(), 1, 1])
        source_header = window.pdf_viewer.findChild(QGridLayout, "sourceHeader")
        preview_header = window.actions_panel.findChild(QHBoxLayout, "previewHeader")
        assert isinstance(source_header, QGridLayout)
        assert isinstance(preview_header, QHBoxLayout)
        for header in (source_header, preview_header):
            assert header.geometry().width() >= header.minimumSize().width()
    finally:
        window.deleteLater()
        QCoreApplication.sendPostedEvents(window, QEvent.Type.DeferredDelete)
        qt_app.processEvents()


def test_signals_survive_without_a_python_controller_reference(qt_app: QApplication, tmp_path: Path) -> None:
    source = tmp_path / "source.pdf"
    with fitz.open() as document:
        document.new_page()
        document.new_page()
        document.save(source)  # pyright: ignore[reportUnknownMemberType]

    window = MainWindow()
    Orchestrator(
        window,
        pdf_service=PdfService(2.2),
        label_service=LabelService(),
        export_service=ExportService(),
        settings=ConfigurationStore(tmp_path / "conf" / "config.json"),
    )
    gc.collect()
    page_changes = QSignalSpy(window.pdf_viewer.pageChanged)
    controller = window.findChild(Orchestrator)
    assert isinstance(controller, Orchestrator)
    destroyed = QSignalSpy(controller.destroyed)
    del controller
    try:
        window.file_panel.pathsAdded.emit([str(source)])
        assert page_changes.count() == 0
        assert window.pdf_viewer.next_btn.isEnabled()
        window.pdf_viewer.next_btn.click()
        assert page_changes.count() == 1
        assert not window.pdf_viewer.next_btn.isEnabled()
        window.actions_panel.manual_btn.click()
        window.pdf_viewer.preview.cropSelected.emit((0, 0, 100, 100))
        assert window.actions_panel.save_btn.isEnabled()
    finally:
        window.deleteLater()
        QCoreApplication.sendPostedEvents(window, QEvent.Type.DeferredDelete)
        qt_app.processEvents()
    assert destroyed.count() == 1


def test_main_starts_desktop_offscreen(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def check_application() -> int:
        application = QApplication.instance()
        assert isinstance(application, QApplication)
        assert application.applicationName() == "few-pdf2label"
        assert application.organizationName() == "FewFewSoft"
        assert "QToolTip" in application.styleSheet()
        (window,) = QApplication.topLevelWidgets()
        assert isinstance(window, MainWindow)
        assert window.isVisible()
        assert window.windowTitle() == "few-pdf2label"
        assert not window.windowIcon().isNull()
        controller = window.findChild(Orchestrator)
        assert isinstance(controller, Orchestrator)
        assert controller.parent() is window
        window.close()
        application.setStyleSheet("")
        assert application.style().objectName() == "fusion"
        return 7

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr(QApplication, "exec", staticmethod(check_application))
    monkeypatch.setattr(main, "checkout_config_path", lambda: tmp_path / "conf" / "config.json")
    assert QApplication.instance() is None
    try:
        assert main.main() == 7
    finally:
        application = QApplication.instance()
        if isinstance(application, QApplication):
            application.shutdown()
