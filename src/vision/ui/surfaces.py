from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QLabel,
    QPushButton,
    QSizePolicy,
    QWidget,
)


def icon(name):
    return QIcon(str(Path(__file__).parent / "assets" / f"{name}.svg"))


def polish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def property_value(widget, name, value):
    if widget.property(name) != value:
        widget.setProperty(name, value)
        polish(widget)


def text_value(widget, text):
    if widget.text() != text:
        widget.setText(text)


class NavigationButton(QPushButton):
    def focusInEvent(self, event):
        property_value(
            self,
            "keyboardFocus",
            event.reason()
            in (
                Qt.FocusReason.TabFocusReason,
                Qt.FocusReason.BacktabFocusReason,
                Qt.FocusReason.ShortcutFocusReason,
            ),
        )
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        property_value(self, "keyboardFocus", False)
        super().focusOutEvent(event)


def glass(widget, name="glass"):
    widget.setObjectName(name)
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(28)
    shadow.setOffset(0, 7)
    shadow.setColor(QColor(25, 61, 78, 22))
    widget.setGraphicsEffect(shadow)
    return widget


class GlassBackground(QWidget):
    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor("#e8f3f3"))
        gradient.setColorAt(1, QColor("#edf0f7"))
        painter.fillRect(self.rect(), gradient)
        for x, y, radius, color in [
            (self.width() * 0.68, 80, 440, QColor(132, 204, 214, 72)),
            (self.width() * 0.38, self.height() * 0.95, 410, QColor(133, 166, 208, 46)),
        ]:
            halo = QRadialGradient(x, y, radius)
            halo.setColorAt(0, color)
            halo.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillRect(self.rect(), halo)


class ElidedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)
        self.setToolTip(text)

    def setText(self, text):
        super().setText(text)
        self.setToolTip(text)

    def minimumSizeHint(self):
        return QSize(0, super().minimumSizeHint().height())

    def sizeHint(self):
        size = super().sizeHint()
        size.setWidth(min(240, size.width()))
        return size

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().color(self.foregroundRole()))
        text = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideMiddle, self.width()
        )
        painter.drawText(self.rect(), self.alignment(), text)


def divider():
    line = QFrame()
    line.setObjectName("divider")
    line.setFrameShape(QFrame.Shape.VLine)
    return line
