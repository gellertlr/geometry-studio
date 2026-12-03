"""The application icon, drawn in code so there is no image file to keep in step."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap

BACKGROUND = "#46809f"
PAPER = "#ffffff"


def icon_image(size: int) -> QImage:
    """A rounded teal square with a white triangle, its angle arc and a right-angle mark."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 100, size / 100)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(BACKGROUND))
    painter.drawRoundedRect(QRectF(4, 4, 92, 92), 20, 20)

    pen = QPen(QColor(PAPER), 6.5)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    triangle = QPainterPath()
    triangle.moveTo(QPointF(24, 72))
    triangle.lineTo(QPointF(76, 72))
    triangle.lineTo(QPointF(24, 26))
    triangle.closeSubpath()
    painter.drawPath(triangle)

    thin = QPen(QColor(PAPER), 4.5)
    thin.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(thin)
    painter.drawArc(QRectF(76 - 20, 72 - 20, 40, 40), 138 * 16, 42 * 16)  # angle at the right
    corner = QPainterPath()
    corner.moveTo(QPointF(24, 60))
    corner.lineTo(QPointF(36, 60))
    corner.lineTo(QPointF(36, 72))
    painter.drawPath(corner)
    painter.end()
    return image


def app_icon() -> QIcon:
    """The icon at the sizes desktops ask for."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(QPixmap.fromImage(icon_image(size)))
    return icon
