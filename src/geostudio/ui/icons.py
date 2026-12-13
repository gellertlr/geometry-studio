"""Small line icons drawn in code, so there are no image files to ship and they stay sharp."""

import math
from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

from geostudio.ui.theme import current

SIZE = 48  # drawn on a 24-unit grid at twice the size, then scaled down by the toolbar


def _new(p: QPainterPath) -> None:
    p.moveTo(6, 3)
    p.lineTo(14, 3)
    p.lineTo(19, 8)
    p.lineTo(19, 21)
    p.lineTo(6, 21)
    p.closeSubpath()
    p.moveTo(14, 3)
    p.lineTo(14, 8)
    p.lineTo(19, 8)


def _open(p: QPainterPath) -> None:
    p.moveTo(3, 19)
    p.lineTo(3, 6)
    p.lineTo(9, 6)
    p.lineTo(11, 8)
    p.lineTo(19, 8)
    p.lineTo(19, 11)
    p.moveTo(3, 19)
    p.lineTo(6, 11)
    p.lineTo(22, 11)
    p.lineTo(19, 19)
    p.closeSubpath()


def _save(p: QPainterPath) -> None:
    p.addRoundedRect(QRectF(4, 4, 16, 16), 2, 2)
    p.addRect(QRectF(8, 4, 8, 5))
    p.addRect(QRectF(8, 13, 8, 7))


def _undo(p: QPainterPath) -> None:
    p.moveTo(9, 7)
    p.lineTo(4, 11)
    p.lineTo(9, 15)
    p.moveTo(4, 11)
    p.lineTo(14, 11)
    p.cubicTo(19, 11, 20, 18, 14, 18)
    p.lineTo(10, 18)


def _redo(p: QPainterPath) -> None:
    p.moveTo(15, 7)
    p.lineTo(20, 11)
    p.lineTo(15, 15)
    p.moveTo(20, 11)
    p.lineTo(10, 11)
    p.cubicTo(5, 11, 4, 18, 10, 18)
    p.lineTo(14, 18)


def _copy(p: QPainterPath) -> None:
    p.addRoundedRect(QRectF(8, 8, 12, 12), 2, 2)
    p.moveTo(16, 8)
    p.lineTo(16, 5)
    p.lineTo(5, 5)
    p.lineTo(5, 16)
    p.lineTo(8, 16)


def _export(p: QPainterPath) -> None:
    p.moveTo(4, 14)
    p.lineTo(4, 20)
    p.lineTo(20, 20)
    p.lineTo(20, 14)
    p.moveTo(12, 15)
    p.lineTo(12, 4)
    p.moveTo(7, 9)
    p.lineTo(12, 4)
    p.lineTo(17, 9)


def _trash(p: QPainterPath) -> None:
    p.moveTo(4, 7)
    p.lineTo(20, 7)
    p.moveTo(9, 7)
    p.lineTo(9, 4)
    p.lineTo(15, 4)
    p.lineTo(15, 7)
    p.moveTo(6, 7)
    p.lineTo(7, 20)
    p.lineTo(17, 20)
    p.lineTo(18, 7)
    p.moveTo(10, 11)
    p.lineTo(10, 16)
    p.moveTo(14, 11)
    p.lineTo(14, 16)


def _duplicate(p: QPainterPath) -> None:
    p.addRoundedRect(QRectF(9, 9, 11, 11), 2, 2)
    p.addRoundedRect(QRectF(4, 4, 11, 11), 2, 2)


def _flip(p: QPainterPath) -> None:
    p.moveTo(12, 3)
    p.lineTo(12, 21)
    p.moveTo(9, 7)
    p.lineTo(3, 18)
    p.lineTo(9, 18)
    p.closeSubpath()
    p.moveTo(15, 7)
    p.lineTo(21, 18)
    p.lineTo(15, 18)
    p.closeSubpath()


def _rotate(p: QPainterPath) -> None:
    p.arcMoveTo(QRectF(4, 4, 16, 16), 60)
    p.arcTo(QRectF(4, 4, 16, 16), 60, 270)
    p.moveTo(17, 2)
    p.lineTo(17, 7)
    p.lineTo(12, 7)


def _protractor(p: QPainterPath) -> None:
    p.moveTo(2.5, 18)
    p.lineTo(21.5, 18)
    p.arcMoveTo(QRectF(2.5, 6.5, 19, 23), 0)
    p.moveTo(21.5, 18)
    p.arcTo(QRectF(2.5, 6.5, 19, 23), 0, 180)
    p.moveTo(12, 18)
    p.lineTo(12, 15)
    p.moveTo(12, 18)
    p.lineTo(6.5, 11.8)
    p.moveTo(12, 18)
    p.lineTo(17.5, 11.8)


def _gear(p: QPainterPath) -> None:
    p.addEllipse(QPointF(12, 12), 3.2, 3.2)
    for turn in range(8):
        p.moveTo(QPointF(12, 12) + _spoke(turn, 6.5))
        p.lineTo(QPointF(12, 12) + _spoke(turn, 9))


def _spoke(turn: int, length: float) -> QPointF:
    angle = turn * math.pi / 4
    return QPointF(math.cos(angle) * length, math.sin(angle) * length)


def _help(p: QPainterPath) -> None:
    p.addEllipse(QPointF(12, 12), 9, 9)
    p.moveTo(9.5, 9.5)
    p.cubicTo(9.5, 5.5, 15, 5.5, 14.8, 9.4)
    p.cubicTo(14.7, 11.5, 12, 11.5, 12, 14)
    p.moveTo(12, 17)
    p.lineTo(12, 17.2)


_DRAWINGS: dict[str, Callable[[QPainterPath], None]] = {
    "new": _new,
    "open": _open,
    "save": _save,
    "undo": _undo,
    "redo": _redo,
    "copy": _copy,
    "export": _export,
    "trash": _trash,
    "duplicate": _duplicate,
    "flip": _flip,
    "rotate": _rotate,
    "protractor": _protractor,
    "settings": _gear,
    "help": _help,
}


# Which accent colour each icon is drawn in; anything not listed uses the text colour.
TONES = {
    "new": "teal",
    "open": "teal",
    "save": "teal",
    "undo": "violet",
    "redo": "violet",
    "copy": "amber",
    "export": "amber",
    "duplicate": "teal",
    "flip": "violet",
    "rotate": "violet",
    "trash": "rose",
    "protractor": "green",
    "settings": "green",
    "help": "green",
}


def icon(name: str, colour: str = "", disabled: str = "") -> QIcon:
    """The named icon, drawn as an outline in the theme's text colour (greyed when disabled)."""
    colour = colour or current().tone(TONES.get(name, ""))
    disabled = disabled or current().disabled
    result = QIcon()
    for mode, shade in ((QIcon.Mode.Normal, colour), (QIcon.Mode.Disabled, disabled)):
        pixmap = QPixmap(SIZE, SIZE)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(SIZE / 24, SIZE / 24)
        pen = QPen(QColor(shade), 1.7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        _DRAWINGS[name](path)
        painter.drawPath(path)
        painter.end()
        result.addPixmap(pixmap, mode)
    return result
