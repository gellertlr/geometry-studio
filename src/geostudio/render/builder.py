"""Shared drawing helpers: lines, angle marks, side marks and point labels."""

from geostudio.model.annotations import AngleMark, AngleStyle, LineStyle, Shading, SideMark
from geostudio.model.document import Diagram
from geostudio.model.formatting import format_length, format_number
from geostudio.model.geometry import (
    Point,
    direction,
    distance,
    hatch_segments,
    heading,
    project_onto_line,
)
from geostudio.render.labels import beside, place_in_angle
from geostudio.render.primitives import Arc, Dot, Path, Primitive, Text
from geostudio.render.style import Style
from geostudio.render.text import TextShape, italic_runs, shape_text

RIGHT_ANGLE_TOLERANCE = 0.5  # degrees; a square is drawn only this close to 90°


class Builder:
    """Collects primitives in drawing order: fills, lines, then labels."""

    def __init__(self, diagram: Diagram, style: Style) -> None:
        self.style = style
        self.separator = diagram.decimal_separator
        self.fills: list[Primitive] = []
        self.lines: list[Primitive] = []
        self.labels: list[Primitive] = []

    # Text ----------------------------------------------------------------------------

    def maths_text(self, text: str) -> TextShape:
        """Text with variables in italics."""
        italics = italic_runs(text) if self.style.italic_variables else [False] * len(text)
        return shape_text(text, self.style.font_size, italics)

    def plain_text(self, text: str, italic: bool = False) -> TextShape:
        """Text all upright or all italic."""
        return shape_text(text, self.style.font_size, [italic] * len(text))

    def label(
        self,
        shape: TextShape,
        centre: Point,
        angle: float = 0.0,
        key: str = "",
        away: Point | None = None,
    ) -> None:
        """Place laid-out text. Give `away` if it may be nudged clear of other drawing."""
        self.labels.append(Text(shape, centre, angle, key, away))

    # Lines and fills -----------------------------------------------------------------

    def dash(self, line_style: LineStyle) -> tuple[float, ...]:
        """Dash pattern for a line style."""
        if line_style == LineStyle.DASHED:
            return self.style.dash
        if line_style == LineStyle.DOTTED:
            return (0.01, self.style.line_width * 3)
        return ()

    def line(self, a: Point, b: Point, line_style: LineStyle = LineStyle.SOLID) -> None:
        """One straight line."""
        self.lines.append(
            Path((a, b), dash=self.dash(line_style), round_cap=line_style != LineStyle.DASHED)
        )

    def dot(self, at: Point) -> None:
        """A point marker."""
        self.lines.append(Dot(at, self.style.dot_radius))

    def shade(self, region: list[Point], shading: Shading) -> None:
        """Fill or hatch a closed region."""
        if shading == Shading.GREY:
            self.fills.append(Path(tuple(region), closed=True, stroke=False, fill=self.style.fill))
        elif shading == Shading.HATCH:
            for a, b in hatch_segments(region, self.style.hatch_spacing):
                self.fills.append(Path((a, b), width_factor=0.6))

    def right_angle(self, vertex: Point, first: Point, second: Point, size: float) -> None:
        """The small square that marks 90 degrees."""
        u, v = (first - vertex).unit() * size, (second - vertex).unit() * size
        self.lines.append(Path((vertex + u, vertex + u + v, vertex + v)))

    # Marks ---------------------------------------------------------------------------

    def point_label(
        self, text: str, at: Point, away: Point, italic: bool, offset: Point, key: str
    ) -> None:
        """A letter next to a point, pushed in the direction `away`."""
        shape = self.plain_text(text, italic)
        centre = beside(at, away, shape, self.style.label_gap)
        self.label(shape, centre + offset, key=key, away=None if offset != Point(0, 0) else away)

    def arrow_head(self, tip: Point, direction_of_travel: Point) -> None:
        """A filled head showing that a line carries on."""
        size = self.style.arrow_size * 1.2
        forward = direction_of_travel.unit()
        back = tip - forward * size
        wing = forward.perpendicular() * size * 0.38
        self.lines.append(
            Path((tip, back + wing, back - wing), closed=True, stroke=False, fill=self.style.colour)
        )

    def side_marks(
        self,
        start: Point,
        end: Point,
        outward: Point,
        mark: SideMark,
        key: str,
        position: float = 0.5,
    ) -> None:
        """Ticks, arrows, midpoint and length label of a line segment.

        `position` says how far along the line they sit.
        """
        style = self.style
        middle = start + (end - start) * position
        along = (end - start).unit()

        # When a side has both ticks and arrows, move them apart.
        tick_at, arrow_at = middle, middle
        if mark.ticks and mark.arrows:
            tick_at = middle - along * (style.tick_spacing * 2.5)
            arrow_at = middle + along * (style.arrow_size * 1.5)

        for k in range(mark.ticks):
            at = tick_at + along * ((k - (mark.ticks - 1) / 2) * style.tick_spacing)
            half = along.perpendicular() * (style.tick_length / 2)
            self.lines.append(Path((at - half, at + half), round_cap=True))

        forward = -along if mark.reverse_arrows else along
        size = style.arrow_size
        for k in range(mark.arrows):
            shift = (k - (mark.arrows - 1) / 2) * size * 0.75
            tip = arrow_at + forward * (shift + size / 2)
            back = tip - forward * size * 0.8
            wing = forward.perpendicular() * size * 0.55
            self.lines.append(Path((back + wing, tip, back - wing), round_cap=True))

        if mark.midpoint_dot:
            self.dot(middle)
        if mark.midpoint_label:
            self.point_label(mark.midpoint_label, middle, -outward, False, Point(0, 0), "")

        label = mark.label
        if not label and mark.show_value:
            label = format_length(distance(start, end), self.separator)
        if label:
            clearance = style.tick_length / 2 if mark.ticks or mark.arrows else 0.0
            self.along_label(label, middle, along, outward, mark, clearance, key)

    def along_label(
        self,
        label: str,
        anchor: Point,
        along: Point,
        outward: Point,
        mark: SideMark,
        clearance: float,
        key: str,
    ) -> None:
        """A label beside a line, parallel to it unless the mark asks for horizontal."""
        text = self.maths_text(label)
        angle = 0.0
        if not mark.horizontal:
            angle = heading(along)
            # Never upside down.
            if 90 < angle <= 270:
                angle -= 180
        centre = beside(anchor, outward, text, self.style.label_gap + clearance, angle)
        free = outward if mark.offset == Point(0, 0) else None
        self.label(text, centre + mark.offset, angle, key, free)

    def angle(
        self,
        key: str,
        vertex: Point,
        start: float,
        sweep: float,
        reach: float,
        mark: AngleMark,
        polygon: list[Point],
    ) -> None:
        """Arc or right-angle square for the angle swept anticlockwise from `start`.

        `reach` is the length of the shorter arm, so a mark never runs past its end.
        `polygon` is the outline the label should stay inside, or empty.
        """
        style = self.style
        label = mark.label
        if not label and mark.show_value:
            label = f"{format_number(sweep, 1, self.separator)}°"
        radius = min(mark.radius or style.arc_radius, reach * 0.45)
        outer = radius
        first, second = vertex + direction(start), vertex + direction(start + sweep)

        # The little square is only for a real right angle; any other size gets an arc.
        kind = mark.style
        if kind == AngleStyle.AUTO:
            right = abs(sweep - 90) <= RIGHT_ANGLE_TOLERANCE
            kind = AngleStyle.RIGHT if right else AngleStyle.ARC
        elif kind == AngleStyle.RIGHT and abs(sweep - 90) > RIGHT_ANGLE_TOLERANCE:
            kind = AngleStyle.ARC
        if kind == AngleStyle.RIGHT:
            size = min(style.right_angle_size, reach * 0.4)
            if mark.fill:
                u, v = direction(start) * size, direction(start + sweep) * size
                corners = [vertex, vertex + u, vertex + u + v, vertex + v]
                self.shade(corners, Shading.GREY)
            self.right_angle(vertex, first, second, size)
            outer = size * 1.2
        elif kind == AngleStyle.ARC:
            arcs = max(1, min(mark.arcs, 3) if mark.style != AngleStyle.RIGHT else 1)
            outer = radius + (arcs - 1) * style.arc_spacing
            if mark.fill:
                steps = max(2, int(sweep / 3))
                rim = [
                    vertex + direction(start + sweep * k / steps) * radius for k in range(steps + 1)
                ]
                self.shade([vertex, *rim], Shading.GREY)
            for k in range(arcs):
                self.lines.append(Arc(vertex, radius + k * style.arc_spacing, start, sweep))

        if not label:
            return
        text = self.maths_text(label)
        first_radius = outer if kind != AngleStyle.NONE else radius * 0.4
        centre = place_in_angle(vertex, start, sweep, text, first_radius, polygon, style.label_gap)
        if centre is None:
            centre = self._leader(vertex, start, sweep, outer, text)
        self.label(text, centre + mark.offset, key=key)

    def _leader(
        self, vertex: Point, start: float, sweep: float, radius: float, text: TextShape
    ) -> Point:
        """Put a label outside the shape and draw a thin line from the angle to it."""
        inside = vertex + direction(start + sweep / 2) * (radius * 0.75)
        # Leave through whichever arm gives the shorter way out, perpendicular to that arm.
        options = []
        for arm, turn in ((start, -90.0), (start + sweep, 90.0)):
            exit_point = project_onto_line(inside, vertex, vertex + direction(arm))
            away = direction(arm + turn)
            options.append((distance(inside, exit_point), exit_point, away))
        _, exit_point, away = min(options, key=lambda o: (o[0], o[2].y))
        end = exit_point + away * (self.style.font_size * 1.2)
        self.lines.append(Path((inside, end), round_cap=True))
        return beside(end, away, text, self.style.label_gap * 0.5)
