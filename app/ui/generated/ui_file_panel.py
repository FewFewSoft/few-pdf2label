# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'file_panel.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QListWidgetItem, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

from app.widgets.pdf_drop_list import PdfDropList
class Ui_FilePanel(object):
    def setupUi(self, FilePanel):
        if not FilePanel.objectName():
            FilePanel.setObjectName(u"FilePanel")
        FilePanel.setMinimumSize(QSize(255, 0))
        self.fileLayout = QVBoxLayout(FilePanel)
        self.fileLayout.setSpacing(8)
        self.fileLayout.setObjectName(u"fileLayout")
        self.fileLayout.setContentsMargins(0, 0, 0, 0)
        self.fileList = PdfDropList(FilePanel)
        self.fileList.setObjectName(u"fileList")
        self.fileList.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.fileList.setTextElideMode(Qt.TextElideMode.ElideRight)

        self.fileLayout.addWidget(self.fileList)

        self.fileButtons = QHBoxLayout()
        self.fileButtons.setObjectName(u"fileButtons")
        self.accentButton = QPushButton(FilePanel)
        self.accentButton.setObjectName(u"accentButton")
        self.accentButton.setProperty(u"compact", True)

        self.fileButtons.addWidget(self.accentButton)

        self.removeButton = QPushButton(FilePanel)
        self.removeButton.setObjectName(u"removeButton")
        self.removeButton.setProperty(u"compact", True)
        self.removeButton.setEnabled(False)

        self.fileButtons.addWidget(self.removeButton)

        self.headerStretch = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.fileButtons.addItem(self.headerStretch)

        self.settingsButton = QPushButton(FilePanel)
        self.settingsButton.setObjectName(u"settingsButton")
        self.settingsButton.setProperty(u"compact", True)

        self.fileButtons.addWidget(self.settingsButton)


        self.fileLayout.addLayout(self.fileButtons)

        self.fileLayout.setStretch(0, 1)

        self.retranslateUi(FilePanel)
    # setupUi

    def retranslateUi(self, FilePanel):
#if QT_CONFIG(tooltip)
        self.accentButton.setToolTip(QCoreApplication.translate("FilePanel", u"Add PDFs", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.accentButton.setAccessibleName(QCoreApplication.translate("FilePanel", u"Add PDFs", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.removeButton.setToolTip(QCoreApplication.translate("FilePanel", u"Remove selected PDF", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.removeButton.setAccessibleName(QCoreApplication.translate("FilePanel", u"Remove selected PDF", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.settingsButton.setToolTip(QCoreApplication.translate("FilePanel", u"Settings", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.settingsButton.setAccessibleName(QCoreApplication.translate("FilePanel", u"Settings", None))
#endif // QT_CONFIG(accessibility)
        pass
    # retranslateUi

