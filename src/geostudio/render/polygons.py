"""Draws triangles, quadrilaterals and regular polygons."""

from dataclasses import replace

from geostudio.model.annotations import AngleStyle, ConstructionKind, LineStyle
from geostudio.model.geometry import (
    Point,
    direction,
    distance,
    dot,
    heading,
    interior_arc,
    line_intersection,
    midpoint,
    project_onto_line,
)
from geostudio.model.shapes import Polygon, Quadrilateral, RegularPolygon, Triangle
from geostudio.render.builder import Builder
from geostudio.render.labels import beside


def draw_polygon(b: Builder, shape: Polygon) -> None:
    """Sides, angles, extras and corner labels."""
    points = shape.points
    b.shade(points, shape.shading)
    orientation = shape.orientation()
    for i, mark in enumerate(shape.sides):
        start, end = shape.side_ends(i)
        b.line(start, end, mark.line_style)
        outward = -(end - start).unit().perpendicular() * orientation
        b.side_marks(start, end, outward, mark, f"{shape.id}/side/{i}")
    for i, angle in enumerate(shape.angles):
        start_at, sweep = shape.interior(i)
        reach = min(shape.side_length(i), shape.side_length(i - 1))
        b.angle(f"{shape.id}/angle/{i}", points[i], start_at, sweep, reach, angle, points)
    if isinstance(shape, Triangle):
        _constructions(b, shape)
    elif isinstance(shape, Quadrilateral):
        _diagonals(b, shape)
    elif isinstance(shape, RegularPolygon):
        _centre(b, shape)
    _exterior_angles(b, shape)
    _vertex_marks(b, shape)


def _vertex_marks(b: Builder, shape: Polygon) -> None:
    points, count = shape.points, shape.count
    for i, mark in enumerate(shape.vertices):
        here = points[i]
        if mark.dot:
            b.dot(here)
        if not mark.label:
            continue
        # Outwards, opposite the interior angle's bisector.
        start, sweep = shape.interior(i)
        away = -direction(start + sweep / 2)
        # An extended side runs out of this vertex, so step to the other side of it.
        for exterior in shape.exterior_angles:
            if exterior.vertex == i:
                kept = points[(i + 1) % count] if exterior.extend_previous else points[i - 1]
                away = away - (kept - here).unit()
        b.point_label(mark.label, here, away, mark.italic, mark.offset, f"{shape.id}/vertex/{i}")


def _exterior_angles(b: Builder, shape: Polygon) -> None:
    for number, item in enumerate(shape.exterior_angles):
        here = shape.points[item.vertex]
        previous = shape.points[item.vertex - 1]
        following = shape.points[(item.vertex + 1) % shape.count]
        source, other = (previous, following) if item.extend_previous else (following, previous)
        end = here + (here - source).unit() * item.length
        b.line(here, end)
        mark = item.mark
        if mark.radius is None:
            # A smaller arc than the interior one, so the two do not read as a semicircle.
            mark = replace(mark, radius=b.style.arc_radius * 0.75)
        start, sweep = interior_arc(here, end, other)
        reach = min(distance(here, end), distance(here, other))
        b.angle(f"{shape.id}/exterior/{number}", here, start, sweep, reach, mark, [])


def _constructions(b: Builder, shape: Triangle) -> None:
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
            b.label(text, beside(foot, away, text, b.style.label_gap))


def _diagonals(b: Builder, shape: Quadrilateral) -> None:
    a, second, c, d = shape.points
    for shown, (start, end) in zip(shape.diagonals, ((a, c), (second, d)), strict=True):
        if shown:
            b.line(start, end, shape.diagonal_style)
    if not (shape.intersection_dot or shape.intersection_label):
        return
    crossing = line_intersection(a, c, second, d)
    if crossing is None:
        return
    if shape.intersection_dot:
        b.dot(crossing)
    if shape.intersection_label:
        # Between two of the half-diagonals, towards the side AB or whatever lies below.
        halves = sorted(((p - crossing).unit() for p in shape.points), key=lambda v: (v.y, v.x))
        away = halves[0] + halves[1]
        if away.length < 0.1:
            away = Point(0.0, -1.0)
        b.point_label(shape.intersection_label, crossing, away, False, Point(0, 0), "")


def _centre(b: Builder, shape: RegularPolygon) -> None:
    centre = shape.centre()
    for point, shown in zip(shape.points, shape.radii, strict=True):
        if shown:
            b.line(centre, point)
    for first_number, second_number in shape.radius_gaps():
        mark = shape.central_angles[first_number]
        if mark.style == AngleStyle.NONE and not mark.label and not mark.show_value:
            continue
        first, second = shape.points[first_number], shape.points[second_number]
        start = heading(first - centre)
        sweep = shape.gap_sweep(first_number, second_number)
        outline = [centre, first, second] if sweep < 180 else []
        b.angle(
            f"{shape.id}/central/{first_number}",
            centre,
            start,
            sweep,
            distance(centre, first),
            mark,
            outline,
        )
    if shape.show_centre:
        b.dot(centre)
    if shape.centre_label:
        # Towards the lowest side, leaving the first side free for the central angle.
        lowest = min(
            (midpoint(*shape.side_ends(i)) for i in range(1, shape.count)),
            key=lambda m: (round(m.y, 3), m.x),
        )
        text = b.plain_text(shape.centre_label)
        gap = b.style.label_gap * (2.5 if shape.show_radii else 1.0)
        b.label(text, beside(centre, lowest - centre, text, gap))
