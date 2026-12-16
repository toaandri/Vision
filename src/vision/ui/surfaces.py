from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter
from PySide6.QtWidgets import (
    QFrame,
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


def panel(widget, name="panel"):
    widget.setObjectName(name)
    return widget


class WorkspaceBackground(QWidget):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#eef1f3"))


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
