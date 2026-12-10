"""Angle setups, parallel lines and single lines."""

import json
import random

import pytest

from geostudio.model.annotations import AngleStyle
from geostudio.model.constraints import ConstraintError
from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.model.editing import angle_sites, flip, handles, move_handle, rotate, translate
from geostudio.model.factory import (
    new_angle,
    new_angle_setup,
    new_line,
    new_parallels,
    new_triangle,
)
from geostudio.model.geometry import Point, direction, distance
from geostudio.model.lines import (
    PairKind,
    add_ray,
    angle_type_of,
    mark_pair,
    pair_indices,
    pair_options,
    remove_ray,
    set_angle_type,
    set_parallel_angle,
    set_sector,
    set_transversal,
)
from geostudio.model.shapes import (
    AngleSetup,
    AngleSetupKind,
    AngleType,
    LineKind,
    ParallelSet,
)
from geostudio.render.primitives import Arc, Path
from geostudio.render.sizing import render_for_export
from geostudio.render.svg import render, render_svg

K = AngleSetupKind


def sweeps(setup: AngleSetup) -> list[float]:
    return [setup.sector(i)[1] for i in range(setup.sector_count)]


def assert_valid(setup: AngleSetup) -> None:
    if setup.kind == K.SINGLE:
        size = sweeps(setup)[0]
        assert 1 - 1e-6 <= size <= 360 + 1e-6
        assert setup.angle_type == angle_type_of(size)
        right = setup.angles[0].style == AngleStyle.RIGHT
        assert right == (setup.angle_type == AngleType.RIGHT)
    elif setup.kind == K.ON_LINE:
        assert sum(sweeps(setup)) == pytest.approx(180)
    else:
        assert sum(sweeps(setup)) == pytest.approx(360)
    if setup.kind == K.VERTICALLY_OPPOSITE:
        s = sweeps(setup)
        assert s[0] == pytest.approx(s[2]) and s[1] == pytest.approx(s[3])
    if setup.kind == K.PERPENDICULAR:
        assert sweeps(setup) == pytest.approx([90] * 4)


def drag_about(setup: AngleSetup) -> None:
    rng = random.Random(3)
    for _ in range(300):
        index = rng.randrange(1, len(setup.rays) + 1)
        move_handle(setup, index, setup.vertex + direction(rng.uniform(0, 360)) * 30)
        assert_valid(setup)


@pytest.mark.parametrize("angle_type", list(AngleType))
def test_single_angle_keeps_its_type(angle_type: AngleType) -> None:
    angle = new_angle("a", angle_type)
    assert_valid(angle)
    drag_about(angle)


@pytest.mark.parametrize("kind", [k for k in K if k != K.SINGLE])
def test_arrangements_keep_their_properties(kind: AngleSetupKind) -> None:
    setup = new_angle_setup("a", kind)
    assert_valid(setup)
    drag_about(setup)


def test_reflex_mark_is_on_the_reflex_side() -> None:
    angle = new_angle("a", AngleType.REFLEX)
    arcs = [i for i in render(Diagram([angle])).items if isinstance(i, Arc)]
    assert [a.sweep for a in arcs] == pytest.approx([250])


def test_revolution_is_drawn_as_a_full_turn() -> None:
    svg = render_svg(Diagram([new_angle("a", AngleType.REVOLUTION)]))
    assert svg.count(" A ") == 2


def test_typed_angles() -> None:
    line = new_angle_setup("a", K.ON_LINE)
    set_sector(line, 0, 70)
    assert sweeps(line) == pytest.approx([70, 110])
    set_sector(line, 1, 30)
    assert sweeps(line) == pytest.approx([150, 30])
    around = new_angle_setup("a", K.AT_POINT)
    set_sector(around, 2, 100)
    assert sweeps(around)[2] == pytest.approx(100)
    assert_valid(around)
    crossed = new_angle_setup("a", K.VERTICALLY_OPPOSITE)
    set_sector(crossed, 1, 130)
    assert sweeps(crossed) == pytest.approx([50, 130, 50, 130])
    single = new_angle("a", AngleType.OBTUSE)
    set_sector(single, 0, 100)
    assert sweeps(single) == pytest.approx([100])
    set_sector(single, 0, 45)  # the type follows the size
    assert single.angle_type == AngleType.ACUTE
    with pytest.raises(ConstraintError):
        set_sector(single, 0, 0)
    with pytest.raises(ConstraintError):
        set_sector(line, 0, 179)
    with pytest.raises(ConstraintError):
        set_sector(new_angle_setup("a", K.PERPENDICULAR), 0, 80)
    with pytest.raises(ConstraintError):
        set_sector(crossed, 0, 179)
    set_angle_type(single, AngleType.RIGHT)
    assert sweeps(single) == pytest.approx([90])
    assert single.angles[0].style == AngleStyle.RIGHT


def test_a_single_angle_changes_type_and_mark_with_its_size() -> None:
    angle = new_angle("a")
    expected = [
        (45, AngleType.ACUTE, AngleStyle.ARC),
        (90, AngleType.RIGHT, AngleStyle.RIGHT),
        (120, AngleType.OBTUSE, AngleStyle.ARC),
        (180, AngleType.STRAIGHT, AngleStyle.ARC),
        (250, AngleType.REFLEX, AngleStyle.ARC),
        (360, AngleType.REVOLUTION, AngleStyle.ARC),
        (90, AngleType.RIGHT, AngleStyle.RIGHT),
    ]
    for degrees, angle_type, style in expected:
        set_sector(angle, 0, degrees)
        assert (angle.angle_type, angle.angles[0].style) == (angle_type, style)
    angle.angles[0].style = AngleStyle.NONE  # no mark stays no mark
    set_sector(angle, 0, 60)
    assert angle.angles[0].style == AngleStyle.NONE
    move_handle(angle, 2, angle.vertex + direction(90) * 30)  # drag the second arm to 90°
    assert angle.angle_type == AngleType.RIGHT


def test_a_square_is_only_drawn_on_a_right_angle() -> None:
    triangle = new_triangle("t")
    triangle.angles[0].style = AngleStyle.RIGHT  # not a right angle
    assert abs(triangle.angle(0) - 90) > 1
    items = render(Diagram([triangle])).items
    assert any(isinstance(i, Arc) for i in items)
    assert not any(isinstance(i, Path) and i.closed is False and len(i.points) == 3 for i in items)


@pytest.mark.parametrize("kind", [K.ON_LINE, K.AT_POINT])
def test_adding_and_removing_rays(kind: AngleSetupKind) -> None:
    setup = new_angle_setup("a", kind)
    before = len(setup.rays)
    add_ray(setup)
    assert len(setup.rays) == before + 1
    assert len(setup.angles) == setup.sector_count
    assert_valid(setup)
    remove_ray(setup, 1)
    assert len(setup.rays) == before
    assert_valid(setup)
    with pytest.raises(ConstraintError):
        while True:
            remove_ray(setup, 1)
    with pytest.raises(ConstraintError):
        add_ray(new_angle("a"))


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("kind", [K.ON_LINE, K.AT_POINT, K.VERTICALLY_OPPOSITE])
def test_flipping_keeps_each_label_on_its_angle(kind: AngleSetupKind, horizontal: bool) -> None:
    setup = new_angle_setup("a", kind)
    before = sorted((m.label, round(sweeps(setup)[i])) for i, m in enumerate(setup.angles))
    flip(setup, horizontal)
    assert_valid(setup)
    after = sorted((m.label, round(sweeps(setup)[i])) for i, m in enumerate(setup.angles))
    assert after == before


def interior(parallels: ParallelSet, index: int) -> bool:
    return index in (2, 3) if index < 4 else index in (4, 5)


def side_of_transversal(parallels: ParallelSet, index: int) -> bool:
    start, sweep = parallels.sector(index)
    middle = direction(start + sweep / 2)
    across = parallels.across()
    return across.x * middle.y - across.y * middle.x > 0


@pytest.mark.parametrize("transversal", [40, 90, 130])
def test_named_pairs_are_geometrically_right(transversal: float) -> None:
    shape = new_parallels("p")
    shape.rotation = 20
    set_transversal(shape, transversal)

    def size(i: int) -> float:
        return shape.sector(i)[1]

    for option in range(pair_options(PairKind.CORRESPONDING)):
        a, b = pair_indices(PairKind.CORRESPONDING, option)
        assert shape.sector(a) == shape.sector(b)
    for option in range(2):
        a, b = pair_indices(PairKind.ALTERNATE, option)
        assert size(a) == pytest.approx(size(b))
        assert interior(shape, a) and interior(shape, b)
        assert side_of_transversal(shape, a) != side_of_transversal(shape, b)
        a, b = pair_indices(PairKind.CO_INTERIOR, option)
        assert size(a) + size(b) == pytest.approx(180)
        assert interior(shape, a) and interior(shape, b)
        assert side_of_transversal(shape, a) == side_of_transversal(shape, b)


def test_pair_presets() -> None:
    shape = new_parallels("p", count=3, pair=PairKind.CORRESPONDING)
    assert sum(m.style == AngleStyle.ARC for m in shape.angles) == 3
    mark_pair(shape, PairKind.CO_INTERIOR, 0)
    assert sorted(m.arcs for m in shape.angles if m.style == AngleStyle.ARC) == [1, 2]


def test_parallel_crossings_lie_on_their_lines() -> None:
    shape = new_parallels("p", count=3)
    shape.rotation, shape.transversal = 33, 110
    for i in range(3):
        start, end = shape.line_ends(i)
        crossing = shape.crossing(i)
        assert distance(start, crossing) + distance(crossing, end) == pytest.approx(
            distance(start, end)
        )


def test_parallel_handles() -> None:
    shape = new_parallels("p")
    move_handle(shape, 0, Point(10, 10))
    assert shape.middle == Point(10, 10)
    # Dragging the top line's end onto a rotated copy of itself rotates without resizing.
    end = handles(shape)[1]
    move_handle(shape, 1, end.rotated(25, shape.middle))
    assert shape.rotation == pytest.approx(25)
    assert shape.length == pytest.approx(80)
    move_handle(shape, 2, shape.middle + direction(25 + 80) * 40)
    assert shape.transversal == pytest.approx(80)
    below = -shape.along().perpendicular()
    move_handle(shape, 3, shape.middle + below * 20)
    assert shape.spacing == pytest.approx(40)
    set_parallel_angle(shape, 1, 100)
    assert shape.transversal == pytest.approx(80)
    with pytest.raises(ConstraintError):
        set_transversal(shape, 5)


@pytest.mark.parametrize("horizontal", [True, False])
def test_flipping_parallels_mirrors_the_marked_angles(horizontal: bool) -> None:
    shape = new_parallels("p", count=3)
    shape.rotation, shape.transversal = 15, 65
    shape.angles[1].label = "a"
    shape.angles[6].label = "b"

    def where() -> list[tuple[str, float, float]]:
        found = []
        for i, mark in enumerate(shape.angles):
            if mark.label:
                start, sweep = shape.sector(i)
                at = shape.crossing(i // 4) + direction(start + sweep / 2) * 5
                found.append((mark.label, at.x, at.y))
        return sorted(found)

    before = where()
    flip(shape, horizontal)
    for (label, x, y), (new_label, new_x, new_y) in zip(before, where(), strict=True):
        assert new_label == label
        assert new_x == pytest.approx(-x if horizontal else x)
        assert new_y == pytest.approx(y if horizontal else -y)


def test_changing_the_number_of_lines_keeps_transversal_labels() -> None:
    shape = new_parallels("p")
    names = [m.label for m in shape.ends]
    shape.lines[-1].label = "t"
    shape.count = 3
    shape.pad_marks()
    assert [m.label for m in shape.ends[-2:]] == names[-2:]
    assert (len(shape.ends), len(shape.lines), len(shape.angles)) == (8, 4, 12)
    assert shape.lines[-1].label == "t"
    shape.count = 2
    shape.pad_marks()
    assert [m.label for m in shape.ends] == names
    assert shape.lines[-1].label == "t"


def test_line_handles_and_arrowheads() -> None:
    for kind, heads in ((LineKind.SEGMENT, 0), (LineKind.RAY, 1), (LineKind.LINE, 2)):
        line = new_line("l", kind)
        items = render(Diagram([line])).items
        assert sum(isinstance(i, Path) and i.closed for i in items) == heads
    move_handle(line, 1, Point(10, 20))
    assert line.end == Point(10, 20)
    move_handle(line, 0, line.end)
    assert line.start == Point(0, 0)


@pytest.mark.parametrize(
    "shape",
    [
        new_angle("a", AngleType.REFLEX),
        new_angle_setup("a", K.AT_POINT),
        new_parallels("a", count=3, pair=PairKind.ALTERNATE),
        new_line("a", LineKind.LINE),
    ],
    ids=["angle", "around", "parallels", "line"],
)
def test_save_move_turn_and_resize(shape: object) -> None:
    diagram = from_dict(json.loads(json.dumps(to_dict(Diagram([shape])))))  # type: ignore[list-item]
    assert diagram.shapes[0] == shape
    copy = diagram.shapes[0]
    sizes = [site[3] for site in angle_sites(copy)]
    translate(copy, Point(4, 5))
    rotate(copy, 40)
    assert [site[3] for site in angle_sites(copy)] == pytest.approx(sizes)
    flip(copy)
    flip(copy, False)
    assert sorted(site[3] for site in angle_sites(copy)) == pytest.approx(sorted(sizes))
    assert render_for_export(diagram, width=120).area.width == pytest.approx(120)
    assert len(handles(copy)) >= 2
