"""Editing rules for angle setups, parallel lines and single lines."""

import math
from enum import StrEnum

from geostudio.model.annotations import AngleMark, AngleStyle
from geostudio.model.constraints import ConstraintError
from geostudio.model.geometry import Point, dot, heading
from geostudio.model.shapes import (
    AngleSetup,
    AngleSetupKind,
    AngleType,
    ParallelSet,
    Ray,
)

MIN_GAP = 5.0  # smallest angle left between neighbouring rays
MIN_LENGTH = 5.0  # mm
MIN_TRANSVERSAL = 15.0  # degrees away from parallel

# Allowed sizes of a single angle of each type.
TYPE_RANGES: dict[AngleType, tuple[float, float]] = {
    AngleType.ACUTE: (1, 89),
    AngleType.RIGHT: (90, 90),
    AngleType.OBTUSE: (91, 179),
    AngleType.STRAIGHT: (180, 180),
    AngleType.REFLEX: (181, 359),
    AngleType.REVOLUTION: (360, 360),
}
TYPE_DEFAULTS: dict[AngleType, float] = {
    AngleType.ACUTE: 45,
    AngleType.RIGHT: 90,
    AngleType.OBTUSE: 125,
    AngleType.STRAIGHT: 180,
    AngleType.REFLEX: 250,
    AngleType.REVOLUTION: 360,
}


# Angle setups ------------------------------------------------------------------------


MIN_SINGLE = 1.0  # smallest single angle, degrees
RIGHT_TOLERANCE = 0.05  # how close to 90° still counts as a right angle


def angle_type_of(degrees: float) -> AngleType:
    """What a single angle of this size is called."""
    if abs(degrees - 90) <= RIGHT_TOLERANCE:
        return AngleType.RIGHT
    if abs(degrees - 180) <= RIGHT_TOLERANCE:
        return AngleType.STRAIGHT
    if degrees >= 360 - RIGHT_TOLERANCE:
        return AngleType.REVOLUTION
    if degrees < 90:
        return AngleType.ACUTE
    return AngleType.OBTUSE if degrees < 180 else AngleType.REFLEX


def single_size(setup: AngleSetup) -> float:
    """Size of a single angle in degrees. A full turn is 360 rather than 0."""
    return setup.sector(0)[1]


def sync_single(setup: AngleSetup) -> None:
    """Make a single angle's type and mark follow its size.

    The automatic mark is the little square at 90° and an arc at any other size. A plain arc
    the user chose stays an arc, and an angle with no mark stays without one; an explicit
    right-angle mark becomes automatic when the size moves away from 90°.
    """
    if setup.kind != AngleSetupKind.SINGLE:
        return
    size = single_size(setup)
    setup.angle_type = angle_type_of(size)
    mark = setup.angles[0]
    if mark.style == AngleStyle.RIGHT:  # a square no longer fits once the size changes
        mark.style = AngleStyle.AUTO


def set_angle_type(setup: AngleSetup, angle_type: AngleType) -> None:
    """Give a single angle the usual size for a type. The type then follows the size."""
    setup.angle_type = angle_type
    setup.rays[1].heading = (setup.rays[0].heading + TYPE_DEFAULTS[angle_type]) % 360
    sync_single(setup)


def move_ray(setup: AngleSetup, index: int, target: Point) -> None:
    """Drag the end of ray `index`, keeping the setup's defining properties."""
    arm = target - setup.vertex
    if arm.length < MIN_LENGTH:
        return
    wanted = float(round(heading(arm))) % 360
    ray = setup.rays[index]
    kind = setup.kind

    if kind == AngleSetupKind.PERPENDICULAR:
        _turn_all(setup, wanted - ray.heading)
    elif kind == AngleSetupKind.VERTICALLY_OPPOSITE:
        _move_crossing_line(setup, index, wanted)
    elif kind == AngleSetupKind.SINGLE:
        if index == 0:
            _turn_all(setup, wanted - ray.heading)
        else:
            size = (wanted - setup.rays[0].heading) % 360
            if size < MIN_SINGLE:  # dragged onto the first arm: keep a small gap
                size = MIN_SINGLE if size < 180 else 360 - MIN_SINGLE
            ray.heading = (setup.rays[0].heading + size) % 360
            setup.rays[index].length = arm.length
            sync_single(setup)
            return
    elif kind == AngleSetupKind.ON_LINE and index in (0, len(setup.rays) - 1):
        _turn_all(setup, wanted - ray.heading)
    else:
        _move_between(setup, index, wanted)
    setup.rays[index].length = arm.length


def _turn_all(setup: AngleSetup, degrees: float) -> None:
    for ray in setup.rays:
        ray.heading = (ray.heading + degrees) % 360


def _move_crossing_line(setup: AngleSetup, index: int, wanted: float) -> None:
    mate, other = (index + 2) % 4, (index + 1) % 4
    # The other line stays where it is; do not let the two lines close up or cross over.
    previous = setup.rays[(index - 1) % 4].heading
    span = (setup.rays[other].heading - previous) % 360
    position = (wanted - previous) % 360
    if MIN_GAP <= position <= span - MIN_GAP:
        setup.rays[index].heading = wanted
        setup.rays[mate].heading = (wanted + 180) % 360


def _move_between(setup: AngleSetup, index: int, wanted: float) -> None:
    count = len(setup.rays)
    if count < 3:
        setup.rays[index].heading = wanted
        return
    previous = setup.rays[(index - 1) % count].heading
    span = (setup.rays[(index + 1) % count].heading - previous) % 360 or 360
    position = (wanted - previous) % 360
    if MIN_GAP <= position <= span - MIN_GAP:
        setup.rays[index].heading = wanted


def set_sector(setup: AngleSetup, index: int, degrees: float) -> None:
    """Type a new size for one angle."""
    kind = setup.kind
    if kind == AngleSetupKind.PERPENDICULAR:
        raise ConstraintError("Perpendicular lines always meet at 90°.")
    if kind == AngleSetupKind.SINGLE:
        if not MIN_SINGLE - 1e-9 <= degrees <= 360 + 1e-9:
            raise ConstraintError("The angle must be between 1° and 360°.")
        setup.rays[1].heading = (setup.rays[0].heading + degrees) % 360
        sync_single(setup)
        return
    if kind == AngleSetupKind.VERTICALLY_OPPOSITE:
        if not MIN_GAP <= degrees <= 180 - MIN_GAP:
            raise ConstraintError("This angle must be between 5° and 175°.")
        angle = degrees if index % 2 == 0 else 180 - degrees
        start = setup.rays[0].heading
        setup.rays[1].heading = (start + angle) % 360
        setup.rays[3].heading = (start + angle + 180) % 360
        return

    # The neighbouring angle gives or takes the difference.
    count = len(setup.rays)
    sectors = setup.sector_count
    wraps = index + 1 < sectors or kind == AngleSetupKind.AT_POINT
    neighbour = (index + 1) % sectors if wraps else index - 1
    total = setup.sector(index)[1] + setup.sector(neighbour)[1]
    if not MIN_GAP <= degrees <= total - MIN_GAP:
        raise ConstraintError(f"This angle must be between 5° and {total - MIN_GAP:.0f}°.")
    if neighbour == (index + 1) % count:
        ray = setup.rays[(index + 1) % count]
        ray.heading = (setup.rays[index].heading + degrees) % 360
    else:
        setup.rays[index].heading = (setup.rays[(index + 1) % count].heading - degrees) % 360


def add_ray(setup: AngleSetup) -> None:
    """Split the largest angle with a new ray (on a line or at a point only)."""
    if setup.kind not in (AngleSetupKind.ON_LINE, AngleSetupKind.AT_POINT):
        raise ConstraintError("Rays cannot be added to this arrangement.")
    largest = max(range(setup.sector_count), key=lambda i: setup.sector(i)[1])
    start, sweep = setup.sector(largest)
    if sweep < 2 * MIN_GAP:
        raise ConstraintError("There is no room for another ray.")
    length = setup.rays[largest].length
    setup.rays.insert(largest + 1, Ray((start + sweep / 2) % 360, length))
    mark = AngleMark(style=setup.angles[largest].style)
    setup.angles.insert(largest + 1, mark)


def remove_ray(setup: AngleSetup, index: int) -> None:
    """Remove a ray, merging the angles on either side of it."""
    if setup.kind == AngleSetupKind.ON_LINE:
        if index in (0, len(setup.rays) - 1) or len(setup.rays) <= 3:
            raise ConstraintError("A straight line needs its two ends and at least one ray.")
    elif setup.kind != AngleSetupKind.AT_POINT or len(setup.rays) <= 3:
        raise ConstraintError("Angles around a point need at least three rays.")
    del setup.rays[index]
    del setup.angles[index]


def flip_setup(setup: AngleSetup, horizontal: bool) -> None:
    """Mirror an angle setup, keeping the rays in anticlockwise order."""
    for ray in setup.rays:
        ray.heading = ((180 - ray.heading) if horizontal else -ray.heading) % 360
    setup.rays.reverse()
    count = len(setup.rays)
    old = list(setup.angles)
    sectors = len(old)
    if sectors == count:
        setup.angles = [old[(count - 2 - i) % count] for i in range(count)]
    else:
        setup.angles = old[::-1]


# Parallel lines ----------------------------------------------------------------------


class PairKind(StrEnum):
    """Named pairs of angles between parallel lines."""

    CORRESPONDING = "corresponding"
    ALTERNATE = "alternate"
    CO_INTERIOR = "co_interior"


PAIR_NAMES = {
    PairKind.CORRESPONDING: "Corresponding angles",
    PairKind.ALTERNATE: "Alternate angles",
    PairKind.CO_INTERIOR: "Co-interior angles",
}


def pair_options(kind: PairKind) -> int:
    """How many different pairs of this kind two lines have."""
    return 4 if kind == PairKind.CORRESPONDING else 2


def pair_indices(kind: PairKind, option: int, lines: int = 2) -> list[int]:
    """Angle indices making up a pair, using the first two lines.

    Corresponding angles are marked on every line, so three lines give three angles.
    """
    option %= pair_options(kind)
    if kind == PairKind.CORRESPONDING:
        return [4 * line + option for line in range(lines)]
    # The interior angles are quadrants 2 and 3 of the upper line, 0 and 1 of the lower.
    if kind == PairKind.ALTERNATE:
        return list([(2, 4), (3, 5)][option])
    return list([(3, 4), (2, 5)][option])


def mark_pair(parallels: ParallelSet, kind: PairKind, option: int) -> None:
    """Replace all angle marks with arcs on one pair."""
    parallels.angles = [AngleMark() for _ in range(4 * parallels.count)]
    for number, index in enumerate(pair_indices(kind, option, parallels.count)):
        # Co-interior angles are supplementary, not equal, so they get different arcs.
        arcs = number + 1 if kind == PairKind.CO_INTERIOR else 1
        parallels.angles[index] = AngleMark(style=AngleStyle.AUTO, arcs=arcs)


def parallel_handles(parallels: ParallelSet) -> list[Point]:
    """Move, rotate-and-stretch, transversal angle and spacing handles."""
    return [
        parallels.middle,
        parallels.line_ends(0)[1],
        parallels.line_ends(parallels.count)[1],
        parallels.line_ends(parallels.count - 1)[0],
    ]


def move_parallel_handle(parallels: ParallelSet, index: int, target: Point) -> None:
    """Drag one of `parallel_handles`."""
    arm = target - parallels.middle
    if index == 0:
        parallels.middle = target
    elif index == 1:
        # The right-hand end of the top line: turn the figure and set the length.
        height = parallels.offset(0)
        half = math.sqrt(max(arm.length**2 - height**2, 0.0))
        if half * 2 >= MIN_LENGTH:
            parallels.length = half * 2
            lean = heading(Point(half, height))  # heading of that end when not rotated
            parallels.rotation = float(round(heading(arm) - lean)) % 360
    elif index == 2:
        local = arm.rotated(-parallels.rotation)
        if local.y > 0:
            angle = float(round(heading(local)))
            parallels.transversal = min(max(angle, MIN_TRANSVERSAL), 180 - MIN_TRANSVERSAL)
    else:
        below = -dot(arm, parallels.along().perpendicular())
        parallels.spacing = max(MIN_LENGTH, 2 * below / (parallels.count - 1))


def set_transversal(parallels: ParallelSet, degrees: float) -> None:
    """Type the angle between the transversal and the parallel lines."""
    if not MIN_TRANSVERSAL <= degrees <= 180 - MIN_TRANSVERSAL:
        raise ConstraintError("The angle must be between 15° and 165°.")
    parallels.transversal = degrees


def set_parallel_angle(parallels: ParallelSet, index: int, degrees: float) -> None:
    """Type the size of one of the angles at a crossing."""
    set_transversal(parallels, degrees if index % 2 == 0 else 180 - degrees)
