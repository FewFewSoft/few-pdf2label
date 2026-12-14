# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'notification_banner.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QWidget)
class Ui_NotificationBanner(object):
    def setupUi(self, notificationBanner):
        if not notificationBanner.objectName():
            notificationBanner.setObjectName(u"notificationBanner")
        self.bannerLayout = QHBoxLayout(notificationBanner)
        self.bannerLayout.setObjectName(u"bannerLayout")
        self.message = QLabel(notificationBanner)
        self.message.setObjectName(u"message")
        self.message.setTextFormat(Qt.TextFormat.RichText)
        self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.message.setWordWrap(True)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.message.sizePolicy().hasHeightForWidth())
        self.message.setSizePolicy(sizePolicy)

        self.bannerLayout.addWidget(self.message)

        self.closeButton = QPushButton(notificationBanner)
        self.closeButton.setObjectName(u"closeButton")
        self.closeButton.setProperty(u"compact", True)

        self.bannerLayout.addWidget(self.closeButton, 0, Qt.AlignmentFlag.AlignTop)

        self.bannerLayout.setStretch(0, 1)

        self.retranslateUi(notificationBanner)
    # setupUi

    def retranslateUi(self, notificationBanner):
        self.closeButton.setText(QCoreApplication.translate("NotificationBanner", u"\u00d7", None))
#if QT_CONFIG(tooltip)
        self.closeButton.setToolTip(QCoreApplication.translate("NotificationBanner", u"Dismiss notification", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.closeButton.setAccessibleName(QCoreApplication.translate("NotificationBanner", u"Dismiss notification", None))
#endif // QT_CONFIG(accessibility)
        pass
    # retranslateUi

