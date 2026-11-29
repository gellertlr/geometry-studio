"""Turns a diagram into drawing primitives."""

from dataclasses import replace

from geostudio.model.annotations import (
    AngleMark,
    AngleStyle,
    ConstructionKind,
    LineStyle,
    SideMark,
)
from geostudio.model.document import Diagram
from geostudio.model.formatting import format_number
from geostudio.model.geometry import (
    Point,
    centroid,
    direction,
    distance,
    dot,
    heading,
    interior_arc,
    line_intersection,
    midpoint,
    project_onto_line,
)
from geostudio.model.shapes import Triangle
from geostudio.render.labels import beside, place_in_angle
from geostudio.render.primitives import Arc, Bounds, Dot, Path, Primitive, Text
from geostudio.render.style import Style
from geostudio.render.text import TextShape, italic_runs, shape_text

# A measured angle this close to 90 degrees may be marked with the right-angle square.
RIGHT_TOLERANCE = 0.05


class _Builder:
    """Collects primitives in drawing order: fills, lines, then labels."""

    def __init__(self, diagram: Diagram, style: Style) -> None:
        self.style = style
        self.separator = diagram.decimal_separator
        self.fills: list[Primitive] = []
        self.lines: list[Primitive] = []
        self.labels: list[Primitive] = []

    def maths_text(self, text: str) -> TextShape:
        italics = italic_runs(text) if self.style.italic_variables else [False] * len(text)
        return shape_text(text, self.style.font_size, italics)

    def plain_text(self, text: str, italic: bool = False) -> TextShape:
        return shape_text(text, self.style.font_size, [italic] * len(text))

    def dash(self, line_style: LineStyle) -> tuple[float, ...]:
        if line_style == LineStyle.DASHED:
            return self.style.dash
        if line_style == LineStyle.DOTTED:
            return (0.01, self.style.line_width * 3)
        return ()

    def line(self, a: Point, b: Point, line_style: LineStyle = LineStyle.SOLID) -> None:
        self.lines.append(
            Path(
                (a, b),
                dash=self.dash(line_style),
                round_cap=line_style != LineStyle.DASHED,
            )
        )

    def right_angle(self, vertex: Point, first: Point, second: Point, size: float) -> None:
        u, v = (first - vertex).unit() * size, (second - vertex).unit() * size
        self.lines.append(Path((vertex + u, vertex + u + v, vertex + v)))


def layout(diagram: Diagram, style: Style) -> list[Primitive]:
    """All primitives of a diagram, in the order they should be painted."""
    builder = _Builder(diagram, style)
    for shape in diagram.shapes:
        _triangle(builder, shape)
    _notes(builder, diagram)
    return [*builder.fills, *builder.lines, *builder.labels]


def bounds_of(items: list[Primitive], line_width: float) -> Bounds:
    """Rectangle around everything. An empty diagram gives a zero-sized rectangle."""
    if not items:
        return Bounds(0.0, 0.0, 0.0, 0.0)
    total = items[0].bounds(line_width)
    for item in items[1:]:
        total = total.union(item.bounds(line_width))
    return total


def _triangle(b: _Builder, shape: Triangle) -> None:
    points = shape.points
    for i, mark in enumerate(shape.sides):
        start, end = points[i], points[(i + 1) % 3]
        b.line(start, end, mark.line_style)
        _side_marks(b, shape, i, mark)
    for i, angle in enumerate(shape.angles):
        _angle(
            b,
            f"{shape.id}/angle/{i}",
            points[i],
            points[(i + 1) % 3],
            points[i - 1],
            angle,
            points,
        )
    _constructions(b, shape)
    _exterior_angles(b, shape)
    _vertex_marks(b, shape)


def _vertex_marks(b: _Builder, shape: Triangle) -> None:
    points = shape.points
    for i, mark in enumerate(shape.vertices):
        here = points[i]
        if mark.dot:
            b.lines.append(Dot(here, b.style.dot_radius))
        if not mark.label:
            continue
        # Outwards along the angle bisector.
        away = -((points[i - 1] - here).unit() + (points[(i + 1) % 3] - here).unit())
        # An extended side runs out of this vertex, so step to the other side of it.
        for exterior in shape.exterior_angles:
            if exterior.vertex == i:
                kept = points[(i + 1) % 3] if exterior.extend_previous else points[i - 1]
                away = away.unit() - (kept - here).unit()
        text = b.plain_text(mark.label, mark.italic)
        centre = beside(here, away, text, b.style.label_gap)
        b.labels.append(Text(text, centre + mark.offset, key=f"{shape.id}/vertex/{i}"))


def _side_marks(b: _Builder, shape: Triangle, index: int, mark: SideMark) -> None:
    style = b.style
    start, end = shape.points[index], shape.points[(index + 1) % 3]
    middle = midpoint(start, end)
    along = (end - start).unit()
    outward = along.perpendicular()
    if dot(outward, middle - centroid(shape.points)) < 0:
        outward = -outward

    # When a side has both ticks and arrows, move them apart.
    tick_at, arrow_at = middle, middle
    if mark.ticks and mark.arrows:
        tick_at = middle - along * (style.tick_spacing * 2.5)
        arrow_at = middle + along * (style.arrow_size * 1.5)

    for k in range(mark.ticks):
        at = tick_at + along * ((k - (mark.ticks - 1) / 2) * style.tick_spacing)
        half = along.perpendicular() * (style.tick_length / 2)
        b.lines.append(Path((at - half, at + half), round_cap=True))

    forward = -along if mark.reverse_arrows else along
    size = style.arrow_size
    for k in range(mark.arrows):
        shift = (k - (mark.arrows - 1) / 2) * size * 0.75
        tip = arrow_at + forward * (shift + size / 2)
        back = tip - forward * size * 0.8
        wing = forward.perpendicular() * size * 0.55
        b.lines.append(Path((back + wing, tip, back - wing), round_cap=True))

    label = mark.label
    if not label and mark.show_value:
        label = f"{format_number(shape.side_length(index) / 10, 1, b.separator)} cm"
    if not label:
        return
    text = b.maths_text(label)
    angle = 0.0
    if not mark.horizontal:
        angle = heading(along)
        # Never upside down.
        if 90 < angle <= 270:
            angle -= 180
    clearance = style.tick_length / 2 if mark.ticks or mark.arrows else 0.0
    centre = beside(middle, outward, text, style.label_gap + clearance, angle)
    b.labels.append(Text(text, centre + mark.offset, angle, key=f"{shape.id}/side/{index}"))


def _angle(
    b: _Builder,
    key: str,
    vertex: Point,
    first: Point,
    second: Point,
    mark: AngleMark,
    polygon: list[Point],
) -> None:
    style = b.style
    start, sweep = interior_arc(vertex, first, second)
    label = mark.label
    if not label and mark.show_value:
        label = f"{format_number(sweep, 1, b.separator)}°"
    radius = mark.radius or style.arc_radius
    # Never let a mark run past the end of a short arm.
    shortest = min(distance(vertex, first), distance(vertex, second))
    radius = min(radius, shortest * 0.45)
    outer = radius

    if mark.style == AngleStyle.RIGHT:
        size = min(style.right_angle_size, shortest * 0.4)
        if mark.fill:
            u, v = (first - vertex).unit() * size, (second - vertex).unit() * size
            corners = (vertex, vertex + u, vertex + u + v, vertex + v)
            b.fills.append(Path(corners, closed=True, stroke=False, fill=style.fill))
        b.right_angle(vertex, first, second, size)
        outer = size * 1.2
    elif mark.style == AngleStyle.ARC:
        arcs = max(1, min(mark.arcs, 3))
        outer = radius + (arcs - 1) * style.arc_spacing
        if mark.fill:
            steps = max(2, int(sweep / 3))
            rim = [vertex + direction(start + sweep * k / steps) * radius for k in range(steps + 1)]
            b.fills.append(Path((vertex, *rim), closed=True, stroke=False, fill=style.fill))
        for k in range(arcs):
            b.lines.append(Arc(vertex, radius + k * style.arc_spacing, start, sweep))

    if not label:
        return
    text = b.maths_text(label)
    first_radius = outer if mark.style != AngleStyle.NONE else radius * 0.4
    centre = place_in_angle(vertex, start, sweep, text, first_radius, polygon, style.label_gap)
    if centre is None:
        centre = _leader(b, vertex, start, sweep, outer, polygon, text)
    b.labels.append(Text(text, centre + mark.offset, key=key))


def _leader(
    b: _Builder,
    vertex: Point,
    start: float,
    sweep: float,
    radius: float,
    polygon: list[Point],
    text: TextShape,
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
    end = exit_point + away * (b.style.font_size * 1.2)
    b.lines.append(Path((inside, end), round_cap=True))
    return beside(end, away, text, b.style.label_gap * 0.5)


def _constructions(b: _Builder, shape: Triangle) -> None:
    points = shape.points
    for item in shape.constructions:
        i = item.index
        nxt, prv = points[(i + 1) % 3], points[i - 1]
        here = points[i]
        if item.kind == ConstructionKind.PERPENDICULAR_BISECTOR:
            middle = midpoint(here, nxt)
            normal = (nxt - here).unit().perpendicular()
            if dot(normal, prv - middle) < 0:
                normal = -normal
            # Run from just beyond the side to where it meets another side.
            hits = [
                hit
                for a, c in ((nxt, prv), (prv, here))
                if (hit := line_intersection(middle, middle + normal, a, c)) is not None
                and -1e-6 <= dot(hit - a, c - a) <= dot(c - a, c - a) + 1e-6
            ]
            far = min(hits, key=lambda h: distance(middle, h), default=middle + normal * 15)
            b.line(middle - normal * 5, far + normal * 5, LineStyle.DASHED)
            b.right_angle(middle, nxt, far, b.style.right_angle_size)
            foot, away = middle, -normal
        else:
            if item.kind == ConstructionKind.ALTITUDE:
                foot = project_onto_line(here, nxt, prv)
                along = dot(foot - nxt, prv - nxt) / dot(prv - nxt, prv - nxt)
                if not 0 <= along <= 1:
                    # Obtuse: produce the side out to the foot.
                    b.line(nxt if along < 0 else prv, foot, LineStyle.DASHED)
            elif item.kind == ConstructionKind.MEDIAN:
                foot = midpoint(nxt, prv)
            else:
                start, sweep = interior_arc(here, nxt, prv)
                hit = line_intersection(here, here + direction(start + sweep / 2), nxt, prv)
                assert hit is not None  # the bisector of a real triangle always meets the side
                foot = hit
            b.line(here, foot, LineStyle.DASHED)
            if item.kind == ConstructionKind.ALTITUDE:
                arm = max((nxt, prv), key=lambda p: distance(foot, p))
                b.right_angle(foot, here, arm, b.style.right_angle_size)
            away = (foot - here).unit()
        if item.foot_label:
            text = b.plain_text(item.foot_label)
            centre = beside(foot, away, text, b.style.label_gap)
            b.labels.append(Text(text, centre))


def _exterior_angles(b: _Builder, shape: Triangle) -> None:
    for number, item in enumerate(shape.exterior_angles):
        here = shape.points[item.vertex]
        previous, following = shape.points[item.vertex - 1], shape.points[(item.vertex + 1) % 3]
        source, other = (previous, following) if item.extend_previous else (following, previous)
        end = here + (here - source).unit() * item.length
        b.line(here, end)
        mark = item.mark
        if mark.radius is None:
            # A smaller arc than the interior one, so the two do not read as a semicircle.
            mark = replace(mark, radius=b.style.arc_radius * 0.75)
        _angle(b, f"{shape.id}/exterior/{number}", here, end, other, mark, [])


def _notes(b: _Builder, diagram: Diagram) -> None:
    drawn = [*b.fills, *b.lines, *b.labels]
    area = bounds_of(drawn, b.style.line_width)
    below = area.bottom - b.style.label_gap * 2
    for number, note in enumerate(diagram.notes):
        if not note.text:
            continue
        text = b.plain_text(note.text)
        if note.position is None:
            below -= b.style.font_size * 0.6
            centre = Point((area.left + area.right) / 2, below)
            below -= b.style.font_size * 0.7
        else:
            centre = note.position
        b.labels.append(Text(text, centre, key=f"note/{number}"))
