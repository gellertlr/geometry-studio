"""Snapping a dragged point to other objects, to the grid, and to whole angles."""

from dataclasses import dataclass
from enum import Enum

from geostudio.model.document import Diagram
from geostudio.model.editing import handles, segments
from geostudio.model.geometry import Point, distance, dot, project_onto_line
from geostudio.model.shapes import Circle, Shape


class SnapKind(Enum):
    """What a point snapped to, strongest first."""

    POINT = "point"
    LINE = "line"
    GRID = "grid"
    NONE = "none"


_PRIORITY = {SnapKind.POINT: 0, SnapKind.LINE: 1, SnapKind.GRID: 2, SnapKind.NONE: 3}


@dataclass
class SnapSettings:
    """What the user has switched on."""

    points: bool = True  # other objects' vertices, midpoints and lines
    grid: float = 0.0  # mm between grid lines; 0 is off
    angle: int = 1  # degrees; rotation turns in steps of this


@dataclass(frozen=True)
class Snap:
    """The outcome of snapping: where the point ended up and why."""

    point: Point
    kind: SnapKind = SnapKind.NONE


def snap_sites(diagram: Diagram, exclude: str) -> tuple[list[Point], list[tuple[Point, Point]]]:
    """Points and lines of every shape except `exclude` that a drag can snap to.

    The points are the handles, the middle of each straight piece and circle centres.
    A circle's edge is a snap site too, but `snap_point` handles it, as it is not straight.
    """
    points: list[Point] = []
    lines: list[tuple[Point, Point]] = []
    for shape in diagram.shapes:
        if shape.id == exclude:
            continue
        points.extend(handles(shape))
        if isinstance(shape, Circle):
            continue
        for start, end in segments(shape):
            points.append((start + end) * 0.5)
            lines.append((start, end))
    return points, lines


def snap_point(
    point: Point,
    settings: SnapSettings,
    diagram: Diagram,
    exclude: str,
    tolerance: float,
) -> Snap:
    """Snap `point` to the nearest point, else line, else grid position, within `tolerance`."""
    if settings.points:
        points, lines = snap_sites(diagram, exclude)
        near = [p for p in points if distance(p, point) <= tolerance]
        if near:
            return Snap(min(near, key=lambda p: distance(p, point)), SnapKind.POINT)
        best: Point | None = None
        for start, end in lines:
            foot = project_onto_line(point, start, end)
            along = dot(foot - start, end - start)
            on_piece = 0 <= along <= dot(end - start, end - start)
            closer = best is None or distance(foot, point) < distance(best, point)
            if on_piece and distance(foot, point) <= tolerance and closer:
                best = foot
        for circle in diagram.shapes:
            if not isinstance(circle, Circle) or circle.id == exclude:
                continue
            away = distance(point, circle.middle)
            if away > 0 and abs(away - circle.radius) <= tolerance:
                rim = circle.middle + (point - circle.middle) * (circle.radius / away)
                if best is None or distance(rim, point) < distance(best, point):
                    best = rim
        if best is not None:
            return Snap(best, SnapKind.LINE)
    if settings.grid > 0:
        step = settings.grid
        return Snap(
            Point(round(point.x / step) * step, round(point.y / step) * step), SnapKind.GRID
        )
    return Snap(point)


def snap_move(
    shape: Shape,
    delta: Point,
    settings: SnapSettings,
    diagram: Diagram,
    tolerance: float,
) -> tuple[Point, Snap]:
    """Adjust a whole-shape move so one of its points lands on a snap site.

    Returns the corrected move and the snap that was used.
    """
    best: tuple[float, Point, Snap] | None = None
    for handle in handles(shape):
        moved = handle + delta
        snap = snap_point(moved, settings, diagram, shape.id, tolerance)
        if snap.kind == SnapKind.NONE:
            continue
        cost = distance(snap.point, moved) + 1000 * _PRIORITY[snap.kind]
        if best is None or cost < best[0]:
            best = (cost, snap.point - handle, snap)
    if best is None:
        return delta, Snap(Point(0, 0))
    return best[1], best[2]


def snap_turn(degrees: float, settings: SnapSettings) -> float:
    """A turn rounded to the angle step."""
    step = max(1, settings.angle)
    return round(degrees / step) * step
