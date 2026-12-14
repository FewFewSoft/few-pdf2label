# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'pdf_drop_hint.ui'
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
from PySide6.QtWidgets import (QApplication, QLabel, QSizePolicy, QVBoxLayout,
    QWidget)
class Ui_PdfDropHint(object):
    def setupUi(self, pdfDropHint):
        if not pdfDropHint.objectName():
            pdfDropHint.setObjectName(u"pdfDropHint")
        self.hintLayout = QVBoxLayout(pdfDropHint)
        self.hintLayout.setSpacing(8)
        self.hintLayout.setObjectName(u"hintLayout")
        self.hintLayout.setContentsMargins(12, 16, 12, 16)
        self.fileIcon = QLabel(pdfDropHint)
        self.fileIcon.setObjectName(u"fileIcon")
        self.fileIcon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.hintLayout.addWidget(self.fileIcon)

        self.hintHeading = QLabel(pdfDropHint)
        self.hintHeading.setObjectName(u"hintHeading")
        self.hintHeading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hintHeading.setWordWrap(True)

        self.hintLayout.addWidget(self.hintHeading)


        self.retranslateUi(pdfDropHint)
    # setupUi

    def retranslateUi(self, pdfDropHint):
        self.hintHeading.setText(QCoreApplication.translate("PdfDropHint", u"Drag and drop PDFs here or click + below.", None))
        pass
    # retranslateUi

