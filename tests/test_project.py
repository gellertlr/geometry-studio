"""Validation, project files, style presets, templates and the file handling in the window."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
from samples import SAMPLES

from geostudio.app import create_application
from geostudio.io.presets import load_presets, save_presets
from geostudio.io.project import (
    Project,
    ProjectError,
    load_project,
    parse_project,
    project_text,
    save_project,
)
from geostudio.model.annotations import Note
from geostudio.model.document import Diagram
from geostudio.model.factory import new_triangle
from geostudio.model.geometry import Point
from geostudio.model.shapes import AngleSetup, TriangleKind
from geostudio.model.templates import TEMPLATES
from geostudio.model.validation import (
    NOT_TO_SCALE,
    IssueKind,
    angle_in_degrees,
    check,
    length_in_mm,
)
from geostudio.render.style import BOLD, COLOUR, EXAM, PRESETS, style_from_dict, style_to_dict
from geostudio.render.svg import render
from geostudio.ui.main_window import MainWindow


def triangle(**changes: Any) -> Diagram:
    t = new_triangle("shape1", TriangleKind.SCALENE, ["A", "B", "C"])
    t.points = [Point(0, 0), Point(60, 0), Point(0, 80)]  # 3-4-5 right angle at A
    for name, value in changes.items():
        kind, index = name.split("_")
        mark = (t.sides if kind == "side" else t.angles)[int(index)]
        mark.label = value
    return Diagram([t])


# Validation -------------------------------------------------------------------------


def test_label_parsing() -> None:
    assert length_in_mm("7 cm") == 70 and length_in_mm("12,5 mm") == 12.5
    assert length_in_mm("x") is None and length_in_mm("7") is None
    assert angle_in_degrees("65°") == 65 and angle_in_degrees("x") is None
    assert angle_in_degrees("2x + 10°") is None


def test_a_correct_diagram_has_no_issues() -> None:
    assert check(triangle(side_0="6 cm", side_1="10 cm", side_2="8 cm", angle_0="90°")) == []


def test_side_label_that_does_not_match_the_drawing() -> None:
    (issue,) = check(triangle(side_0="5 cm"))
    assert issue.kind == IssueKind.SIDE_LENGTH and issue.index == 0 and issue.redrawable
    assert "AB" in issue.message and "5 cm" in issue.message and "6 cm" in issue.message


def test_angle_label_that_does_not_match_the_drawing() -> None:
    (issue,) = check(triangle(angle_0="80°"))
    assert issue.kind == IssueKind.ANGLE_SIZE and "90" in issue.message


def test_angle_sum_and_triangle_inequality() -> None:
    kinds = {i.kind for i in check(triangle(angle_0="90°", angle_1="50°", angle_2="50°"))}
    assert IssueKind.ANGLE_SUM in kinds
    sides = check(triangle(side_0="1 cm", side_1="1 cm", side_2="5 cm"))
    assert IssueKind.TRIANGLE in {i.kind for i in sides}


def test_not_to_scale_silences_size_warnings_but_not_sums() -> None:
    diagram = triangle(side_0="5 cm", angle_0="90°", angle_1="50°", angle_2="50°")
    diagram.notes = [Note(NOT_TO_SCALE)]
    assert {i.kind for i in check(diagram)} == {IssueKind.ANGLE_SUM}


def test_straight_line_angles_must_add_to_180() -> None:
    from samples import angle_arrangements

    diagram = angle_arrangements()
    on_line: Any = next(
        s for s in diagram.shapes if isinstance(s, AngleSetup) and s.kind == "on_line"
    )
    for mark, text in zip(on_line.angles, ("60°", "60°", "60°"), strict=False):
        mark.label = text
    assert any(i.kind == IssueKind.ANGLE_SUM for i in check(diagram))


# Style presets ----------------------------------------------------------------------


def test_presets_differ_and_round_trip(tmp_path: Path) -> None:
    assert list(PRESETS) == ["Exam (black & white)", "Bold (projector)", "Colour (worksheet)"]
    assert BOLD.line_width > EXAM.line_width and COLOUR.colour != EXAM.colour
    assert style_from_dict(json.loads(json.dumps(style_to_dict(BOLD)))) == BOLD
    path = tmp_path / "sub" / "presets.json"
    save_presets(path, {"Mine": COLOUR})
    assert load_presets(path) == {"Mine": COLOUR}
    path.write_text("not json")
    assert load_presets(path) == {}
    assert load_presets(tmp_path / "missing.json") == {}


def test_each_preset_changes_the_rendering() -> None:
    diagram = SAMPLES["isosceles_find_x"]()
    pictures = {render(diagram, style).svg for style in PRESETS.values()}
    assert len(pictures) == 3
    assert "#1b3a8f" in render(diagram, COLOUR).svg


# Project files ----------------------------------------------------------------------


@pytest.mark.parametrize("name", list(SAMPLES))
def test_save_load_render_round_trip(name: str, tmp_path: Path) -> None:
    diagram = SAMPLES[name]()
    path = tmp_path / "d.geostudio"
    save_project(path, Project(diagram, BOLD, "Bold (projector)"))
    loaded = load_project(path)
    assert loaded.style == BOLD and loaded.style_name == "Bold (projector)"
    assert render(loaded.diagram, loaded.style).svg == render(diagram, BOLD).svg
    assert not path.with_name(path.name + ".tmp").exists()


def test_bad_files_give_plain_errors(tmp_path: Path) -> None:
    for text in ("", "[]", '{"format": "other"}', '{"format": "geometry-studio"}'):
        with pytest.raises(ProjectError):
            parse_project(text)
    good = json.loads(project_text(Project(Diagram())))
    good["diagram"]["schema"] = 99
    with pytest.raises(ProjectError, match="version"):
        parse_project(json.dumps(good))
    with pytest.raises(ProjectError):
        load_project(tmp_path / "nothing.geostudio")


# Templates --------------------------------------------------------------------------


def test_templates_are_named_and_render() -> None:
    assert len(TEMPLATES) >= 8
    for name, make in TEMPLATES.items():
        diagram = make()
        assert diagram.shapes, name
        assert render(diagram, EXAM).svg.startswith("<svg"), name
        # An example must not warn about itself.
        assert check(diagram) == [], name


# The window -------------------------------------------------------------------------


@pytest.fixture
def window(tmp_path: Path) -> Iterator[MainWindow]:
    app = create_application([])
    window = MainWindow(presets_path=tmp_path / "presets.json")
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.close()


def test_title_and_dirty_flag_follow_edits_and_saves(window: MainWindow, tmp_path: Path) -> None:
    assert window.windowTitle() == "Untitled - Geometry Studio" and not window.editor.dirty
    window.editor.add_triangle(TriangleKind.SCALENE)
    assert window.editor.dirty and window.windowTitle().startswith("Untitled*")
    path = tmp_path / "work.geostudio"
    assert window.save_to(path)
    assert not window.editor.dirty and window.windowTitle() == "work - Geometry Studio".replace(
        "work", "work.geostudio"
    )
    window.editor.history.undo()
    assert window.editor.dirty
    window.editor.history.redo()
    assert not window.editor.dirty


def test_edits_after_saving_never_merge_into_the_saved_state(
    window: MainWindow, tmp_path: Path
) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    shape_id = window.editor.diagram.shapes[0].id
    window.editor.edit(lambda s: setattr(s.sides[0], "ticks", 1), shape_id, merge_key="k")
    window.save_to(tmp_path / "a.geostudio")
    window.editor.edit(lambda s: setattr(s.sides[0], "ticks", 2), shape_id, merge_key="k")
    assert window.editor.dirty
    window.editor.history.undo()
    assert not window.editor.dirty
    assert window.editor.diagram.shapes[0].sides[0].ticks == 1


def test_open_restores_diagram_and_style(window: MainWindow, tmp_path: Path) -> None:
    path = tmp_path / "x.geostudio"
    save_project(path, Project(SAMPLES["isosceles_find_x"](), BOLD, "Bold (projector)"))
    assert window.open_path(path)
    assert window.editor.path == path and not window.editor.dirty
    assert window.editor.style == BOLD and window.style_box.currentText() == "Bold (projector)"
    assert len(window.editor.diagram.shapes) == 1
    assert not window.editor.history.can_undo


def test_open_a_bad_file_reports_and_keeps_the_diagram(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    bad = tmp_path / "bad.geostudio"
    bad.write_text("nonsense")
    shown: list[str] = []

    def warn(parent: Any, title: str, text: str) -> None:
        shown.append(text)

    monkeypatch.setattr(QMessageBox, "warning", warn)
    assert not window.open_path(bad)
    assert shown == ["This file is not a Geometry Studio project."]
    assert len(window.editor.diagram.shapes) == 1


def test_unsaved_work_is_asked_about_before_it_is_lost(
    window: MainWindow, no_modal_boxes: list[str]
) -> None:
    window.new_diagram()
    assert no_modal_boxes == []  # nothing to lose
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.new_diagram()
    assert len(no_modal_boxes) == 1  # asked, and the stub answered Discard
    assert window.editor.diagram.shapes == []


def test_cancel_keeps_the_diagram(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    monkeypatch.setattr(QMessageBox, "exec", lambda box: int(QMessageBox.StandardButton.Cancel))
    window.new_from_template(TEMPLATES["Circle with tangent"])
    assert [type(s).__name__ for s in window.editor.diagram.shapes] == ["Triangle"]
    assert not window.close()


def test_a_template_becomes_an_unsaved_starting_point(window: MainWindow) -> None:
    window.new_from_template(TEMPLATES["Find x: isosceles triangle"])
    assert len(window.editor.diagram.shapes) == 1 and window.editor.path is None
    assert not window.editor.history.can_undo
    window.editor.edit(lambda s: setattr(s.sides[1], "ticks", 1), "shape1")
    assert window.editor.dirty


def test_style_choice_and_saved_presets(window: MainWindow, tmp_path: Path) -> None:
    window.style_box.setCurrentText("Bold (projector)")
    window.style_box.activated.emit(window.style_box.currentIndex())
    assert window.editor.style == BOLD and window.editor.dirty
    window.store_preset("Mine")
    assert "Mine" in load_presets(tmp_path / "presets.json")
    assert window.style_box.currentText() == "Mine"
    window.store_preset("Bold (projector)")  # built-in names are refused
    again = MainWindow(presets_path=tmp_path / "presets.json")
    assert "Mine" in [again.style_box.itemText(i) for i in range(again.style_box.count())]
    again.close()


def buttons(window: MainWindow) -> list[str]:
    window.panel.rebuild()
    return [b.text() for b in window.panel.findChildren(QPushButton)]


def test_warnings_show_with_both_fixes(window: MainWindow) -> None:
    window.new_from_template(lambda: triangle(side_0="5 cm"))
    QApplication.processEvents()
    assert "1 warning" in window.warning_label.text()
    window.editor.select("shape1")
    names = buttons(window)
    assert "Redraw to match" in names and f'Add "{NOT_TO_SCALE}"' in names

    redraw = next(
        b for b in window.panel.findChildren(QPushButton) if b.text() == "Redraw to match"
    )
    redraw.click()
    QApplication.processEvents()
    assert check(window.editor.diagram) == []
    assert window.warning_label.text() == ""
    assert window.editor.diagram.shapes[0].side_length(0) == pytest.approx(50)  # type: ignore


def test_the_not_to_scale_fix_adds_the_note(window: MainWindow) -> None:
    window.new_from_template(lambda: triangle(side_0="5 cm"))
    window.editor.select("shape1")
    window.panel.rebuild()
    button = next(
        b for b in window.panel.findChildren(QPushButton) if b.text() == f'Add "{NOT_TO_SCALE}"'
    )
    button.click()
    QApplication.processEvents()
    assert [n.text for n in window.editor.diagram.notes] == [NOT_TO_SCALE]
    assert check(window.editor.diagram) == []
