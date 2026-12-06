"""Gentle checks on a diagram: do the labels agree with the drawing, and do angles add up?

Nothing here blocks an edit. Each problem is an `Issue` the user can read, and some can be
fixed with one click (redraw the shape to match, or add "Not drawn to scale").
"""

import re
from dataclasses import dataclass
from enum import StrEnum

from geostudio.i18n import tr
from geostudio.model.document import Diagram
from geostudio.model.formatting import format_number, parse_number
from geostudio.model.geometry import distance
from geostudio.model.shapes import (
    AngleSetup,
    AngleSetupKind,
    Circle,
    ElementKind,
    ParallelSet,
    Polygon,
    Triangle,
)

NOT_TO_SCALE = "Not drawn to scale"
NOT_TO_SCALE_TEXTS = {NOT_TO_SCALE.lower(), tr(NOT_TO_SCALE, "af").lower()}
LENGTH_TOLERANCE = 0.01  # fraction of the labelled length
MIN_LENGTH_ERROR = 0.3  # mm
ANGLE_TOLERANCE = 0.6  # degrees

_LENGTH = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*(cm|mm)\s*$")
_ANGLE = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*°\s*$")


class IssueKind(StrEnum):
    """What went wrong, which decides the fixes on offer."""

    SIDE_LENGTH = "side_length"
    ANGLE_SIZE = "angle_size"
    ANGLE_SUM = "angle_sum"
    TRIANGLE = "triangle"
    CIRCLE_LENGTH = "circle_length"  # not fixable by redrawing
    CIRCLE_ANGLE = "circle_angle"
    PARALLEL_ANGLE = "parallel_angle"


@dataclass(frozen=True)
class Issue:
    """One warning. `index` is the side or angle for the two that can be redrawn to match."""

    kind: IssueKind
    shape_id: str
    message: str
    index: int = -1

    @property
    def redrawable(self) -> bool:
        """Whether the shape can be changed to agree with its label."""
        return self.kind in (IssueKind.SIDE_LENGTH, IssueKind.ANGLE_SIZE)


def length_in_mm(label: str) -> float | None:
    """A label such as "7 cm" or "12,5 mm" as millimetres; None for anything else."""
    found = _LENGTH.match(label)
    if found is None:
        return None
    value = parse_number(found.group(1))
    return value * 10 if found.group(2) == "cm" else value


def angle_in_degrees(label: str) -> float | None:
    """A label such as "65°" as a number; None for variables, "?" and the like."""
    found = _ANGLE.match(label)
    return None if found is None else parse_number(found.group(1))


def is_drawn_to_scale_declared(diagram: Diagram) -> bool:
    """Whether the diagram already says it is not drawn to scale."""
    return any(note.text.strip().lower() in NOT_TO_SCALE_TEXTS for note in diagram.notes)


def check(diagram: Diagram) -> list[Issue]:
    """Every problem found. Empty when all is well or the diagram is marked not to scale."""
    issues: list[Issue] = []
    for shape in diagram.shapes:
        if isinstance(shape, Polygon):
            issues += _polygon(shape, diagram.decimal_separator)
        elif isinstance(shape, AngleSetup):
            issues += _setup(shape)
        elif isinstance(shape, Circle):
            issues += _circle(shape, diagram.decimal_separator)
        elif isinstance(shape, ParallelSet):
            issues += _parallels(shape, diagram.decimal_separator)
    if is_drawn_to_scale_declared(diagram):
        # The author has said sizes are not to be trusted; sums still must hold.
        return [i for i in issues if i.kind in (IssueKind.ANGLE_SUM, IssueKind.TRIANGLE)]
    return issues


def _names(shape: Polygon, i: int, j: int | None = None) -> str:
    first = shape.vertices[i].label or str(i + 1)
    if j is None:
        return first
    return first + (shape.vertices[j % shape.count].label or str((j % shape.count) + 1))


def _polygon(shape: Polygon, separator: str) -> list[Issue]:
    issues: list[Issue] = []
    labelled: list[float | None] = []
    for i in range(shape.count):
        wanted = length_in_mm(shape.sides[i].label)
        labelled.append(wanted)
        drawn = shape.side_length(i)
        if wanted is not None and abs(drawn - wanted) > max(
            MIN_LENGTH_ERROR, wanted * LENGTH_TOLERANCE
        ):
            text = (
                f"Side {_names(shape, i, i + 1)} is labelled {shape.sides[i].label.strip()} "
                f"but drawn {format_number(drawn / 10, 1, separator)} cm."
            )
            issues.append(Issue(IssueKind.SIDE_LENGTH, shape.id, text, i))

    sizes = [angle_in_degrees(mark.label) for mark in shape.angles[: shape.count]]
    for i, wanted in enumerate(sizes):
        if wanted is not None and abs(shape.angle(i) - wanted) > ANGLE_TOLERANCE:
            text = (
                f"Angle {_names(shape, i)} is labelled {shape.angles[i].label.strip()} "
                f"but drawn {format_number(shape.angle(i), 1, separator)}°."
            )
            issues.append(Issue(IssueKind.ANGLE_SIZE, shape.id, text, i))

    if all(size is not None for size in sizes):
        total = sum(s for s in sizes if s is not None)
        expected = 180 * (shape.count - 2)
        if abs(total - expected) > ANGLE_TOLERANCE:
            shown = format_number(total, 1, separator)
            text = f"The labelled angles add up to {shown}°, not {expected}°."
            issues.append(Issue(IssueKind.ANGLE_SUM, shape.id, text))

    if isinstance(shape, Triangle) and all(length is not None for length in labelled):
        a, b, c = sorted(length for length in labelled if length is not None)
        if a + b <= c:
            issues.append(
                Issue(
                    IssueKind.TRIANGLE,
                    shape.id,
                    "These side lengths cannot make a triangle: two sides must add up to more "
                    "than the third.",
                )
            )
    return issues


def _setup(shape: AngleSetup) -> list[Issue]:
    expected = {AngleSetupKind.ON_LINE: 180, AngleSetupKind.AT_POINT: 360}.get(shape.kind)
    if expected is None:
        return []
    sizes = [angle_in_degrees(mark.label) for mark in shape.angles[: shape.sector_count]]
    if not sizes or any(size is None for size in sizes):
        return []
    total = sum(s for s in sizes if s is not None)
    if abs(total - expected) <= ANGLE_TOLERANCE:
        return []
    where = "on a straight line" if expected == 180 else "round a point"
    text = f"The labelled angles {where} add up to {format_number(total)}°, not {expected}°."
    return [Issue(IssueKind.ANGLE_SUM, shape.id, text)]


def _circle(shape: Circle, separator: str) -> list[Issue]:
    """Labelled radii, diameters, chords and central angles against what is drawn."""
    issues: list[Issue] = []
    for element in shape.elements:
        drawn: float | None = None
        name = ""
        if element.kind == ElementKind.RADIUS:
            drawn, name = shape.radius, "radius"
        elif element.kind == ElementKind.DIAMETER:
            drawn, name = shape.radius * 2, "diameter"
        elif element.kind == ElementKind.CHORD:
            drawn = distance(shape.point_at(element.at[0]), shape.point_at(element.at[1]))
            name = "chord"
        wanted = length_in_mm(element.mark.label)
        off = (
            drawn is not None
            and wanted is not None
            and (abs(drawn - wanted) > max(MIN_LENGTH_ERROR, wanted * LENGTH_TOLERANCE))
        )
        if drawn is not None and off:
            shown = format_number(drawn / 10, 1, separator)
            text = f"The {name} is labelled {element.mark.label.strip()} but drawn {shown} cm."
            issues.append(Issue(IssueKind.CIRCLE_LENGTH, shape.id, text))
        if element.kind in (ElementKind.CENTRAL_ANGLE, ElementKind.SECTOR) and element.angles:
            sweep = (element.at[1] - element.at[0]) % 360
            size = angle_in_degrees(element.angles[0].label)
            if size is not None and abs(size - sweep) > ANGLE_TOLERANCE:
                text = (
                    f"The angle at the centre is labelled {element.angles[0].label.strip()} "
                    f"but drawn {format_number(sweep, 1, separator)}°."
                )
                issues.append(Issue(IssueKind.CIRCLE_ANGLE, shape.id, text))
    return issues


def _parallels(shape: ParallelSet, separator: str) -> list[Issue]:
    """Labelled angles at the crossings against the drawn transversal.

    Corresponding and alternate angles are equal and co-interior angles add up to 180°, so
    every angle is either the drawn angle or its supplement.
    """
    issues: list[Issue] = []
    for index, mark in enumerate(shape.angles):
        size = angle_in_degrees(mark.label)
        if size is None:
            continue
        drawn = shape.sector(index)[1]
        if abs(size - drawn) > ANGLE_TOLERANCE:
            text = (
                f"An angle between the parallel lines is labelled {mark.label.strip()} "
                f"but drawn {format_number(drawn, 1, separator)}°."
            )
            issues.append(Issue(IssueKind.PARALLEL_ANGLE, shape.id, text, index))
    return issues
