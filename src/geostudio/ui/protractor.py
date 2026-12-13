"""A protractor laid over the canvas, for showing a class how to measure an angle.

It is a teaching tool, not a shape: it is never part of the diagram, is not saved and is
never exported. It lives in model millimetres, so it zooms with the diagram and its scale is
true to a real protractor (radius 50 mm).

Local frame: the centre mark is the origin and the baseline runs along +x. The half disc lies
on the +y side (the -y side when the protractor is flipped). The outer scale reads 0° on the
right and 180° on the left; the inner scale reads the other way round, like a real one.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen

from geostudio.model.geometry import Point, distance, heading

RADIUS = 50.0  # mm, the outer edge of the scale
STRIP = 6.0  # mm, the margin below the baseline
OVERHANG = 4.0  # mm, how far the strip sticks out past the scale on each side
HANDLE_AT = RADIUS + OVERHANG + 5.0  # mm from the centre along the baseline
HANDLE_RADIUS = 5.0  # pixels


@dataclass
class Protractor:
    """Where the protractor lies. All of it is session state; nothing is written to a file."""

    centre: Point = Point(0.0, 0.0)
    rotation: float = 0.0  # degrees, anticlockwise: direction of the baseline
    flipped: bool = False  # half disc below the baseline instead of above it

    # Geometry ------------------------------------------------------------------------

    @property
    def side(self) -> float:
        """+1 when the half disc is on the +y side of the baseline, -1 when flipped."""
        return -1.0 if self.flipped else 1.0

    def to_local(self, point: Point) -> Point:
        """A model point in the protractor's own frame (baseline along +x, disc on +y)."""
        offset = point - self.centre
        turn = math.radians(-self.rotation)
        x = offset.x * math.cos(turn) - offset.y * math.sin(turn)
        y = offset.x * math.sin(turn) + offset.y * math.cos(turn)
        return Point(x, y * self.side)

    def to_model(self, local: Point) -> Point:
        """A point in the protractor's frame as a model point."""
        y = local.y * self.side
        turn = math.radians(self.rotation)
        return self.centre + Point(
            local.x * math.cos(turn) - y * math.sin(turn),
            local.x * math.sin(turn) + y * math.cos(turn),
        )

    def covers(self, point: Point) -> bool:
        """True if the point is on the half disc or its strip."""
        local = self.to_local(point)
        if local.y >= 0:
            return local.length <= RADIUS
        return abs(local.x) <= RADIUS + OVERHANG and local.y >= -STRIP

    def on_handle(self, point: Point, scale: float) -> bool:
        """True if the point is on the round rotate handle (`scale` is pixels per mm)."""
        return distance(point, self.to_model(Point(HANDLE_AT, 0.0))) * scale <= HANDLE_RADIUS + 3

    def rotate_towards(self, point: Point) -> None:
        """Turn the baseline so the rotate handle points at `point`."""
        if distance(point, self.centre) > 1e-6:
            self.rotation = heading(point - self.centre)

    def reading(self, point: Point) -> tuple[float, float] | None:
        """The outer and inner scale readings in degrees for the line from the centre through
        `point`, or None when the point is not over the half disc."""
        local = self.to_local(point)
        if local.y < 0 or local.length > RADIUS or local.length < 1e-6:
            return None
        outer = math.degrees(math.atan2(local.y, local.x))
        return outer, 180.0 - outer

    # Painting ------------------------------------------------------------------------

    def paint(
        self,
        painter: QPainter,
        to_screen: Callable[[Point], QPointF],
        scale: float,
        ink: QColor,
        hover: Point | None = None,
    ) -> None:
        """Draw the protractor. `to_screen` maps model points to pixels; `scale` is px per mm."""
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        def at(x: float, y: float) -> QPointF:
            return to_screen(self.to_model(Point(x, y)))

        def polar(radius: float, degrees: float) -> QPointF:
            angle = math.radians(degrees)
            return at(radius * math.cos(angle), radius * math.sin(angle))

        # The body: a half disc on a strip, see-through so the diagram shows beneath it.
        body = QPainterPath()
        body.moveTo(at(-RADIUS - OVERHANG, -STRIP))
        body.lineTo(at(RADIUS + OVERHANG, -STRIP))
        body.lineTo(at(RADIUS + OVERHANG, 0))
        body.lineTo(at(RADIUS, 0))
        for degrees in range(0, 181, 3):
            body.lineTo(polar(RADIUS, degrees))
        body.lineTo(at(-RADIUS - OVERHANG, 0))
        body.closeSubpath()
        painter.setBrush(QColor(120, 190, 235, 85))
        painter.setPen(QPen(ink, 1.3))
        painter.drawPath(body)
        painter.drawLine(at(-RADIUS - OVERHANG, 0), at(RADIUS + OVERHANG, 0))

        # Ticks every degree, longer at 5 and longest at 10, on both scales.
        painter.setPen(QPen(ink, 0.8))
        for degrees in range(0, 181):
            length = 4.0 if degrees % 10 == 0 else 2.8 if degrees % 5 == 0 else 1.6
            painter.drawLine(polar(RADIUS, degrees), polar(RADIUS - length, degrees))
            inner = RADIUS - 17.0
            painter.drawLine(polar(inner, degrees), polar(inner + length * 0.8, degrees))

        # Numbers every 10 degrees: outer scale from the right, inner scale from the left.
        font = QFont()
        font.setPixelSize(max(7, round(2.6 * scale)))
        painter.setFont(font)
        for degrees in range(0, 181, 10):
            self._number(painter, polar(RADIUS - 7.0, degrees), degrees, str(degrees), scale, ink)
            self._number(
                painter, polar(RADIUS - 13.0, degrees), degrees, str(180 - degrees), scale, ink
            )

        # The centre mark and a line up from it at 90 degrees.
        painter.setPen(QPen(ink, 1.1))
        middle = at(0, 0)
        painter.drawLine(at(-3, 0), at(3, 0))
        painter.drawLine(at(0, -3), at(0, 3))
        painter.drawEllipse(middle, 0.9 * scale, 0.9 * scale)

        # The round handle on the baseline, which turns the protractor.
        handle = at(HANDLE_AT, 0)
        painter.setBrush(QColor("white"))
        painter.setPen(QPen(QColor("#2f6f9f"), 1.6))
        painter.drawEllipse(handle, HANDLE_RADIUS, HANDLE_RADIUS)

        # While the pointer is over the scale, show the line it points along and what it reads.
        if hover is not None:
            reading = self.reading(hover)
            if reading is not None:
                outer, inner = reading
                painter.setPen(QPen(QColor("#d84315"), 1.2))
                painter.drawLine(middle, polar(RADIUS, outer))
                label = f"{outer:.0f}°   (inner scale {inner:.0f}°)"
                self._tag(painter, polar(RADIUS + 5.0, outer), label)
        painter.restore()

    @staticmethod
    def _number(
        painter: QPainter, where: QPointF, degrees: float, text: str, scale: float, ink: QColor
    ) -> None:
        """A scale number centred on `where`, drawn upright."""
        painter.setPen(QPen(ink))
        width = len(text) * 2.0 * scale
        height = 3.4 * scale
        painter.drawText(
            QRectF(where.x() - width / 2, where.y() - height / 2, width, height),
            int(Qt.AlignmentFlag.AlignCenter),
            text,
        )

    @staticmethod
    def _tag(painter: QPainter, where: QPointF, text: str) -> None:
        """A small readout box next to the point `where`."""
        metrics = painter.fontMetrics()
        box = QRectF(
            where.x() + 4,
            where.y() - metrics.height() / 2,
            metrics.horizontalAdvance(text) + 10,
            metrics.height() + 4,
        )
        painter.setBrush(QColor(255, 255, 255, 235))
        painter.setPen(QPen(QColor("#d84315"), 1))
        painter.drawRoundedRect(box, 4, 4)
        painter.setPen(QPen(QColor("#222222")))
        painter.drawText(box, int(Qt.AlignmentFlag.AlignCenter), text)
