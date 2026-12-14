# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'settings_dialog.ui'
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
from PySide6.QtWidgets import (QAbstractButton, QApplication, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFormLayout, QLabel, QSizePolicy,
    QVBoxLayout, QWidget)
class Ui_SettingsDialog(object):
    def setupUi(self, SettingsDialog):
        if not SettingsDialog.objectName():
            SettingsDialog.setObjectName(u"SettingsDialog")
        SettingsDialog.setModal(True)
        self.dialogLayout = QVBoxLayout(SettingsDialog)
        self.dialogLayout.setObjectName(u"dialogLayout")
        self.guideDescription = QLabel(SettingsDialog)
        self.guideDescription.setObjectName(u"guideDescription")
        self.guideDescription.setWordWrap(True)

        self.dialogLayout.addWidget(self.guideDescription)

        self.marginForm = QFormLayout()
        self.marginForm.setObjectName(u"marginForm")
        self.topMarginLabel = QLabel(SettingsDialog)
        self.topMarginLabel.setObjectName(u"topMarginLabel")

        self.marginForm.setWidget(0, QFormLayout.ItemRole.LabelRole, self.topMarginLabel)

        self.topMargin = QDoubleSpinBox(SettingsDialog)
        self.topMargin.setObjectName(u"topMargin")
        self.topMargin.setDecimals(1)
        self.topMargin.setMaximum(152.400000000000006)
        self.topMargin.setSingleStep(0.100000000000000)

        self.marginForm.setWidget(0, QFormLayout.ItemRole.FieldRole, self.topMargin)

        self.bottomMarginLabel = QLabel(SettingsDialog)
        self.bottomMarginLabel.setObjectName(u"bottomMarginLabel")

        self.marginForm.setWidget(1, QFormLayout.ItemRole.LabelRole, self.bottomMarginLabel)

        self.bottomMargin = QDoubleSpinBox(SettingsDialog)
        self.bottomMargin.setObjectName(u"bottomMargin")
        self.bottomMargin.setDecimals(1)
        self.bottomMargin.setMaximum(152.400000000000006)
        self.bottomMargin.setSingleStep(0.100000000000000)

        self.marginForm.setWidget(1, QFormLayout.ItemRole.FieldRole, self.bottomMargin)

        self.leftMarginLabel = QLabel(SettingsDialog)
        self.leftMarginLabel.setObjectName(u"leftMarginLabel")

        self.marginForm.setWidget(2, QFormLayout.ItemRole.LabelRole, self.leftMarginLabel)

        self.leftMargin = QDoubleSpinBox(SettingsDialog)
        self.leftMargin.setObjectName(u"leftMargin")
        self.leftMargin.setDecimals(1)
        self.leftMargin.setMaximum(101.599999999999994)
        self.leftMargin.setSingleStep(0.100000000000000)

        self.marginForm.setWidget(2, QFormLayout.ItemRole.FieldRole, self.leftMargin)

        self.rightMarginLabel = QLabel(SettingsDialog)
        self.rightMarginLabel.setObjectName(u"rightMarginLabel")

        self.marginForm.setWidget(3, QFormLayout.ItemRole.LabelRole, self.rightMarginLabel)

        self.rightMargin = QDoubleSpinBox(SettingsDialog)
        self.rightMargin.setObjectName(u"rightMargin")
        self.rightMargin.setDecimals(1)
        self.rightMargin.setMaximum(101.599999999999994)
        self.rightMargin.setSingleStep(0.100000000000000)

        self.marginForm.setWidget(3, QFormLayout.ItemRole.FieldRole, self.rightMargin)


        self.dialogLayout.addLayout(self.marginForm)

        self.buttonBox = QDialogButtonBox(SettingsDialog)
        self.buttonBox.setObjectName(u"buttonBox")
        self.buttonBox.setStandardButtons(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.RestoreDefaults)

        self.dialogLayout.addWidget(self.buttonBox)

#if QT_CONFIG(shortcut)
        self.topMarginLabel.setBuddy(self.topMargin)
        self.bottomMarginLabel.setBuddy(self.bottomMargin)
        self.leftMarginLabel.setBuddy(self.leftMargin)
        self.rightMarginLabel.setBuddy(self.rightMargin)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(SettingsDialog)
    # setupUi

    def retranslateUi(self, SettingsDialog):
        SettingsDialog.setWindowTitle(QCoreApplication.translate("SettingsDialog", u"Settings", None))
        self.guideDescription.setText(QCoreApplication.translate("SettingsDialog", u"Optional print-safety guides appear in the Label Preview only. They do not indicate printer limits or change the exported PDF.", None))
        self.topMarginLabel.setText(QCoreApplication.translate("SettingsDialog", u"&Top", None))
        self.topMargin.setSuffix(QCoreApplication.translate("SettingsDialog", u" mm", None))
        self.bottomMarginLabel.setText(QCoreApplication.translate("SettingsDialog", u"&Bottom", None))
        self.bottomMargin.setSuffix(QCoreApplication.translate("SettingsDialog", u" mm", None))
        self.leftMarginLabel.setText(QCoreApplication.translate("SettingsDialog", u"&Left", None))
        self.leftMargin.setSuffix(QCoreApplication.translate("SettingsDialog", u" mm", None))
        self.rightMarginLabel.setText(QCoreApplication.translate("SettingsDialog", u"&Right", None))
        self.rightMargin.setSuffix(QCoreApplication.translate("SettingsDialog", u" mm", None))
    # retranslateUi

