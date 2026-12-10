"""Choosing which radii of a regular polygon are drawn, and the angles between them."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtWidgets import QCheckBox, QPushButton

from geostudio.app import create_application
from geostudio.model.annotations import AngleMark, AngleStyle
from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.model.factory import new_regular_polygon
from geostudio.model.shapes import RegularPolygon
from geostudio.render.svg import render_svg
from geostudio.ui.main_window import MainWindow
from geostudio.ui.sections import Section
from geostudio.ui.theme import apply_light_theme


def hexagon() -> RegularPolygon:
    return new_regular_polygon("shape1", 6)


def test_a_new_polygon_draws_no_radii() -> None:
    polygon = hexagon()
    assert polygon.radii == [False] * 6
    assert polygon.radius_gaps() == []


def test_gaps_follow_the_chosen_radii() -> None:
    polygon = hexagon()
    polygon.radii[0] = polygon.radii[4] = True  # A and E
    assert polygon.radius_gaps() == [(0, 4), (4, 0)]
    assert polygon.gap_sweep(0, 4) == pytest.approx(240)
    assert polygon.gap_sweep(4, 0) == pytest.approx(120)
    polygon.radii[2] = True  # and C
    assert polygon.radius_gaps() == [(0, 2), (2, 4), (4, 0)]
    assert polygon.gap_sweep(0, 2) == pytest.approx(120)
    polygon.set_all_radii(True)
    assert [polygon.gap_sweep(a, b) for a, b in polygon.radius_gaps()] == [pytest.approx(60)] * 6
    polygon.set_all_radii(False)
    assert polygon.radius_gaps() == []


def test_only_chosen_radii_are_drawn() -> None:
    none, one, two = hexagon(), hexagon(), hexagon()
    one.radii[0] = True
    two.radii[0] = two.radii[4] = True
    paths = [render_svg(Diagram([p])).count("<path") for p in (none, one, two)]
    assert paths[0] + 1 == paths[1] and paths[1] + 1 == paths[2]


def test_the_angle_marks_sit_between_chosen_radii_only() -> None:
    polygon = hexagon()
    polygon.radii[0] = polygon.radii[4] = True
    plain = render_svg(Diagram([polygon]))
    polygon.central_angles[0] = AngleMark(style=AngleStyle.ARC, show_value=True)
    marked = render_svg(Diagram([polygon]))
    assert marked != plain
    # A mark on a radius that is not drawn does nothing.
    other = hexagon()
    other.radii[0] = other.radii[4] = True
    other.central_angles[2] = AngleMark(style=AngleStyle.ARC, show_value=True)
    assert render_svg(Diagram([other])) == plain


def test_radii_round_trip() -> None:
    polygon = hexagon()
    polygon.radii[1] = polygon.radii[3] = True
    polygon.central_angles[1] = AngleMark(style=AngleStyle.ARC, label="x")
    diagram = Diagram([polygon])
    assert from_dict(json.loads(json.dumps(to_dict(diagram)))) == diagram


def test_old_files_with_show_radii_load_as_all_radii() -> None:
    data = to_dict(Diagram([new_regular_polygon("shape1", 5)]))
    shape = data["shapes"][0]
    del shape["radii"], shape["central_angles"]
    shape["show_radii"] = True
    shape["central_angle"] = {
        **to_dict(Diagram([hexagon()]))["shapes"][0]["angles"][0],
        "label": "x",
    }
    shape["central_angle"]["label"] = "x"
    loaded = from_dict(data).shapes[0]
    assert isinstance(loaded, RegularPolygon)
    assert loaded.radii == [True] * 5
    assert loaded.central_angles[0].label == "x"
    assert len(loaded.central_angles) == 5


@pytest.fixture
def window(tmp_path: Path) -> Iterator[MainWindow]:
    app = create_application([])
    apply_light_theme(app)
    window = MainWindow(presets_path=tmp_path / "presets.json")
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()


def test_panel_chooses_radii_and_lists_one_angle_per_gap(window: MainWindow) -> None:
    window.editor.add_shape(lambda shape_id, used: new_regular_polygon(shape_id, 6))
    shape_id = window.editor.diagram.shapes[0].id

    def shape() -> RegularPolygon:
        found = window.editor.diagram.shape(shape_id)
        assert isinstance(found, RegularPolygon)
        return found

    def open_sections() -> None:
        window.panel.rebuild()
        for section in window.panel.findChildren(Section):
            section.header.setChecked(True)

    open_sections()
    for number in (0, 4):
        box = window.panel.findChild(QCheckBox, f"radius{number}")
        assert box is not None
        box.setChecked(True)
        open_sections()
    assert shape().radii == [True, False, False, False, True, False]
    assert window.panel.findChild(QCheckBox, "central0_value") is not None
    assert window.panel.findChild(QCheckBox, "central4_value") is not None
    assert window.panel.findChild(QCheckBox, "central2_value") is None
    all_button = window.panel.findChild(QPushButton, "radii_all")
    assert all_button is not None
    all_button.click()
    assert shape().radii == [True] * 6
    open_sections()
    none_button = window.panel.findChild(QPushButton, "radii_none")
    assert none_button is not None
    none_button.click()
    assert shape().radii == [False] * 6
    window.editor.history.undo()
    assert shape().radii == [True] * 6
