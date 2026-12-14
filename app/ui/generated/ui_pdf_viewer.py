# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'pdf_viewer.ui'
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
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QButtonGroup, QGridLayout,
    QHBoxLayout, QPushButton, QSizePolicy, QSpinBox,
    QVBoxLayout, QWidget)
class Ui_PDFViewer(object):
    def setupUi(self, PDFViewer):
        if not PDFViewer.objectName():
            PDFViewer.setObjectName(u"PDFViewer")
        self.sourceLayout = QVBoxLayout(PDFViewer)
        self.sourceLayout.setSpacing(8)
        self.sourceLayout.setObjectName(u"sourceLayout")
        self.sourceLayout.setContentsMargins(0, 0, 0, 0)
        self.sourceHeader = QGridLayout()
        self.sourceHeader.setObjectName(u"sourceHeader")
        self.pagination = QHBoxLayout()
        self.pagination.setObjectName(u"pagination")
        self.previousButton = QPushButton(PDFViewer)
        self.previousButton.setObjectName(u"previousButton")
        self.previousButton.setProperty(u"compact", True)

        self.pagination.addWidget(self.previousButton)

        self.pageNumber = QSpinBox(PDFViewer)
        self.pageNumber.setObjectName(u"pageNumber")
        self.pageNumber.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pageNumber.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.pageNumber.setKeyboardTracking(False)
        self.pageNumber.setProperty(u"compact", True)

        self.pagination.addWidget(self.pageNumber)

        self.nextButton = QPushButton(PDFViewer)
        self.nextButton.setObjectName(u"nextButton")
        self.nextButton.setProperty(u"compact", True)

        self.pagination.addWidget(self.nextButton)


        self.sourceHeader.addLayout(self.pagination, 0, 0, 1, 1, Qt.AlignmentFlag.AlignLeft)

        self.rotationControls = QHBoxLayout()
        self.rotationControls.setObjectName(u"rotationControls")
        self.rotateSourceLeftButton = QPushButton(PDFViewer)
        self.rotateSourceLeftButton.setObjectName(u"rotateSourceLeftButton")
        self.rotateSourceLeftButton.setProperty(u"compact", True)

        self.rotationControls.addWidget(self.rotateSourceLeftButton)

        self.rotateSourceRightButton = QPushButton(PDFViewer)
        self.rotateSourceRightButton.setObjectName(u"rotateSourceRightButton")
        self.rotateSourceRightButton.setProperty(u"compact", True)

        self.rotationControls.addWidget(self.rotateSourceRightButton)


        self.sourceHeader.addLayout(self.rotationControls, 0, 1, 1, 1, Qt.AlignmentFlag.AlignLeft)

        self.navigationControls = QHBoxLayout()
        self.navigationControls.setObjectName(u"navigationControls")
        self.cursorButton = QPushButton(PDFViewer)
        self.pointerModeGroup = QButtonGroup(PDFViewer)
        self.pointerModeGroup.setObjectName(u"pointerModeGroup")
        self.pointerModeGroup.addButton(self.cursorButton)
        self.cursorButton.setObjectName(u"cursorButton")
        self.cursorButton.setProperty(u"compact", True)
        self.cursorButton.setCheckable(True)
        self.cursorButton.setChecked(True)

        self.navigationControls.addWidget(self.cursorButton)

        self.handButton = QPushButton(PDFViewer)
        self.pointerModeGroup.addButton(self.handButton)
        self.handButton.setObjectName(u"handButton")
        self.handButton.setProperty(u"compact", True)
        self.handButton.setCheckable(True)

        self.navigationControls.addWidget(self.handButton)

        self.zoomOutButton = QPushButton(PDFViewer)
        self.zoomOutButton.setObjectName(u"zoomOutButton")
        self.zoomOutButton.setProperty(u"compact", True)

        self.navigationControls.addWidget(self.zoomOutButton)

        self.zoomInButton = QPushButton(PDFViewer)
        self.zoomInButton.setObjectName(u"zoomInButton")
        self.zoomInButton.setProperty(u"compact", True)

        self.navigationControls.addWidget(self.zoomInButton)

        self.zoomPercentButton = QPushButton(PDFViewer)
        self.zoomPercentButton.setObjectName(u"zoomPercentButton")
        self.zoomPercentButton.setProperty(u"compact", True)

        self.navigationControls.addWidget(self.zoomPercentButton)

        self.fitButton = QPushButton(PDFViewer)
        self.fitButton.setObjectName(u"fitButton")
        self.fitButton.setProperty(u"compact", True)

        self.navigationControls.addWidget(self.fitButton)


        self.sourceHeader.addLayout(self.navigationControls, 0, 3, 1, 1, Qt.AlignmentFlag.AlignRight)

        self.sourceHeader.setColumnStretch(2, 1)

        self.sourceLayout.addLayout(self.sourceHeader)


        self.retranslateUi(PDFViewer)
    # setupUi

    def retranslateUi(self, PDFViewer):
        self.previousButton.setText(QCoreApplication.translate("PDFViewer", u"\u2039", None))
#if QT_CONFIG(tooltip)
        self.previousButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Previous page", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.previousButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Previous page", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(accessibility)
        self.pageNumber.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Page number", None))
#endif // QT_CONFIG(accessibility)
        self.nextButton.setText(QCoreApplication.translate("PDFViewer", u"\u203a", None))
#if QT_CONFIG(tooltip)
        self.nextButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Next page", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.nextButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Next page", None))
#endif // QT_CONFIG(accessibility)
        self.rotateSourceLeftButton.setText(QCoreApplication.translate("PDFViewer", u"Left", None))
#if QT_CONFIG(tooltip)
        self.rotateSourceLeftButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Rotate source page left", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.rotateSourceLeftButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Rotate source page left", None))
#endif // QT_CONFIG(accessibility)
        self.rotateSourceRightButton.setText(QCoreApplication.translate("PDFViewer", u"Right", None))
#if QT_CONFIG(tooltip)
        self.rotateSourceRightButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Rotate source page right", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.rotateSourceRightButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Rotate source page right", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.cursorButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Pointer: select, move or resize a crop", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.cursorButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Pointer: select, move or resize a crop", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.handButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Pan the source PDF", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.handButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Pan the source PDF", None))
#endif // QT_CONFIG(accessibility)
        self.zoomOutButton.setText(QCoreApplication.translate("PDFViewer", u"\u2212", None))
#if QT_CONFIG(tooltip)
        self.zoomOutButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Zoom out", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.zoomOutButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Zoom out", None))
#endif // QT_CONFIG(accessibility)
        self.zoomInButton.setText(QCoreApplication.translate("PDFViewer", u"+", None))
#if QT_CONFIG(tooltip)
        self.zoomInButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Zoom in", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.zoomInButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Zoom in", None))
#endif // QT_CONFIG(accessibility)
        self.zoomPercentButton.setText(QCoreApplication.translate("PDFViewer", u"100%", None))
#if QT_CONFIG(tooltip)
        self.zoomPercentButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Actual size (100%)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.zoomPercentButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Actual size (100%)", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.fitButton.setToolTip(QCoreApplication.translate("PDFViewer", u"Fit page to view", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.fitButton.setAccessibleName(QCoreApplication.translate("PDFViewer", u"Fit page to view", None))
#endif // QT_CONFIG(accessibility)
        pass
    # retranslateUi

