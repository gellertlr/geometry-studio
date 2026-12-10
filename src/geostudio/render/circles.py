"""Draws circles and their features."""

from dataclasses import replace

from geostudio.model.annotations import AngleStyle
from geostudio.model.formatting import format_length
from geostudio.model.geometry import Point, direction, distance, interior_arc, midpoint
from geostudio.model.shapes import Circle, CircleElement, ElementKind
from geostudio.render.builder import Builder
from geostudio.render.labels import beside
from geostudio.render.primitives import Arc, Ring


def arc_points(circle: Circle, start: float, sweep: float) -> list[Point]:
    """Points along an arc, close enough together to shade as a polygon."""
    steps = max(2, int(sweep / 3))
    return [circle.point_at(start + sweep * k / steps) for k in range(steps + 1)]


def _span(element: CircleElement) -> tuple[float, float]:
    """(start, sweep) anticlockwise from the element's first point to its second."""
    return element.at[0], (element.at[1] - element.at[0]) % 360


def draw_circle(b: Builder, circle: Circle) -> None:
    """The circle, each feature, then point labels and the centre."""
    centre = circle.middle
    # Shading goes under everything.
    for element in circle.elements:
        if element.kind in (ElementKind.SECTOR, ElementKind.SEGMENT):
            rim = arc_points(circle, *_span(element))
            region = [centre, *rim] if element.kind == ElementKind.SECTOR else rim
            b.shade(region, element.shading)
    if circle.show_circle:
        b.lines.append(Ring(centre, circle.radius))

    spokes: list[float] = []  # directions of lines leaving the centre
    for number, element in enumerate(circle.elements):
        spokes += _element(b, circle, number, element)

    # Point labels, once per position.
    labelled: list[Point] = []
    for number, element in enumerate(circle.elements):
        for i, (angle, mark) in enumerate(zip(element.at, element.points, strict=True)):
            at = circle.point_at(angle)
            if mark.dot:
                b.dot(at)
            if mark.label and all(distance(at, other) > 0.5 for other in labelled):
                key = f"{circle.id}/point{number}/{i}"
                b.point_label(mark.label, at, at - centre, mark.italic, mark.offset, key)
                labelled.append(at)

    mark = circle.centre_mark
    if circle.show_centre and mark.dot:
        b.dot(centre)
    if circle.show_centre and mark.label:
        away = direction(_widest_gap(spokes))
        b.point_label(mark.label, centre, away, mark.italic, mark.offset, f"{circle.id}/centre/0")


def _widest_gap(spokes: list[float]) -> float:
    """Direction furthest from every line through the centre."""
    if not spokes:
        return 225.0
    angles = sorted(s % 360 for s in spokes)
    gaps = [((angles[(i + 1) % len(angles)] - a) % 360 or 360, a) for i, a in enumerate(angles)]
    width, start = max(gaps, key=lambda g: (round(g[0], 3), g[1]))
    return start + width / 2


def _element(b: Builder, circle: Circle, number: int, element: CircleElement) -> list[float]:
    """Draw one feature and return the directions of any lines it draws from the centre."""
    centre, radius = circle.middle, circle.radius
    kind, mark = element.kind, element.mark
    rim = [circle.point_at(t) for t in element.at]
    key = f"{circle.id}/element{number}/0"

    def segment(a: Point, c: Point, outward: Point) -> None:
        b.line(a, c, mark.line_style)
        b.side_marks(a, c, outward, mark, key)

    def spoke(point: Point) -> None:
        b.line(centre, point, mark.line_style)

    def away_from_centre(a: Point, c: Point) -> Point:
        normal = (c - a).unit().perpendicular()
        offset = midpoint(a, c) - centre
        if normal.x * offset.x + normal.y * offset.y < 0:
            return -normal
        return normal

    def centre_angle(first: float, sweep: float) -> None:
        if element.angles:
            a, c = circle.point_at(first), circle.point_at(first + sweep)
            outline = [centre, a, c] if sweep < 180 else []
            b.angle(
                f"{circle.id}/angle{number}/0",
                centre,
                first,
                sweep,
                radius,
                element.angles[0],
                outline,
            )

    if kind == ElementKind.RADIUS:
        upper = (rim[0] - centre).unit().perpendicular()
        if upper.y < 0:
            upper = -upper
        segment(centre, rim[0], upper)
        return [element.at[0]]
    if kind == ElementKind.DIAMETER:
        other = centre * 2 - rim[0]
        upper = (rim[0] - centre).unit().perpendicular()
        if upper.y < 0:
            upper = -upper
        b.line(other, rim[0], mark.line_style)
        # Label one half so that it does not sit on the centre.
        label = mark.label
        if not label and mark.show_value:
            label = format_length(radius * 2, b.separator, b.whole)
        if label:
            b.along_label(
                label, midpoint(centre, rim[0]), (rim[0] - other).unit(), upper, mark, 0.0, key
            )
        # Equal-side marks on a diameter go on its two halves, which are radii.
        if mark.ticks:
            only_ticks = replace(mark, label="", show_value=False, arrows=0, midpoint_dot=False)
            only_ticks = replace(only_ticks, midpoint_label="")
            b.side_marks(other, centre, upper, only_ticks, key)
            b.side_marks(centre, rim[0], upper, only_ticks, key)
        return [element.at[0], element.at[0] + 180]
    if kind == ElementKind.CHORD:
        segment(rim[0], rim[1], away_from_centre(rim[0], rim[1]))
        return []
    if kind == ElementKind.TANGENT:
        contact = rim[0]
        radial = (contact - centre).unit()
        along = radial.perpendicular()
        a, c = contact - along * element.length, contact + along * element.length
        b.line(a, c, mark.line_style)
        if mark.label:
            end = max((a, c), key=lambda p: (round(p.x, 3), p.y))
            b.along_label(mark.label, midpoint(contact, end), along, radial, mark, 0.0, key)
        if element.show_radius:
            b.line(centre, contact)
            b.right_angle(contact, centre, c, b.style.right_angle_size)
            return [element.at[0]]
        return []
    if kind == ElementKind.ARC:
        start, sweep = _span(element)
        if not circle.show_circle:
            b.lines.append(Arc(centre, radius, start, sweep, dash=b.dash(mark.line_style)))
        if mark.label:
            middle = circle.point_at(start + sweep / 2)
            text = b.maths_text(mark.label)
            position = beside(middle, middle - centre, text, b.style.label_gap)
            b.label(text, position + mark.offset, key=key)
        return []
    if kind == ElementKind.SECTOR:
        start, sweep = _span(element)
        for point in rim:
            spoke(point)
        b.side_marks(centre, rim[0], -(rim[0] - centre).unit().perpendicular(), mark, key)
        if mark.ticks:  # the other radius is equal to the first
            only_ticks = replace(mark, label="", show_value=False, arrows=0, midpoint_dot=False)
            only_ticks = replace(only_ticks, midpoint_label="")
            b.side_marks(centre, rim[1], (rim[1] - centre).unit().perpendicular(), only_ticks, key)
        if not circle.show_circle:
            b.lines.append(Arc(centre, radius, start, sweep))
        centre_angle(start, sweep)
        return list(element.at)
    if kind == ElementKind.SEGMENT:
        start, sweep = _span(element)
        segment(rim[0], rim[1], away_from_centre(rim[0], rim[1]))
        if not circle.show_circle:
            b.lines.append(Arc(centre, radius, start, sweep))
        return []
    if kind == ElementKind.CENTRAL_ANGLE:
        start, sweep = _span(element)
        for point in rim:
            spoke(point)
        centre_angle(start, sweep)
        return list(element.at)
    if kind == ElementKind.INSCRIBED_ANGLE:
        first, vertex, last = rim
        b.line(vertex, first, mark.line_style)
        b.line(vertex, last, mark.line_style)
        start, sweep = interior_arc(vertex, first, last)
        reach = min(distance(vertex, first), distance(vertex, last))
        b.angle(
            f"{circle.id}/angle{number}/0",
            vertex,
            start,
            sweep,
            reach,
            element.angles[0],
            [first, vertex, last],
        )
        return []
    # Cyclic quadrilateral: corners in the order given.
    for i, point in enumerate(rim):
        following, previous = rim[(i + 1) % 4], rim[i - 1]
        b.line(point, following, mark.line_style)
        corner = element.angles[i]
        if corner.style != AngleStyle.NONE or corner.label or corner.show_value:
            start, sweep = interior_arc(point, following, previous)
            reach = min(distance(point, following), distance(point, previous))
            b.angle(f"{circle.id}/angle{number}/{i}", point, start, sweep, reach, corner, rim)
    return []
