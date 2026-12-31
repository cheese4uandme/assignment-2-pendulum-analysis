import math

from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPainter, QPen, QColor
from PyQt6.QtWidgets import QApplication, QWidget


class PendulumWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.angle = 0
        self.setMinimumSize(300, 300)

    def set_angle(self, angle):
        self.angle = angle
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pivot = QPointF(self.width() / 2, self.height() / 2)
        length = min(self.width(), self.height()) * 0.4
        radians = math.radians(self.angle)
        bob = QPointF(pivot.x() + length * math.sin(radians),
                      pivot.y() + length * math.cos(radians))

        painter.setPen(QPen(QColor("blue"), 4))
        painter.drawLine(pivot, bob)
        painter.setBrush(QColor("blue"))
        painter.drawEllipse(bob, 15, 15)


if __name__ == "__main__":
    app = QApplication([])
    widget = PendulumWidget()
    widget.set_angle(45)
    widget.show()
    app.exec()
    