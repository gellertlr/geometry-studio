"""Draws angle setups, parallel lines and single lines."""

from dataclasses import replace

from geostudio.model.annotations import AngleMark, AngleStyle, SideMark, VertexMark
from geostudio.model.geometry import Point, direction
from geostudio.model.shapes import (
    AngleSetup,
    AngleSetupKind,
    LineKind,
    LineShape,
    ParallelSet,
)
from geostudio.render.builder import Builder


def _end_label(b: Builder, mark: VertexMark, at: Point, away: Point, key: str) -> None:
    if mark.dot:
        b.dot(at)
    if mark.label:
        b.point_label(mark.label, at, away, mark.italic, mark.offset, key)


def _marked(mark: AngleMark) -> bool:
    return mark.style != AngleStyle.NONE


def draw_angle_setup(b: Builder, setup: AngleSetup) -> None:
    """Rays, angle marks and point labels."""
    vertex = setup.vertex
    for i, ray in enumerate(setup.rays):
        end = setup.ray_end(i)
        # The two arms of a full revolution lie on top of each other: draw them once.
        b.line(vertex, end, ray.mark.line_style)
        if ray.arrow:
            b.arrow_head(end, end - vertex)
        outward = (end - vertex).unit().perpendicular()
        if outward.y < 0:
            outward = -outward
        b.side_marks(vertex, end, outward, ray.mark, f"{setup.id}/ray/{i}", position=0.65)

    count = setup.sector_count
    for i, mark in enumerate(setup.angles):
        start, sweep = setup.sector(i)
        # Neighbouring arcs of one radius look like a single curve, so alternate the radius.
        if (
            mark.radius is None
            and i % 2 == 1
            and mark.style in (AngleStyle.ARC, AngleStyle.AUTO)
            and (_marked(setup.angles[i - 1]) or _marked(setup.angles[(i + 1) % count]))
        ):
            mark = replace(mark, radius=b.style.arc_radius * 1.25)
        reach = min(setup.rays[i].length, setup.rays[(i + 1) % len(setup.rays)].length)
        b.angle(f"{setup.id}/angle/{i}", vertex, start, sweep, reach, mark, [])

    full_turn = setup.kind == AngleSetupKind.SINGLE and setup.sector(0)[1] >= 360
    for i, ray in enumerate(setup.rays):
        if full_turn and i == 1:
            continue
        end = setup.ray_end(i)
        _end_label(b, ray.end, end, end - vertex, f"{setup.id}/end/{i}")
    _end_label(
        b, setup.vertex_mark, vertex, direction(_clear_heading(setup)), f"{setup.id}/vertex/0"
    )


def _clear_heading(setup: AngleSetup) -> float:
    """Direction from the vertex that is least cluttered by rays and angle marks."""
    gaps = []
    ordered = sorted(ray.heading % 360 for ray in setup.rays)
    for i, start in enumerate(ordered):
        width = (ordered[(i + 1) % len(ordered)] - start) % 360 or 360
        middle = start + width / 2
        busy = any(
            _marked(mark) and (middle - setup.sector(n)[0]) % 360 < setup.sector(n)[1]
            for n, mark in enumerate(setup.angles)
        )
        # Prefer unmarked gaps, then wide ones, then those below the vertex.
        gaps.append((not busy, round(width), -direction(middle).y, middle))
    return max(gaps)[3]


def draw_parallels(b: Builder, shape: ParallelSet) -> None:
    """Lines with their arrows, angle marks and labels."""
    along, across = shape.along(), shape.across()
    # The same place on every line, towards the end further from the crossings.
    reach = (
        sum((shape.crossing(i) - shape.line_ends(i)[0]).length for i in range(shape.count))
        / shape.count
    )
    arrow_position = 0.84 if reach <= shape.length / 2 else 0.16
    for i in range(shape.count + 1):
        start, end = shape.line_ends(i)
        mark: SideMark = shape.lines[i]
        b.line(start, end, mark.line_style)
        if i < shape.count:
            if shape.arrows and not mark.arrows:
                mark = replace(mark, arrows=shape.arrows)
            position = arrow_position
            outward = along.perpendicular()
        else:
            position = 0.5
            outward = across.perpendicular()
        b.side_marks(start, end, outward, mark, f"{shape.id}/line/{i}", position)

    for i, angle in enumerate(shape.angles):
        start_at, sweep = shape.sector(i)
        if shape.show_values and angle.style != AngleStyle.NONE:
            angle = replace(angle, show_value=True)
        reach = min(shape.length / 3, shape.spacing)
        b.angle(f"{shape.id}/angle/{i}", shape.crossing(i // 4), start_at, sweep, reach, angle, [])

    for i in range(shape.count + 1):
        start, end = shape.line_ends(i)
        heading = along if i < shape.count else across
        _end_label(b, shape.ends[2 * i], start, -heading, f"{shape.id}/end/{2 * i}")
        _end_label(b, shape.ends[2 * i + 1], end, heading, f"{shape.id}/end/{2 * i + 1}")
    for i, name in enumerate(shape.crossings):
        # In the wider angle, where there is most room.
        wide = 1 if shape.transversal < 90 else 0
        start_at, sweep = shape.sector(4 * i + wide)
        away = direction(start_at + sweep / 2)
        _end_label(b, name, shape.crossing(i), away, f"{shape.id}/cross/{i}")


def draw_line(b: Builder, shape: LineShape) -> None:
    """A segment, ray or line. A ray or line runs a little past its named points."""
    start, end = shape.start, shape.end
    along = (end - start).unit()
    extra = b.style.arrow_size * 3
    first = start - along * extra if shape.kind == LineKind.LINE else start
    last = end + along * extra if shape.kind != LineKind.SEGMENT else end
    b.line(first, last, shape.mark.line_style)
    if shape.kind != LineKind.SEGMENT:
        b.arrow_head(last, along)
    if shape.kind == LineKind.LINE:
        b.arrow_head(first, -along)
    above = along.perpendicular()
    if above.y < 0:
        above = -above
    b.side_marks(start, end, above, shape.mark, f"{shape.id}/line/0")
    below = -above
    for i, (point, mark) in enumerate(zip((start, end), shape.ends, strict=True)):
        outward = -along if i == 0 else along
        # Beside the line where it carries on, beyond the end where it stops.
        carries_on = shape.kind == LineKind.LINE or (shape.kind == LineKind.RAY and i == 1)
        _end_label(b, mark, point, below if carries_on else outward, f"{shape.id}/end/{i}")
