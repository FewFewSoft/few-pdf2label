# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'actions_panel.ui'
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
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout,
    QLabel, QPushButton, QSizePolicy, QVBoxLayout,
    QWidget)

from app.widgets.label_preview import LabelPreview
class Ui_ActionsPanel(object):
    def setupUi(self, actionsPanel):
        if not actionsPanel.objectName():
            actionsPanel.setObjectName(u"actionsPanel")
        self.actionsLayout = QVBoxLayout(actionsPanel)
        self.actionsLayout.setSpacing(8)
        self.actionsLayout.setObjectName(u"actionsLayout")
        self.actionsLayout.setContentsMargins(0, 0, 0, 19)
        self.controlsLayout = QVBoxLayout()
        self.controlsLayout.setSpacing(8)
        self.controlsLayout.setObjectName(u"controlsLayout")
        self.controlsLayout.setContentsMargins(16, 0, 16, 0)
        self.selectionLayout = QVBoxLayout()
        self.selectionLayout.setObjectName(u"selectionLayout")
        self.selectionTitle = QLabel(actionsPanel)
        self.selectionTitle.setObjectName(u"selectionTitle")

        self.selectionLayout.addWidget(self.selectionTitle)

        self.selectionButtons = QHBoxLayout()
        self.selectionButtons.setObjectName(u"selectionButtons")
        self.autoButton = QPushButton(actionsPanel)
        self.selectionGroup = QButtonGroup(actionsPanel)
        self.selectionGroup.setObjectName(u"selectionGroup")
        self.selectionGroup.addButton(self.autoButton)
        self.autoButton.setObjectName(u"autoButton")
        self.autoButton.setCheckable(True)
        self.autoButton.setProperty(u"compact", True)

        self.selectionButtons.addWidget(self.autoButton)

        self.manualButton = QPushButton(actionsPanel)
        self.selectionGroup.addButton(self.manualButton)
        self.manualButton.setObjectName(u"manualButton")
        self.manualButton.setCheckable(True)
        self.manualButton.setProperty(u"compact", True)

        self.selectionButtons.addWidget(self.manualButton)

        self.clearButton = QPushButton(actionsPanel)
        self.clearButton.setObjectName(u"clearButton")
        self.clearButton.setProperty(u"compact", True)

        self.selectionButtons.addWidget(self.clearButton)


        self.selectionLayout.addLayout(self.selectionButtons)


        self.controlsLayout.addLayout(self.selectionLayout)

        self.rotationLayout = QVBoxLayout()
        self.rotationLayout.setObjectName(u"rotationLayout")
        self.rotationTitle = QLabel(actionsPanel)
        self.rotationTitle.setObjectName(u"rotationTitle")

        self.rotationLayout.addWidget(self.rotationTitle)

        self.rotationButtons = QHBoxLayout()
        self.rotationButtons.setObjectName(u"rotationButtons")
        self.rotateLeftButton = QPushButton(actionsPanel)
        self.rotateLeftButton.setObjectName(u"rotateLeftButton")
        self.rotateLeftButton.setProperty(u"compact", True)

        self.rotationButtons.addWidget(self.rotateLeftButton)

        self.rotateRightButton = QPushButton(actionsPanel)
        self.rotateRightButton.setObjectName(u"rotateRightButton")
        self.rotateRightButton.setProperty(u"compact", True)

        self.rotationButtons.addWidget(self.rotateRightButton)


        self.rotationLayout.addLayout(self.rotationButtons)


        self.controlsLayout.addLayout(self.rotationLayout)

        self.previewHeader = QHBoxLayout()
        self.previewHeader.setSpacing(4)
        self.previewHeader.setObjectName(u"previewHeader")
        self.previewTitle = QLabel(actionsPanel)
        self.previewTitle.setObjectName(u"previewTitle")

        self.previewHeader.addWidget(self.previewTitle)

        self.previewZoomOutButton = QPushButton(actionsPanel)
        self.previewZoomOutButton.setObjectName(u"previewZoomOutButton")
        self.previewZoomOutButton.setEnabled(False)
        self.previewZoomOutButton.setProperty(u"compact", True)

        self.previewHeader.addWidget(self.previewZoomOutButton)

        self.previewZoomInButton = QPushButton(actionsPanel)
        self.previewZoomInButton.setObjectName(u"previewZoomInButton")
        self.previewZoomInButton.setEnabled(False)
        self.previewZoomInButton.setProperty(u"compact", True)

        self.previewHeader.addWidget(self.previewZoomInButton)

        self.previewActualButton = QPushButton(actionsPanel)
        self.previewActualButton.setObjectName(u"previewActualButton")
        self.previewActualButton.setEnabled(False)
        self.previewActualButton.setProperty(u"compact", True)

        self.previewHeader.addWidget(self.previewActualButton)

        self.previewFitButton = QPushButton(actionsPanel)
        self.previewFitButton.setObjectName(u"previewFitButton")
        self.previewFitButton.setEnabled(False)
        self.previewFitButton.setProperty(u"compact", True)

        self.previewHeader.addWidget(self.previewFitButton)

        self.previewHeader.setStretch(0, 1)

        self.controlsLayout.addLayout(self.previewHeader)

        self.labelPreview = LabelPreview(actionsPanel)
        self.labelPreview.setObjectName(u"labelPreview")

        self.controlsLayout.addWidget(self.labelPreview)

        self.accentButton = QPushButton(actionsPanel)
        self.accentButton.setObjectName(u"accentButton")

        self.controlsLayout.addWidget(self.accentButton)

        self.controlsLayout.setStretch(3, 1)

        self.actionsLayout.addLayout(self.controlsLayout)


        self.retranslateUi(actionsPanel)
    # setupUi

    def retranslateUi(self, actionsPanel):
        self.selectionTitle.setText(QCoreApplication.translate("ActionsPanel", u"Selection", None))
        self.autoButton.setText(QCoreApplication.translate("ActionsPanel", u"Auto", None))
        self.manualButton.setText(QCoreApplication.translate("ActionsPanel", u"Manual", None))
        self.clearButton.setText(QCoreApplication.translate("ActionsPanel", u"Clear", None))
#if QT_CONFIG(tooltip)
        self.clearButton.setToolTip(QCoreApplication.translate("ActionsPanel", u"Clear selection", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.clearButton.setAccessibleName(QCoreApplication.translate("ActionsPanel", u"Clear selection", None))
#endif // QT_CONFIG(accessibility)
        self.rotationTitle.setText(QCoreApplication.translate("ActionsPanel", u"Rotate", None))
        self.rotateLeftButton.setText(QCoreApplication.translate("ActionsPanel", u"Left", None))
        self.rotateRightButton.setText(QCoreApplication.translate("ActionsPanel", u"Right", None))
        self.previewTitle.setText(QCoreApplication.translate("ActionsPanel", u"Preview", None))
        self.previewZoomOutButton.setText(QCoreApplication.translate("ActionsPanel", u"\u2212", None))
#if QT_CONFIG(accessibility)
        self.previewZoomOutButton.setAccessibleName(QCoreApplication.translate("ActionsPanel", u"Zoom out", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.previewZoomOutButton.setToolTip(QCoreApplication.translate("ActionsPanel", u"Zoom out", None))
#endif // QT_CONFIG(tooltip)
        self.previewZoomInButton.setText(QCoreApplication.translate("ActionsPanel", u"+", None))
#if QT_CONFIG(accessibility)
        self.previewZoomInButton.setAccessibleName(QCoreApplication.translate("ActionsPanel", u"Zoom in", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.previewZoomInButton.setToolTip(QCoreApplication.translate("ActionsPanel", u"Zoom in", None))
#endif // QT_CONFIG(tooltip)
        self.previewActualButton.setText(QCoreApplication.translate("ActionsPanel", u"100%", None))
#if QT_CONFIG(accessibility)
        self.previewActualButton.setAccessibleName(QCoreApplication.translate("ActionsPanel", u"Reset to approximate physical print size (100%)", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.previewActualButton.setToolTip(QCoreApplication.translate("ActionsPanel", u"Reset to approximate physical print size (100%)", None))
#endif // QT_CONFIG(tooltip)
        self.previewFitButton.setText("")
#if QT_CONFIG(accessibility)
        self.previewFitButton.setAccessibleName(QCoreApplication.translate("ActionsPanel", u"Fit the whole label in the preview", None))
#endif // QT_CONFIG(accessibility)
#if QT_CONFIG(tooltip)
        self.previewFitButton.setToolTip(QCoreApplication.translate("ActionsPanel", u"Fit the whole label in the preview", None))
#endif // QT_CONFIG(tooltip)
        self.accentButton.setText(QCoreApplication.translate("ActionsPanel", u"Export PDF", None))
        pass
    # retranslateUi

