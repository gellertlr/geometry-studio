"""Golden SVG tests and renderer behaviour.

Run `pytest --update-golden` after an intended change to the output, then review the diff.
"""

import json
import re
from pathlib import Path

import pytest
from samples import SAMPLES, isosceles_find_x, polygon

from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.model.editing import flip, rotate, translate
from geostudio.model.factory import new_triangle
from geostudio.model.geometry import Point
from geostudio.render.primitives import Text
from geostudio.render.svg import render, render_svg
from geostudio.render.text import italic_runs

GOLDEN = Path(__file__).parent / "golden"
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def assert_same_svg(actual: str, expected: str) -> None:
    """Equal apart from last-digit rounding, which can differ between maths libraries."""
    assert NUMBER.sub("#", actual) == NUMBER.sub("#", expected)
    got = [float(n) for n in NUMBER.findall(actual)]
    want = [float(n) for n in NUMBER.findall(expected)]
    assert got == pytest.approx(want, abs=0.002)


@pytest.mark.parametrize("name", list(SAMPLES))
def test_golden(name: str, request: pytest.FixtureRequest) -> None:
    svg = render_svg(SAMPLES[name]())
    path = GOLDEN / f"{name}.svg"
    if request.config.getoption("--update-golden"):
        path.write_text(svg, encoding="utf-8", newline="\n")
    assert_same_svg(svg, path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", list(SAMPLES))
def test_json_round_trip_renders_identically(name: str) -> None:
    diagram = SAMPLES[name]()
    restored = from_dict(json.loads(json.dumps(to_dict(diagram))))
    assert restored == diagram
    assert render_svg(restored) == render_svg(diagram)


def test_unknown_files_are_rejected() -> None:
    with pytest.raises(ValueError, match="version"):
        from_dict({"schema": 99})
    data = to_dict(isosceles_find_x())
    data["shapes"][0]["type"] = "blob"
    with pytest.raises(ValueError, match="shape type"):
        from_dict(data)


def test_text_is_outlines_not_fonts() -> None:
    svg = render_svg(isosceles_find_x())
    assert "<text" not in svg
    assert "font-family" not in svg


def test_italics_follow_textbook_convention() -> None:
    def italic_part(text: str) -> str:
        return "".join(c for c, flag in zip(text, italic_runs(text), strict=True) if flag)

    assert italic_part("7 cm") == ""
    assert italic_part("5 m") == ""
    assert italic_part("2x + 10°") == "x"
    assert italic_part("3y") == "y"
    assert italic_part("θ") == "θ"
    assert italic_part("Not drawn") == ""


def test_labels_do_not_overlap_each_other() -> None:
    for make in SAMPLES.values():
        boxes = [i.bounds(0) for i in render(make()).items if isinstance(i, Text)]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1 :]:
                assert (
                    a.right <= b.left or b.right <= a.left or a.top <= b.bottom or b.top <= a.bottom
                )


def test_area_has_the_requested_margin_and_empty_diagrams_render() -> None:
    tight, wide = render(isosceles_find_x(), margin=0), render(isosceles_find_x(), margin=5)
    assert wide.area.width == pytest.approx(tight.area.width + 10)
    assert render_svg(Diagram()).startswith("<svg")


def test_manual_offset_moves_a_label() -> None:
    diagram = isosceles_find_x()

    def centre() -> Point:
        return next(
            i.centre
            for i in render(diagram).items
            if isinstance(i, Text) and i.key == "shape1/vertex/0"
        )

    before = centre()
    polygon(diagram).vertices[0].offset = Point(4, 1)
    assert centre() == before + Point(4, 1)


def test_transforms_keep_size_and_reset_nudges() -> None:
    triangle = new_triangle("t")
    lengths = triangle.side_lengths()
    triangle.vertices[0].offset = Point(1, 1)
    translate(triangle, Point(5, 5))
    rotate(triangle, 37)
    flip(triangle)
    flip(triangle, horizontal=False)
    assert triangle.side_lengths() == pytest.approx(lengths)
    assert triangle.vertices[0].offset == Point(0, 0)


def test_diagram_helpers() -> None:
    diagram = isosceles_find_x()
    assert diagram.shape("shape1") is diagram.shapes[0]
    assert diagram.new_id() == "shape2"
    assert diagram.used_labels() == {"A", "B", "C"}
    with pytest.raises(KeyError):
        diagram.shape("nope")


def test_cramped_angle_label_gets_a_leader_instead_of_drifting_away() -> None:
    diagram = SAMPLES["exterior_and_tight_angle"]()
    label = next(
        i for i in render(diagram).items if isinstance(i, Text) and i.key == "shape1/angle/1"
    )
    assert (label.centre - polygon(diagram).points[1]).length < 25


def test_a_shape_can_have_its_own_look() -> None:
    from dataclasses import replace

    from geostudio.model.shapes import TriangleKind
    from geostudio.render.style import EXAM, apply_look

    plain = new_triangle("shape1", TriangleKind.SCALENE)
    special = replace(plain, id="shape2", look={"colour": "#ff0000", "line_width": 0.9})
    diagram = Diagram([plain, special])
    svg = render_svg(diagram)
    assert 'stroke="#ff0000"' in svg and 'stroke-width="0.9"' in svg
    assert 'stroke="#000000"' in svg  # the other triangle keeps the diagram's look
    again = from_dict(to_dict(diagram))
    assert again.shapes[1].look == {"colour": "#ff0000", "line_width": 0.9}
    assert apply_look(EXAM, {"colour": "", "bogus": 1}) == EXAM
