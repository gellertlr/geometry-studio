"""A protractor laid over the canvas, for showing a class how to measure an angle.

It is a teaching tool, not a shape: it is never part of the diagram, is not saved and is
never exported. It lives in model millimetres, so it zooms with the diagram and its scale is
true to a real protractor (radius 50 mm).

Local frame: the centre mark is the origin and the baseline runs along +x. The half disc lies
on the +y side (the -y side when the protractor is flipped). It has one set of ticks with two
rows of numbers. The outer (main) row reads 0° on the right and 180° on the left and the inner
row counts the other way; reversing the scale swaps them.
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
BAND_INNER = 31.0  # mm on a full-size protractor: inside this the plastic is clear

INK = QColor("#111111")
INNER_INK = QColor("#0b4f9c")  # the second row is blue, so a class can tell them apart
GUIDE = QColor(40, 60, 80, 90)
EDGE = QColor("#33647f")
CLEAR = QColor(205, 232, 246, 45)
FROSTED = QColor(236, 246, 252, 150)
PATCH = QColor(255, 255, 255, 215)
HANDLE_EDGE = QColor("#2f6f9f")
READING = QColor("#d84315")


@dataclass
class Protractor:
    """Where the protractor lies. All of it is session state; nothing is written to a file."""

    centre: Point = Point(0.0, 0.0)
    rotation: float = 0.0  # degrees, anticlockwise: direction of the baseline
    flipped: bool = False  # half disc below the baseline instead of above it
    reversed: bool = False  # 0° on the left instead of on the right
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

    def scale_value(self, degrees: float) -> float:
        """What the scale shows `degrees` round from the right-hand end of the baseline."""
        return 180 - degrees if self.reversed else degrees

    def reading(self, point: Point) -> float | None:
        """What the scale reads for the line from the centre through `point`, or None when
        the point is not over the half disc."""
        local = self.to_local(point)
        if local.y < 0 or local.length > self.radius or local.length < 1e-6:
            return None
        return self.scale_value(math.degrees(math.atan2(local.y, local.x)))

    # Painting ------------------------------------------------------------------------

    def paint(
        self,
        painter: QPainter,
        to_screen: Callable[[Point], QPointF],
        scale: float,
        hover: Point | None = None,
    ) -> None:
        """Draw the protractor. `to_screen` maps model points to pixels; `scale` is px per mm.

        It looks like a school protractor: clear plastic in the middle, a frosted band that
        carries the two rows of numbers, and a ruler along the flat edge. Its colours are fixed,
        so it reads the same in the light and the dark theme.
        """
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        radius, k = self.radius, self.k

        def at(x: float, y: float) -> QPointF:
            return to_screen(self.to_model(Point(x, y)))

        def polar(distance_mm: float, degrees: float) -> QPointF:
            angle = math.radians(degrees)
            return at(distance_mm * math.cos(angle), distance_mm * math.sin(angle))

        def arc(distance_mm: float, start: int = 0, end: int = 180) -> list[QPointF]:
            step = 1 if end >= start else -1
            return [polar(distance_mm, d) for d in range(start, end + step, step)]

        clear_edge = BAND_INNER * k
        self._paint_body(painter, at, arc, clear_edge)

        # Degree lines through the clear window, from the centre to the scales.
        for degrees in range(10, 180, 10):
            strong = degrees == 90
            painter.setPen(QPen(INK if strong else GUIDE, 1.4 if strong else 0.8))
            painter.drawLine(polar(3.0 * k, degrees), polar(clear_edge, degrees))

        # Outer scale: ticks on the rim, one for every degree.
        for degrees in range(0, 181):
            length, width = _tick(degrees)
            painter.setPen(QPen(INK, width))
            painter.drawLine(polar(radius, degrees), polar(radius - length * k, degrees))
        # Numbers every 10 degrees, counted from the right, or from the left when reversed.
        font = QFont()
        font.setBold(True)
        font.setPixelSize(max(9, round(3.3 * k * scale)))
        painter.setFont(font)
        for degrees in range(0, 181, 10):
            # The end numbers are lifted a little so that they sit clear of the baseline.
            placed = min(max(degrees, 3), 177)
            outward = self.rotation + self.side * placed
            where = polar(radius - 7.2 * k, placed)
            self._number(painter, where, outward, self.scale_value(degrees), INK)
        # A second row counts the other way round. It has less room round its arc, so its
        # figures are a little smaller.
        font.setPixelSize(max(9, round(2.8 * k * scale)))
        painter.setFont(font)
        for degrees in range(0, 181, 10):
            # The two numbers at each end are nudged apart so that they do not run together.
            placed = {0: 3, 10: 11, 170: 169, 180: 177}.get(degrees, degrees)
            outward = self.rotation + self.side * placed
            where = polar(radius - 14.4 * k, placed)
            self._number(painter, where, outward, 180 - self.scale_value(degrees), INNER_INK)

        self._paint_ruler(painter, at, scale)

        # The centre mark: a cross with a small open ring to put on the corner of the angle.
        middle = at(0, 0)
        painter.setPen(QPen(INK, 1.4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(at(-5 * k, 0), at(5 * k, 0))
        painter.drawLine(at(0, -3 * k), at(0, 5 * k))
        painter.drawEllipse(middle, 1.2 * k * scale, 1.2 * k * scale)

        # Two handles: the round one on the baseline turns it, the square one on the rim resizes.
        painter.setBrush(QColor("white"))
        painter.setPen(QPen(HANDLE_EDGE, 1.8))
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
                along = self.scale_value(reading)  # back to the angle round from the right
                painter.setPen(QPen(READING, 1.8))
                painter.drawLine(middle, polar(radius, along))
                font.setPixelSize(16)
                painter.setFont(font)
                self._tag(painter, polar(radius + 5.0 * k, along), f"{reading:.0f}°")
        painter.restore()

    def _paint_body(
        self,
        painter: QPainter,
        at: Callable[[float, float], QPointF],
        arc: Callable[..., list[QPointF]],
        clear_edge: float,
    ) -> None:
        """The plastic: a nearly clear half disc and strip, with a frosted band for the scales."""
        radius = self.radius
        reach = radius + self.overhang
        outline = QPainterPath(at(-reach, -self.strip))
        for point in [at(reach, -self.strip), at(reach, 0), *arc(radius), at(-reach, 0)]:
            outline.lineTo(point)
        outline.closeSubpath()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(CLEAR)
        painter.drawPath(outline)

        band = QPainterPath(at(radius, 0))
        for point in [*arc(radius), *arc(clear_edge, 180, 0)]:
            band.lineTo(point)
        band.closeSubpath()
        painter.setBrush(FROSTED)
        painter.drawPath(band)
        strip = QPainterPath(at(-reach, -self.strip))
        for point in [at(reach, -self.strip), at(reach, 0), at(-reach, 0)]:
            strip.lineTo(point)
        strip.closeSubpath()
        painter.drawPath(strip)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(EDGE, 2.0))
        painter.drawPath(outline)
        painter.setPen(QPen(EDGE, 1.0))
        painter.drawPolyline(arc(clear_edge))
        painter.drawLine(at(-reach, 0), at(reach, 0))

    def _paint_ruler(
        self, painter: QPainter, at: Callable[[float, float], QPointF], scale: float
    ) -> None:
        """Millimetre ticks along the flat edge, counted in centimetres from the centre.

        The ticks are true millimetres whatever size the protractor is drawn at.
        """
        furthest = int(self.radius)
        bottom = -self.strip
        font = QFont()
        font.setPixelSize(max(8, round(2.2 * self.k * scale)))
        painter.setFont(font)
        for mm in range(-furthest, furthest + 1):
            length = 2.4 if mm % 10 == 0 else 1.8 if mm % 5 == 0 else 1.1
            painter.setPen(QPen(INK, 0.8))
            painter.drawLine(at(mm, bottom), at(mm, bottom + length * self.k))
            if mm % 10 == 0 and mm != 0:  # the centre mark stands for 0
                where = at(mm, bottom + 4.2 * self.k)
                self._number(painter, where, self.rotation + 90.0, abs(mm) // 10, INK)

    @staticmethod
    def _number(
        painter: QPainter, where: QPointF, outward: float, value: float, ink: QColor
    ) -> None:
        """A number centred on `where` with its top towards `outward` (model degrees)."""
        text = f"{value:.0f}"
        metrics = painter.fontMetrics()
        width, height = metrics.horizontalAdvance(text) + 4, metrics.ascent() + 2
        box = QRectF(-width / 2, -height / 2, width, height)
        painter.save()
        painter.translate(where)
        painter.rotate(90.0 - outward)
        # A pale patch behind the digits keeps them readable over any line underneath.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(PATCH)
        painter.drawRoundedRect(box, 3, 3)
        painter.setPen(QPen(ink))
        painter.drawText(box, int(Qt.AlignmentFlag.AlignCenter), text)
        painter.restore()

    @staticmethod
    def _tag(painter: QPainter, where: QPointF, text: str) -> None:
        """A small readout box next to the point `where`."""
        metrics = painter.fontMetrics()
        box = QRectF(
            where.x() + 4,
            where.y() - metrics.height() / 2,
            metrics.horizontalAdvance(text) + 12,
            metrics.height() + 6,
        )
        painter.setBrush(QColor("white"))
        painter.setPen(QPen(READING, 1.5))
        painter.drawRoundedRect(box, 4, 4)
        painter.setPen(QPen(INK))
        painter.drawText(box, int(Qt.AlignmentFlag.AlignCenter), text)


def _tick(degrees: int) -> tuple[float, float]:
    """Length (mm on a full-size protractor) and pen width of the tick for one degree."""
    if degrees % 10 == 0:
        return 4.2, 1.6
    if degrees % 5 == 0:
        return 3.2, 1.2
    return 2.0, 0.7
