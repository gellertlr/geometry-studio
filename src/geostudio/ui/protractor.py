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

RADIUS = 50.0  # mm, the outer edge of the scale at the start (a real protractor's size)
MIN_RADIUS = 25.0
MAX_RADIUS = 100.0
HANDLE_RADIUS = 5.0  # pixels
SNAP_DEGREES = 4.0  # a turn this close to the direction of a side sticks to it


@dataclass
class Protractor:
    """Where the protractor lies. All of it is session state; nothing is written to a file."""

    centre: Point = Point(0.0, 0.0)
    rotation: float = 0.0  # degrees, anticlockwise: direction of the baseline
    flipped: bool = False  # half disc below the baseline instead of above it
    radius: float = RADIUS  # mm, the outer edge of the scale

    @property
    def k(self) -> float:
        """How much bigger or smaller than a real protractor this one is drawn."""
        return self.radius / RADIUS

    @property
    def strip(self) -> float:
        """Width in mm of the margin below the baseline."""
        return 6.0 * self.k

    @property
    def overhang(self) -> float:
        """How far in mm the strip sticks out past the scale on each side."""
        return 4.0 * self.k

    @property
    def turn_handle(self) -> Point:
        """Local position of the round handle that turns the protractor."""
        return Point(self.radius + self.overhang + 5.0 * self.k, 0.0)

    @property
    def size_handle(self) -> Point:
        """Local position of the square handle on the rim that resizes the protractor."""
        return Point(0.0, self.radius)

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
            return local.length <= self.radius
        return abs(local.x) <= self.radius + self.overhang and local.y >= -self.strip

    def on_turn_handle(self, point: Point, scale: float) -> bool:
        """True if the point is on the round handle (`scale` is pixels per mm)."""
        handle = self.to_model(self.turn_handle)
        return distance(point, handle) * scale <= HANDLE_RADIUS + 3

    def on_size_handle(self, point: Point, scale: float) -> bool:
        """True if the point is on the square handle on the rim."""
        handle = self.to_model(self.size_handle)
        return distance(point, handle) * scale <= HANDLE_RADIUS + 3

    def rotate_towards(self, point: Point, lines: list[tuple[Point, Point]] | None = None) -> None:
        """Turn the baseline so the turn handle points at `point`.

        With `lines` (the sides of the shapes), a turn within a few degrees of a side's
        direction lines the baseline up with that side exactly.
        """
        if distance(point, self.centre) <= 1e-6:
            return
        turn = heading(point - self.centre)
        best = SNAP_DEGREES
        for start, end in lines or []:
            along = heading(end - start)
            for direction in (along, along + 180.0):
                gap = abs((turn - direction + 180.0) % 360.0 - 180.0)
                if gap <= best:
                    best, turn = gap, direction % 360.0
        self.rotation = turn

    def resize_towards(self, point: Point) -> None:
        """Set the size so the rim handle is under `point`."""
        self.radius = max(MIN_RADIUS, min(distance(point, self.centre), MAX_RADIUS))

    def reading(self, point: Point) -> tuple[float, float] | None:
        """The outer and inner scale readings in degrees for the line from the centre through
        `point`, or None when the point is not over the half disc."""
        local = self.to_local(point)
        if local.y < 0 or local.length > self.radius or local.length < 1e-6:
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
        radius, k = self.radius, self.k
        reach = radius + self.overhang

        def at(x: float, y: float) -> QPointF:
            return to_screen(self.to_model(Point(x, y)))

        def polar(distance_mm: float, degrees: float) -> QPointF:
            angle = math.radians(degrees)
            return at(distance_mm * math.cos(angle), distance_mm * math.sin(angle))

        # The body: a half disc on a strip, see-through so the diagram shows beneath it.
        body = QPainterPath()
        body.moveTo(at(-reach, -self.strip))
        body.lineTo(at(reach, -self.strip))
        body.lineTo(at(reach, 0))
        body.lineTo(at(radius, 0))
        for degrees in range(0, 181, 3):
            body.lineTo(polar(radius, degrees))
        body.lineTo(at(-reach, 0))
        body.closeSubpath()
        painter.setBrush(QColor(120, 190, 235, 85))
        painter.setPen(QPen(ink, 1.3))
        painter.drawPath(body)
        painter.drawLine(at(-reach, 0), at(reach, 0))

        # The degree lines of a real protractor: a thin line from the centre out to the scale
        # at every 10 degrees (the 90 one stronger), and a ring where the inner scale starts.
        inner_edge = radius - 17.0 * k
        faint = QColor(ink)
        faint.setAlpha(110)
        for degrees in range(10, 180, 10):
            painter.setPen(QPen(ink if degrees == 90 else faint, 1.1 if degrees == 90 else 0.7))
            painter.drawLine(polar(2.0 * k, degrees), polar(inner_edge, degrees))
        painter.setPen(QPen(faint, 0.7))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        ring = QPainterPath()
        ring.moveTo(polar(inner_edge, 0))
        for degrees in range(1, 181):
            ring.lineTo(polar(inner_edge, degrees))
        painter.drawPath(ring)

        # Ticks every degree, longer at 5 and longest at 10, on both scales.
        painter.setPen(QPen(ink, 0.8))
        for degrees in range(0, 181):
            length = (4.0 if degrees % 10 == 0 else 2.8 if degrees % 5 == 0 else 1.6) * k
            painter.drawLine(polar(radius, degrees), polar(radius - length, degrees))
            painter.drawLine(polar(inner_edge, degrees), polar(inner_edge + length * 0.8, degrees))

        # Numbers every 10 degrees: outer scale from the right, inner scale from the left.
        font = QFont()
        font.setPixelSize(max(7, round(2.6 * k * scale)))
        painter.setFont(font)
        for degrees in range(0, 181, 10):
            outer_at = polar(radius - 7.0 * k, degrees)
            inner_at = polar(radius - 13.0 * k, degrees)
            self._number(painter, outer_at, str(degrees), scale * k, ink)
            self._number(painter, inner_at, str(180 - degrees), scale * k, ink)

        # The centre mark.
        painter.setPen(QPen(ink, 1.1))
        middle = at(0, 0)
        painter.drawLine(at(-3 * k, 0), at(3 * k, 0))
        painter.drawLine(at(0, -3 * k), at(0, 3 * k))
        painter.drawEllipse(middle, 0.9 * k * scale, 0.9 * k * scale)

        # Two handles: the round one on the baseline turns it, the square one on the rim resizes.
        painter.setBrush(QColor("white"))
        painter.setPen(QPen(QColor("#2f6f9f"), 1.6))
        turn = to_screen(self.to_model(self.turn_handle))
        painter.drawEllipse(turn, HANDLE_RADIUS, HANDLE_RADIUS)
        size = to_screen(self.to_model(self.size_handle))
        painter.drawRect(
            QRectF(
                size.x() - HANDLE_RADIUS,
                size.y() - HANDLE_RADIUS,
                2 * HANDLE_RADIUS,
                2 * HANDLE_RADIUS,
            )
        )

        # While the pointer is over the scale, show the line it points along and what it reads.
        if hover is not None:
            reading = self.reading(hover)
            if reading is not None:
                outer, inner = reading
                painter.setPen(QPen(QColor("#d84315"), 1.2))
                painter.drawLine(middle, polar(radius, outer))
                label = f"{outer:.0f}°   (inner scale {inner:.0f}°)"
                self._tag(painter, polar(radius + 5.0 * k, outer), label)
        painter.restore()

    @staticmethod
    def _number(painter: QPainter, where: QPointF, text: str, scale: float, ink: QColor) -> None:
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
