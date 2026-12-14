# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'main_window.ui'
##
## Created by: Qt User Interface Compiler version 6.12.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMainWindow,
    QSizePolicy, QSpacerItem, QSplitter, QVBoxLayout,
    QWidget)

from app.widgets.actions_panel import ActionsPanel
from app.widgets.artwork_label import ArtworkLabel
from app.widgets.file_panel import FilePanel
from app.widgets.notification_banner import NotificationBanner
from app.widgets.pdf_viewer import PDFViewer
class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1250, 810)
        MainWindow.setMinimumSize(QSize(0, 650))
        self.centralWidget = QWidget(MainWindow)
        self.centralWidget.setObjectName(u"centralWidget")
        self.mainLayout = QVBoxLayout(self.centralWidget)
        self.mainLayout.setSpacing(0)
        self.mainLayout.setObjectName(u"mainLayout")
        self.mainLayout.setContentsMargins(24, 22, 24, 20)
        self.headerBand = QWidget(self.centralWidget)
        self.headerBand.setObjectName(u"headerBand")
        self.headerLayout = QHBoxLayout(self.headerBand)
        self.headerLayout.setSpacing(16)
        self.headerLayout.setObjectName(u"headerLayout")
        self.headerLayout.setContentsMargins(0, 0, 0, 0)
        self.titleColumn = QVBoxLayout()
        self.titleColumn.setSpacing(0)
        self.titleColumn.setObjectName(u"titleColumn")
        self.titleRow = QHBoxLayout()
        self.titleRow.setSpacing(0)
        self.titleRow.setObjectName(u"titleRow")
        self.titleRowPreferredHeight = QSpacerItem(0, 100, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)

        self.titleRow.addItem(self.titleRowPreferredHeight)

        self.brandStack = QWidget(self.headerBand)
        self.brandStack.setObjectName(u"brandStack")
        self.brandLayout = QVBoxLayout(self.brandStack)
        self.brandLayout.setSpacing(0)
        self.brandLayout.setObjectName(u"brandLayout")
        self.brandLayout.setContentsMargins(0, 0, 0, 0)
        self.brandTitle = QLabel(self.brandStack)
        self.brandTitle.setObjectName(u"brandTitle")

        self.brandLayout.addWidget(self.brandTitle)

        self.brandSubtitle = QLabel(self.brandStack)
        self.brandSubtitle.setObjectName(u"brandSubtitle")

        self.brandLayout.addWidget(self.brandSubtitle)


        self.titleRow.addWidget(self.brandStack, 0, Qt.AlignmentFlag.AlignVCenter)


        self.titleColumn.addLayout(self.titleRow)

        self.titleGap = QSpacerItem(0, 12, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.titleColumn.addItem(self.titleGap)

        self.notificationBanner = NotificationBanner(self.headerBand)
        self.notificationBanner.setObjectName(u"notificationBanner")

        self.titleColumn.addWidget(self.notificationBanner)


        self.headerLayout.addLayout(self.titleColumn)

        self.labelArtwork = ArtworkLabel(self.headerBand)
        self.labelArtwork.setObjectName(u"labelArtwork")

        self.headerLayout.addWidget(self.labelArtwork)

        self.headerLayout.setStretch(0, 1)

        self.mainLayout.addWidget(self.headerBand)

        self.splitter = QSplitter(self.centralWidget)
        self.splitter.setObjectName(u"splitter")
        self.splitter.setOrientation(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(12)
        self.sourceSection = QWidget(self.splitter)
        self.sourceSection.setObjectName(u"sourceSection")
        self.sourceSectionLayout = QVBoxLayout(self.sourceSection)
        self.sourceSectionLayout.setObjectName(u"sourceSectionLayout")
        self.sourceSectionLayout.setContentsMargins(0, 0, 0, 0)
        self.filePanel = FilePanel(self.sourceSection)
        self.filePanel.setObjectName(u"filePanel")

        self.sourceSectionLayout.addWidget(self.filePanel)

        self.splitter.addWidget(self.sourceSection)
        self.pdfSection = QWidget(self.splitter)
        self.pdfSection.setObjectName(u"pdfSection")
        self.pdfSectionLayout = QVBoxLayout(self.pdfSection)
        self.pdfSectionLayout.setObjectName(u"pdfSectionLayout")
        self.pdfSectionLayout.setContentsMargins(0, 0, 0, 0)
        self.pdfViewer = PDFViewer(self.pdfSection)
        self.pdfViewer.setObjectName(u"pdfViewer")

        self.pdfSectionLayout.addWidget(self.pdfViewer)

        self.splitter.addWidget(self.pdfSection)
        self.labelSection = QWidget(self.splitter)
        self.labelSection.setObjectName(u"labelSection")
        self.labelSection.setMaximumSize(QSize(310, 16777215))
        self.labelSectionLayout = QVBoxLayout(self.labelSection)
        self.labelSectionLayout.setObjectName(u"labelSectionLayout")
        self.labelSectionLayout.setContentsMargins(0, 0, 0, 0)
        self.actionsPanel = ActionsPanel(self.labelSection)
        self.actionsPanel.setObjectName(u"actionsPanel")

        self.labelSectionLayout.addWidget(self.actionsPanel)

        self.splitter.addWidget(self.labelSection)

        self.mainLayout.addWidget(self.splitter)

        self.mainLayout.setStretch(1, 1)
        MainWindow.setCentralWidget(self.centralWidget)

        self.retranslateUi(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"few-pdf2label", None))
        self.brandTitle.setText(QCoreApplication.translate("MainWindow", u"few-pdf2label", None))
        self.brandSubtitle.setText(QCoreApplication.translate("MainWindow", u"4 \u00d7 6 inch label exporter", None))
    # retranslateUi

