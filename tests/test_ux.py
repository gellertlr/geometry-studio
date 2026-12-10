"""The friendlier front end: start card, shape bar, search, label editing, settings."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QToolButton

from geostudio.app import create_application
from geostudio.model.shapes import Triangle, TriangleKind
from geostudio.ui.icons import icon
from geostudio.ui.main_window import MainWindow
from geostudio.ui.theme import apply_light_theme


@pytest.fixture
def window(tmp_path: Path) -> Iterator[MainWindow]:
    app = create_application([])
    apply_light_theme(app)
    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.close()


def bar_button(window: MainWindow, name: str) -> QToolButton:
    button = window.shape_bar.findChild(QToolButton, name)
    assert button is not None
    return button


def test_every_icon_draws(window: MainWindow) -> None:
    from geostudio.ui import icons

    for name in icons._DRAWINGS:
        assert not icon(name).pixmap(24, 24).isNull(), name


def test_start_card_shows_only_on_an_empty_canvas(window: MainWindow) -> None:
    assert window.welcome.isVisible()
    window.editor.add_triangle(TriangleKind.SCALENE)
    assert not window.welcome.isVisible()
    window.editor.history.undo()
    assert window.welcome.isVisible()


def test_start_card_example_loads_a_template(window: MainWindow) -> None:
    button = next(
        b for b in window.welcome.findChildren(QPushButton) if b.text() == "Circle with tangent"
    )
    button.click()
    QApplication.processEvents()
    assert window.editor.diagram.shapes and not window.welcome.isVisible()


def test_shape_bar_follows_the_selection_and_works(window: MainWindow) -> None:
    assert not window.shape_bar.isVisible()
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    assert window.shape_bar.isVisible()
    bar = window.shape_bar.geometry()
    assert window.canvas.rect().contains(bar)
    before = list(window.editor.diagram.shapes[0].points)  # type: ignore[union-attr]
    bar_button(window, "flip").click()
    assert window.editor.diagram.shapes[0].points != before  # type: ignore[union-attr]
    bar_button(window, "duplicate").click()
    assert len(window.editor.diagram.shapes) == 2
    bar_button(window, "trash").click()
    assert len(window.editor.diagram.shapes) == 1
    window.editor.select(None)
    assert not window.shape_bar.isVisible()


def test_shape_bar_hides_while_dragging(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    shape = window.editor.diagram.shapes[0]
    start = window.canvas.to_screen(shape.points[1])  # type: ignore[union-attr]
    for kind, at in (
        (QEvent.Type.MouseButtonPress, start),
        (QEvent.Type.MouseMove, start + QPointF(30, -20)),
    ):
        event = QMouseEvent(
            kind,
            at,
            window.canvas.mapToGlobal(at),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(window.canvas, event)
    assert not window.shape_bar.isVisible()


def test_gallery_search_filters_and_hides_empty_headings(window: MainWindow) -> None:
    gallery, search = window.gallery, window.gallery_panel.search
    search.setText("parallel")
    visible = [
        gallery.item(r).text() for r in range(gallery.count()) if not gallery.item(r).isHidden()
    ]
    assert visible and all(
        "parallel" in t.lower() or t in ("Lines & Angles", "Quadrilaterals") for t in visible
    )
    assert "Triangles" not in visible
    search.setText("")
    assert not any(gallery.item(r).isHidden() for r in range(gallery.count()))


def test_double_click_a_label_retypes_it(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    triangle = window.editor.diagram.shapes[0]
    assert isinstance(triangle, Triangle)
    from geostudio.ui.canvas import Target

    box = window.canvas.edit_label(Target("label", triangle.id, 0, "vertex"))
    assert isinstance(box, QLineEdit) and box.text() == "A"
    box.setText("P")
    box.editingFinished.emit()
    QApplication.processEvents()
    shape = window.editor.diagram.shapes[0]
    assert isinstance(shape, Triangle) and shape.vertices[0].label == "P"
    assert window.canvas.findChild(QLineEdit, "label_editor") is None


def test_settings_pop_up_holds_the_choices(window: MainWindow) -> None:
    button = next(b for b in window.toolbar.findChildren(QToolButton) if b.text() == "Settings")
    actions = [a.text() for a in button.menu().actions()]
    assert "Stick to other shapes" in actions and "Show grid" in actions


def test_plain_toolbar_wording(window: MainWindow) -> None:
    names = [b.text() for b in window.toolbar.findChildren(QToolButton)]
    for wanted in ("New", "Open", "Save", "Undo", "Redo", "Copy for Word", "Save picture"):
        assert wanted in names


def test_hint_follows_selection(window: MainWindow) -> None:
    assert "Click a shape" in window.hint_label.text()
    window.editor.add_triangle(TriangleKind.SCALENE)
    assert "blue square" in window.hint_label.text()


def test_dark_and_light_schemes_restyle_everything(window: MainWindow) -> None:
    from geostudio.ui import theme

    app = QApplication.instance()
    assert isinstance(app, QApplication)
    window.appearance_box.setCurrentIndex(window.appearance_box.findData("dark"))
    window.appearance_box.activated.emit(window.appearance_box.currentIndex())
    assert theme.current() is theme.DARK
    assert theme.DARK.accent in app.styleSheet()
    assert window.canvas.palette().color(window.canvas.backgroundRole()).isValid()
    window.appearance_box.setCurrentIndex(window.appearance_box.findData("light"))
    window.appearance_box.activated.emit(window.appearance_box.currentIndex())
    assert theme.current() is theme.LIGHT and theme.LIGHT.accent in app.styleSheet()


def test_accent_is_calm() -> None:
    from PySide6.QtGui import QColor

    from geostudio.ui.theme import DARK, LIGHT

    for colours in (LIGHT, DARK):
        accent = QColor(colours.accent)
        assert accent.saturationF() < 0.6  # soft, not a loud primary
        assert colours.accent_soft != colours.accent


def test_appearance_choice_is_remembered(tmp_path: Path) -> None:
    from PySide6.QtCore import QSettings

    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    first = MainWindow(settings=settings)
    first.appearance_box.setCurrentIndex(first.appearance_box.findData("dark"))
    first.set_appearance()
    second = MainWindow(settings=settings)
    assert second.appearance_box.currentData() == "dark"
    first.appearance_box.setCurrentIndex(first.appearance_box.findData("light"))
    first.set_appearance()  # leave the shared application as it was
    first.close()
    second.close()


def test_tour_walks_through_the_window_and_ends(window: MainWindow) -> None:
    tour = window.start_tour()
    ended: list[bool] = []
    tour.finished.connect(lambda: ended.append(True))
    seen = [tour.title.text()]
    while tour.number < len(tour.steps) - 1:
        assert not tour.hole.isEmpty(), tour.number  # every step outlines something
        tour.advance()
        seen.append(tour.title.text())
    assert len(set(seen)) == len(tour.steps)
    assert tour.next.text() == "Done"
    tour.advance()
    assert ended == [True]


def test_tour_can_be_skipped(window: MainWindow) -> None:
    tour = window.start_tour()
    ended: list[bool] = []
    tour.finished.connect(lambda: ended.append(True))
    tour.skip.click()
    assert ended == [True]


def test_clicking_a_side_opens_its_section(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.editor.focus_part.emit("side")
    QApplication.processEvents()
    QApplication.processEvents()
    from geostudio.ui.sections import Section

    sections = {s.title: s.header.isChecked() for s in window.panel.findChildren(Section)}
    assert sections["Label the sides"] and not sections["Mark the angles"]


def test_clicking_a_side_of_a_selected_shape_offers_its_marks(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PySide6.QtWidgets import QMenu

    opened: list[QMenu] = []
    monkeypatch.setattr(QMenu, "popup", lambda self, pos, action=None: opened.append(self))

    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    triangle = window.editor.diagram.shapes[0]
    assert isinstance(triangle, Triangle)
    start, end = triangle.side_ends(0)

    def click() -> None:
        # The panel may resize the canvas when a shape is selected, so find the side afresh.
        at = window.canvas.to_screen((start + end) * 0.5)
        for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            pressed = (
                Qt.MouseButton.NoButton
                if kind == QEvent.Type.MouseButtonRelease
                else (Qt.MouseButton.LeftButton)
            )
            event = QMouseEvent(
                kind,
                at,
                window.canvas.mapToGlobal(at),
                Qt.MouseButton.LeftButton,
                pressed,
                Qt.KeyboardModifier.NoModifier,
            )
            QApplication.sendEvent(window.canvas, event)
        QApplication.processEvents()

    window.editor.select(None)
    click()  # first click only selects
    assert opened == []
    click()  # a second click on the side offers its marks
    (menu,) = opened
    assert "This side" in [a.text() for a in menu.actions()]
    assert "One equal-side mark" in [a.text() for a in menu.actions()]


def test_export_dialog_uses_plain_words(window: MainWindow) -> None:
    from geostudio.io.export import ExportOptions
    from geostudio.ui.export_dialog import ExportDialog

    dialog = ExportDialog(ExportOptions(), None)
    assert dialog.windowTitle() == "Save picture"
    assert dialog.dpi.currentText() == "Print quality (300), recommended"
    assert "best for Word" in dialog.format.currentText()
    assert dialog.options().dpi == 300


def test_a_wide_new_shape_is_brought_into_view(window: MainWindow) -> None:
    from geostudio.model.geometry import Point
    from geostudio.ui.shape_gallery import catalogue

    make = next(m for _, es in catalogue() for t, m in es if t == "Parallel lines")
    window.editor.add_shape(make)
    area = window.canvas._rendering.area  # type: ignore[union-attr]
    left = window.canvas.to_screen(Point(area.left, area.top))
    right = window.canvas.to_screen(Point(area.right, area.bottom))
    assert left.x() >= 0
    assert right.x() <= window.canvas.width()


def test_a_shape_gets_its_own_look_from_the_panel(window: MainWindow) -> None:
    from PySide6.QtWidgets import QLineEdit, QPushButton

    from geostudio.model.shapes import TriangleKind
    from geostudio.ui.sections import Section

    shape = window.editor.add_triangle(TriangleKind.SCALENE)
    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    field = window.panel.findChild(QLineEdit, "look_line_width")
    assert field is not None and field.text() == ""
    field.setText("0,8")
    field.setModified(True)
    field.editingFinished.emit()
    assert window.editor.diagram.shape(shape.id).look == {"line_width": 0.8}
    assert 'stroke-width="0.8"' in window.canvas._rendering.svg  # type: ignore[union-attr]
    window.panel.rebuild()
    reset = window.panel.findChild(QPushButton, "look_reset")
    assert reset is not None and reset.isEnabled()
    reset.click()
    assert window.editor.diagram.shape(shape.id).look == {}
    window.editor.history.undo()
    assert window.editor.diagram.shape(shape.id).look == {"line_width": 0.8}


def test_recent_files_list_follows_saves_and_opens(window: MainWindow, tmp_path: Path) -> None:
    first, second = tmp_path / "one.geostudio", tmp_path / "two.geostudio"
    assert [a.text() for a in window.recent_menu.actions()] == ["No recent files"]
    window.save_to(first)
    window.save_to(second)
    window.open_path(first)
    names = [a.text() for a in window.recent_menu.actions()]
    assert names == ["one.geostudio", "two.geostudio"]
    first.unlink()
    assert [p.name for p in window.recent_files()] == ["two.geostudio"]


def test_arrows_typed_for_one_side_land_on_the_opposite_side(window: MainWindow) -> None:
    from PySide6.QtWidgets import QSpinBox

    from geostudio.model.factory import new_quadrilateral
    from geostudio.model.shapes import QuadKind, Quadrilateral
    from geostudio.ui.canvas import Target
    from geostudio.ui.sections import Section

    window.editor.add_shape(lambda sid, used: new_quadrilateral(sid, QuadKind.RECTANGLE))
    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    box = window.panel.findChild(QSpinBox, "arrows0")
    assert box is not None
    box.setValue(2)
    rectangle = window.editor.diagram.shapes[0]
    assert isinstance(rectangle, Quadrilateral)
    assert [s.arrows for s in rectangle.sides] == [2, 0, 2, 0]
    window.editor.history.undo()  # both sides change in one step
    rectangle = window.editor.diagram.shapes[0]
    assert isinstance(rectangle, Quadrilateral)
    assert [s.arrows for s in rectangle.sides] == [0, 0, 0, 0]

    # The right-click menu does the same.
    menu = window.canvas.context_menu(Target("side", rectangle.id, 1, ""))
    next(a for a in menu.actions() if a.text() == "Parallel arrow >").trigger()
    rectangle = window.editor.diagram.shapes[0]
    assert isinstance(rectangle, Quadrilateral)
    assert [s.arrows for s in rectangle.sides] == [0, 1, 0, 1]


def test_drop_downs_show_a_full_list_and_long_ones_a_scroll_bar(window: MainWindow) -> None:
    from PySide6.QtWidgets import QWidget

    from geostudio.ui.combo import MOST_SHOWN, Combo

    holder = QWidget()
    holder.show()
    short, long = Combo(holder), Combo(holder)
    short.addItems([f"Choice {i}" for i in range(12)])
    long.addItems([f"Item {i}" for i in range(MOST_SHOWN + 15)])
    short.showPopup()
    view = short.view()
    assert view.verticalScrollBar().maximum() == 0  # nothing to scroll: every item is visible
    short.hidePopup()
    long.showPopup()
    assert long.view().verticalScrollBar().isVisible()
    assert long.view().verticalScrollBar().maximum() > 0
    long.hidePopup()
    holder.close()
    assert window.language_box.minimumWidth() >= 200


def test_ticking_show_size_or_typing_a_label_turns_the_angle_mark_on(
    window: MainWindow,
) -> None:
    from PySide6.QtWidgets import QCheckBox, QLineEdit

    from geostudio.model.annotations import AngleMark, AngleStyle
    from geostudio.model.shapes import Triangle, TriangleKind
    from geostudio.ui.sections import Section

    shape = window.editor.add_triangle(TriangleKind.SCALENE)

    def mark(index: int) -> AngleMark:
        found = window.editor.diagram.shape(shape.id)
        assert isinstance(found, Triangle)
        return found.angles[index]

    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    assert mark(0).style == AngleStyle.NONE
    box = window.panel.findChild(QCheckBox, "angle0_value")
    assert box is not None
    box.setChecked(True)
    assert mark(0).style == AngleStyle.AUTO
    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    field = window.panel.findChild(QLineEdit, "angle1_label")
    assert field is not None
    field.setText("x")
    field.setModified(True)
    field.editingFinished.emit()
    assert mark(1).style == AngleStyle.AUTO


def _open_all(window: MainWindow) -> None:
    from geostudio.ui.sections import Section

    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)


def test_marks_that_need_a_matching_side_are_greyed_out_with_a_hint(window: MainWindow) -> None:
    from PySide6.QtWidgets import QLabel, QSpinBox

    from geostudio.model.shapes import TriangleKind
    from geostudio.ui.canvas import Target

    triangle = window.editor.add_triangle(TriangleKind.SCALENE)
    window.panel.rebuild()
    _open_all(window)
    for name in ("arrows0", "ticks0"):
        box = window.panel.findChild(QSpinBox, name)
        assert box is not None and not box.isEnabled()
        assert "square or rectangle" in box.toolTip()
    hints = [
        label.text()
        for label in window.panel.findChildren(QLabel)
        if "square or rectangle" in label.text()
    ]
    assert hints
    menu = window.canvas.context_menu(Target("side", triangle.id, 0, ""))
    entry = next(a for a in menu.actions() if a.text() == "Parallel arrow >")
    assert not entry.isEnabled() and "square or rectangle" in entry.toolTip()


def test_marks_are_offered_once_a_square_shares_the_side(window: MainWindow) -> None:
    from PySide6.QtWidgets import QSpinBox

    from geostudio.model.factory import new_quadrilateral
    from geostudio.model.geometry import Point
    from geostudio.model.shapes import Polygon, QuadKind, TriangleKind

    triangle = window.editor.add_triangle(TriangleKind.SCALENE)
    window.editor.add_shape(lambda sid, used: new_quadrilateral(sid, QuadKind.SQUARE))
    square = window.editor.diagram.shapes[1]
    assert isinstance(triangle, Polygon) and isinstance(square, Polygon)
    a, b = triangle.side_ends(0)
    # Put the square's first side exactly on the triangle's first side.
    square.points = [a, b, b + Point(0, 40), a + Point(0, 40)]
    window.editor.select(triangle.id)
    window.panel.rebuild()
    _open_all(window)
    box = window.panel.findChild(QSpinBox, "arrows0")
    assert box is not None and box.isEnabled()


def test_label_box_is_greyed_while_show_size_is_on(window: MainWindow) -> None:
    from PySide6.QtWidgets import QCheckBox, QLineEdit

    from geostudio.model.shapes import TriangleKind

    window.editor.add_triangle(TriangleKind.SCALENE)
    window.panel.rebuild()
    _open_all(window)
    label = window.panel.findChild(QLineEdit, "side0")
    shown = window.panel.findChild(QCheckBox, "show_value0")
    assert label is not None and shown is not None
    label.setText("5 cm")
    label.setModified(True)
    label.editingFinished.emit()
    window.panel.rebuild()
    _open_all(window)
    label = window.panel.findChild(QLineEdit, "side0")
    shown = window.panel.findChild(QCheckBox, "show_value0")
    assert label is not None and shown is not None and label.isEnabled()
    shown.setChecked(True)
    window.panel.rebuild()
    _open_all(window)
    label = window.panel.findChild(QLineEdit, "side0")
    assert label is not None and not label.isEnabled() and label.text() == "5 cm"
    shown = window.panel.findChild(QCheckBox, "show_value0")
    assert shown is not None
    shown.setChecked(False)
    window.panel.rebuild()
    _open_all(window)
    label = window.panel.findChild(QLineEdit, "side0")
    assert label is not None and label.isEnabled() and label.text() == "5 cm"


def test_the_home_page_has_no_panel(window: MainWindow) -> None:
    from PySide6.QtWidgets import QApplication

    from geostudio.model.shapes import TriangleKind

    assert not window.panel.isVisible()
    shape = window.editor.add_triangle(TriangleKind.SCALENE)
    QApplication.processEvents()
    assert window.panel.isVisible() and window.panel.width() >= 300
    window.editor.select(None)
    QApplication.processEvents()
    assert not window.panel.isVisible()
    window.editor.select(shape.id)
    QApplication.processEvents()
    assert window.panel.isVisible()


def test_the_drawing_stays_put_when_the_canvas_changes_size(window: MainWindow) -> None:
    from PySide6.QtWidgets import QApplication

    from geostudio.model.geometry import Point

    canvas = window.canvas
    point = Point(12.0, 7.0)
    for width, height in ((canvas.width() + 300, canvas.height()), (500, canvas.height() - 40)):
        before = canvas.to_screen(point)
        canvas.keep_view_on_resize()
        canvas.setFixedSize(width, height)
        QApplication.processEvents()
        after = canvas.to_screen(point)
        assert abs(after.x() - before.x()) < 0.5 and abs(after.y() - before.y()) < 0.5


def test_settings_offer_only_light_and_dark_and_no_custom_styles(window: MainWindow) -> None:
    from PySide6.QtWidgets import QPushButton

    modes = [window.appearance_box.itemData(i) for i in range(window.appearance_box.count())]
    assert modes == ["light", "dark"]
    texts = {b.text() for b in window.findChildren(QPushButton)}
    assert "Customise…" not in texts and "Keep this look…" not in texts


def test_an_old_automatic_setting_means_light(tmp_path: Path) -> None:
    from PySide6.QtCore import QSettings

    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    settings.setValue("appearance", "auto")
    window = MainWindow(settings=settings)
    assert window.appearance_box.currentData() == "light"
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()
