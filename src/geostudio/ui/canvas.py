"""The drawing area.

The diagram itself is the SVG from `geostudio.render`, painted unchanged. Handles and the
grid are drawn separately on top and underneath, so they can never reach an export.
"""

import copy
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QByteArray, QEvent, QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QContextMenuEvent,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLineEdit, QMenu, QWidget

from geostudio.model.annotations import AngleMark, AngleStyle, LineStyle, Shading, SideMark
from geostudio.model.commands import ReplaceShape
from geostudio.model.document import Diagram
from geostudio.model.editing import (
    angle_sites,
    handles,
    move_handle,
    rotate,
    segments,
    translate,
)
from geostudio.model.factory import new_element
from geostudio.model.geometry import (
    Point,
    distance,
    distance_to_segment,
    heading,
    point_in_polygon,
)
from geostudio.model.lines import PAIR_NAMES, mark_pair, pair_options
from geostudio.model.shapes import (
    AngleSetup,
    Circle,
    ElementKind,
    LineShape,
    ParallelSet,
    Polygon,
    Quadrilateral,
    RegularPolygon,
    Shape,
)
from geostudio.model.side_marks import NEEDS_EQUAL, NEEDS_PARALLEL, group_for, set_group_mark
from geostudio.model.snapping import (
    SnapKind,
    SnapSettings,
    snap_move,
    snap_point,
    snap_sites,
    snap_turn,
)
from geostudio.model.whole import make_whole
from geostudio.render.primitives import Text
from geostudio.render.svg import Rendering, render
from geostudio.ui.editor import Editor
from geostudio.ui.protractor import RADIUS, Protractor
from geostudio.ui.theme import current
from geostudio.ui.translate import translate_tree

HANDLE_RADIUS = 5.0  # pixels
PICK_RADIUS = 8.0  # pixels
SNAP_RADIUS = 10.0  # pixels
ROTATE_STEM = 12.0  # pixels, on top of the room a label needs
SHADING_NAMES = {
    Shading.NONE: "No shading",
    Shading.GREY: "Grey shading",
    Shading.HATCH: "Hatching",
}


def label_mark(shape: Shape, part: str, index: int) -> Any:
    """The mark whose `offset` positions a label, from the parts of the label's key."""
    if isinstance(shape, Circle):
        if part == "centre":
            return shape.centre_mark
        number = int(part.lstrip("abcdefghijklmnopqrstuvwxyz"))
        element = shape.elements[number]
        if part.startswith("point"):
            return element.points[index]
        if part.startswith("element"):
            return element.mark
        return element.angles[index]
    if isinstance(shape, AngleSetup):
        if part == "vertex":
            return shape.vertex_mark
        if part == "end":
            return shape.rays[index].end
        return shape.rays[index].mark if part == "ray" else shape.angles[index]
    if isinstance(shape, ParallelSet):
        marks = {
            "end": shape.ends,
            "cross": shape.crossings,
            "line": shape.lines,
            "angle": shape.angles,
        }
        return marks[part][index]  # type: ignore[index]
    if isinstance(shape, LineShape):
        return shape.ends[index] if part == "end" else shape.mark
    if part == "vertex":
        return shape.vertices[index]
    if part == "angle":
        return shape.angles[index]
    if part == "side":
        return shape.sides[index]
    if part == "central":
        assert isinstance(shape, RegularPolygon)
        return shape.central_angles[index]
    return shape.exterior_angles[index].mark


@dataclass(frozen=True)
class Target:
    """What is under the pointer.

    `part` is "rotate", "vertex" (any drag handle), "label", "angle", "side" or "body".
    """

    part: str
    shape_id: str
    index: int = 0
    key: str = ""


class Canvas(QWidget):
    """Shows the diagram and lets the user drag it about."""

    protractor_shown = Signal(bool)  # the protractor appeared or was taken away

    def __init__(self, editor: Editor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self.scale = 6.0  # pixels per mm
        self.centre = Point(30.0, 20.0)  # model point in the middle of the widget
        self._keep_view = False
        self.protractor: Protractor | None = None  # the teaching overlay; None while hidden
        self._proto_drag = ""  # "move" or "turn" while the protractor is being dragged
        self._proto_grab = Point(0.0, 0.0)
        self._hover: Point | None = None
        self.show_grid = False
        self.snap = SnapSettings()
        self._snap_marker: Point | None = None
        self._shift = False
        self._reselected = False
        self._rendering: Rendering | None = None
        self._svg = QSvgRenderer()
        self._drag: Target | None = None
        self._drag_start = Point(0, 0)
        self._original: Shape | None = None
        self._preview: Shape | None = None
        self._pan_from: QPointF | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setMinimumSize(300, 300)
        editor.changed.connect(self.refresh)
        editor.selection_changed.connect(self.update)
        editor.selection_changed.connect(self.place_overlays)
        self._welcome: QWidget | None = None
        self._bar: QWidget | None = None
        self.refresh()

    # Coordinates -------------------------------------------------------------------

    def to_screen(self, point: Point) -> QPointF:
        """Widget position of a model point."""
        return QPointF(
            self.width() / 2 + (point.x - self.centre.x) * self.scale,
            self.height() / 2 - (point.y - self.centre.y) * self.scale,
        )

    def to_model(self, position: QPointF) -> Point:
        """Model point at a widget position."""
        return Point(
            self.centre.x + (position.x() - self.width() / 2) / self.scale,
            self.centre.y - (position.y() - self.height() / 2) / self.scale,
        )

    # Drawing -----------------------------------------------------------------------

    def _shown_diagram(self) -> Diagram:
        diagram = self.editor.diagram
        if self._preview is None:
            return diagram
        shapes = [self._preview if s.id == self._preview.id else s for s in diagram.shapes]
        return Diagram(shapes, diagram.notes, diagram.decimal_separator)

    def refresh(self) -> None:
        """Re-render the SVG after the diagram changed."""
        self._rendering = render(self._shown_diagram(), self.editor.style)
        self._svg.load(QByteArray(self._rendering.svg.encode()))
        self.update()
        self.place_overlays()

    def attach_overlays(self, welcome: QWidget, bar: QWidget) -> None:
        """Widgets drawn over the canvas: the start card and the bar under a selected shape."""
        self._welcome, self._bar = welcome, bar
        welcome.setParent(self)
        bar.setParent(self)
        self.place_overlays()

    def place_overlays(self) -> None:
        """Show the start card on an empty canvas, and the bar under the selected shape."""
        diagram = self.editor.diagram
        if self._welcome is not None:
            empty = not diagram.shapes and not diagram.notes
            self._welcome.setVisible(empty)
            self._welcome.move(
                (self.width() - self._welcome.width()) // 2,
                max(10, (self.height() - self._welcome.height()) // 2),
            )
        if self._bar is None:
            return
        shape = self._selected_shape()
        if shape is None or self._drag is not None:
            self._bar.hide()
            return
        if isinstance(shape, Circle):
            middle = self.to_screen(shape.middle)
            bottom, centre_x = middle.y() + shape.radius * self.scale, middle.x()
        else:
            points = [self.to_screen(p) for p in handles(shape)]
            bottom = max(p.y() for p in points)
            centre_x = sum(p.x() for p in points) / len(points)
        # Clear of the vertex letters below the shape.
        style = self.editor.style
        gap = 14 + (style.font_size + 2 * style.label_gap) * self.scale
        x = min(max(8, centre_x - self._bar.width() / 2), self.width() - self._bar.width() - 8)
        y = min(bottom + gap, self.height() - self._bar.height() - 8)
        self._bar.move(int(x), int(y))
        self._bar.show()
        self._bar.raise_()

    def fit(self) -> None:
        """Zoom and centre so the whole diagram is visible."""
        assert self._rendering is not None
        area = self._rendering.area
        if not self.editor.diagram.shapes and not self.editor.diagram.notes:
            self.scale, self.centre = 6.0, Point(30.0, 20.0)
        else:
            fit = min(self.width() / area.width, self.height() / area.height) * 0.78
            self.scale = max(1.0, min(fit, 14.0))
            self.centre = Point((area.left + area.right) / 2, (area.bottom + area.top) / 2)
        self.update()
        self.place_overlays()

    def fit_if_cut_off(self) -> None:
        """Refit when part of the diagram is outside the window, for example a new wide shape."""
        if self._rendering is None:
            return
        area = self._rendering.area
        top_left = self.to_screen(Point(area.left, area.top))
        bottom_right = self.to_screen(Point(area.right, area.bottom))
        inside = (
            top_left.x() >= 0
            and bottom_right.x() <= self.width()
            and min(top_left.y(), bottom_right.y()) >= 0
            and max(top_left.y(), bottom_right.y()) <= self.height()
        )
        if not inside:
            self.fit()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(current().paper))
        if self.show_grid:
            self._paint_grid(painter)
        if self._rendering is not None and self._rendering.items:
            area = self._rendering.area
            corner = self.to_screen(Point(area.left, area.top))
            self._svg.render(
                painter,
                QRectF(corner.x(), corner.y(), area.width * self.scale, area.height * self.scale),
            )
        self._paint_handles(painter)
        if self.protractor is not None:
            self.protractor.paint(painter, self.to_screen, self.scale, self._hover)
        if self._snap_marker is not None:
            at = self.to_screen(self._snap_marker)
            painter.setPen(QPen(QColor("#e65100"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(at, HANDLE_RADIUS + 3, HANDLE_RADIUS + 3)
        painter.end()

    def _paint_grid(self, painter: QPainter) -> None:
        low = self.to_model(QPointF(0, self.height()))
        high = self.to_model(QPointF(self.width(), 0))
        step = 1 if self.scale >= 5 else 5
        for x in range(math.floor(low.x / step) * step, math.ceil(high.x) + 1, step):
            painter.setPen(
                QPen(QColor(current().grid_strong if x % 10 == 0 else current().grid), 1)
            )
            sx = self.to_screen(Point(x, 0)).x()
            painter.drawLine(QPointF(sx, 0), QPointF(sx, self.height()))
        for y in range(math.floor(low.y / step) * step, math.ceil(high.y) + 1, step):
            painter.setPen(
                QPen(QColor(current().grid_strong if y % 10 == 0 else current().grid), 1)
            )
            sy = self.to_screen(Point(0, y)).y()
            painter.drawLine(QPointF(0, sy), QPointF(self.width(), sy))

    def _selected_shape(self) -> Shape | None:
        shape = self.editor.selected
        if shape is not None and self._preview is not None and self._preview.id == shape.id:
            return self._preview
        return shape

    def rotate_handle(self, shape: Shape) -> QPointF:
        """Widget position of the rotate handle, above the shape."""
        middle = self.to_screen(shape.centre())
        if isinstance(shape, Circle):
            top = middle.y() - shape.radius * self.scale
        else:
            top = min(self.to_screen(p).y() for p in handles(shape))
        return QPointF(middle.x(), top - self._stem())

    def _stem(self) -> float:
        """Length of the rotate handle's stem in pixels, long enough to clear a point label."""
        style = self.editor.style
        return ROTATE_STEM + (style.font_size + 2 * style.label_gap) * self.scale

    def _paint_handles(self, painter: QPainter) -> None:
        shape = self._selected_shape()
        if shape is None:
            return
        handle = self.rotate_handle(shape)
        painter.setPen(QPen(QColor(current().accent), 1, Qt.PenStyle.DashLine))
        painter.drawLine(handle, QPointF(handle.x(), handle.y() + HANDLE_RADIUS * 3))
        painter.setPen(QPen(QColor(current().accent), 1.5))
        painter.setBrush(QColor("white"))
        painter.drawEllipse(handle, HANDLE_RADIUS, HANDLE_RADIUS)
        for point in handles(shape):
            at = self.to_screen(point)
            painter.drawRect(
                QRectF(
                    at.x() - HANDLE_RADIUS,
                    at.y() - HANDLE_RADIUS,
                    2 * HANDLE_RADIUS,
                    2 * HANDLE_RADIUS,
                )
            )

    # Protractor --------------------------------------------------------------------

    def set_protractor_visible(self, on: bool) -> None:
        """Lay the protractor over the middle of the view, or take it away again."""
        if not on:
            self.protractor = None
        elif self.protractor is None:
            self.protractor = Protractor(self.centre - Point(0.0, RADIUS / 2))
        self.protractor_shown.emit(self.protractor is not None)
        self.update()

    def flip_protractor(self) -> None:
        """Put the half disc on the other side of the baseline."""
        if self.protractor is not None:
            self.protractor.flipped = not self.protractor.flipped
            self.update()

    def reverse_protractor(self) -> None:
        """Count the protractor's scale from the other end."""
        if self.protractor is not None:
            self.protractor.reversed = not self.protractor.reversed
            self.update()

    def _protractor_part(self, position: QPointF) -> str:
        """ "turn" or "size" over a handle, "move" over the body, "" elsewhere."""
        if self.protractor is None:
            return ""
        point = self.to_model(position)
        if self.protractor.on_turn_handle(point, self.scale):
            return "turn"
        if self.protractor.on_size_handle(point, self.scale):
            return "size"
        return "move" if self.protractor.covers(point) else ""

    def _drag_protractor(self, position: QPointF, shift: bool) -> None:
        """Move or turn the protractor to follow the pointer."""
        protractor = self.protractor
        if protractor is None:
            return
        point = self.to_model(position)
        if self._proto_drag == "turn":
            sides = [] if shift else snap_sites(self.editor.diagram, "")[1]
            protractor.rotate_towards(point, sides)
        elif self._proto_drag == "size":
            protractor.resize_towards(point)
        else:
            centre = point - self._proto_grab
            if not shift:  # the centre mark jumps onto a nearby corner
                reach = 9 / self.scale
                corners = [c for s in self.editor.diagram.shapes for c in handles(s)]
                near = [c for c in corners if distance(c, centre) <= reach]
                if near:
                    centre = min(near, key=lambda c: distance(c, centre))
            protractor.centre = centre
        self.update()

    def protractor_menu(self) -> QMenu:
        """Right-click menu on the protractor."""
        menu = QMenu(self)
        menu.addAction("Reverse scale", self.reverse_protractor)
        menu.addAction("Flip over", self.flip_protractor)
        menu.addAction("Turn flat", self._level_protractor)
        menu.addAction("Hide protractor", lambda: self.set_protractor_visible(False))
        translate_tree(menu)
        return menu

    def _level_protractor(self) -> None:
        if self.protractor is not None:
            self.protractor.rotation = 0.0
            self.update()

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hover = None
        self.update()
        super().leaveEvent(event)

    # Hit testing -------------------------------------------------------------------

    def target_at(self, position: QPointF) -> Target | None:
        """What a click at `position` would act on."""
        point = self.to_model(position)
        tolerance = PICK_RADIUS / self.scale
        shape = self.editor.selected
        if shape is not None:
            handle = self.rotate_handle(shape)
            if math.dist(handle.toTuple(), position.toTuple()) <= PICK_RADIUS:
                return Target("rotate", shape.id)

        # The selected shape wins where shapes overlap.
        shapes = sorted(self.editor.diagram.shapes, key=lambda s: s is not shape)
        for s in shapes:
            # Later handles win, so a circle's point beats its resize handle.
            for i, handle_point in reversed(list(enumerate(handles(s)))):
                if distance(point, handle_point) <= tolerance:
                    return Target("vertex", s.id, i)
        assert self._rendering is not None
        for item in self._rendering.items:
            if isinstance(item, Text) and item.key:
                box = item.bounds(0)
                if box.left <= point.x <= box.right and box.bottom <= point.y <= box.top:
                    owner, _, rest = item.key.partition("/")
                    if owner != "note":
                        part, index = rest.split("/")
                        return Target("label", owner, int(index), part)
        for s in shapes:
            for i, (start, end) in enumerate(segments(s)):
                if distance_to_segment(point, start, end) <= tolerance:
                    return Target("side", s.id, i)
        reach = self.editor.style.arc_radius + 3
        for s in shapes:
            if isinstance(s, Circle):
                if distance(point, s.middle) <= s.radius + tolerance:
                    return Target("body", s.id)
            elif isinstance(s, Polygon):
                if point_in_polygon(point, s.points):
                    nearest = min(range(s.count), key=lambda i: distance(point, s.points[i]))
                    if distance(point, s.points[nearest]) <= reach:
                        return Target("angle", s.id, nearest)
                    return Target("body", s.id)
            else:
                for number, vertex, start_at, sweep in angle_sites(s):
                    inside = (heading(point - vertex) - start_at) % 360 <= sweep
                    if inside and distance(point, vertex) <= reach:
                        return Target("angle", s.id, number)
        return None

    # Dragging ----------------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        position = event.position()
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_from = position
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        part = self._protractor_part(position)
        if part and self.protractor is not None:  # the protractor lies on top of everything
            self._proto_drag = part
            self._proto_grab = self.to_model(position) - self.protractor.centre
            return
        target = self.target_at(position)
        if target is None:
            self.editor.select(None)
            self._pan_from = position  # dragging empty space pans
            return
        self._reselected = (
            self.editor.selected is not None and self.editor.selected.id == target.shape_id
        )
        self.editor.select(target.shape_id)
        if target.part in ("angle", "side") or (target.part == "label"):
            self.editor.focus_part.emit(target.key if target.part == "label" else target.part)
        self._drag = target
        self._drag_start = self.to_model(position)
        self._original = copy.deepcopy(self.editor.diagram.shape(target.shape_id))

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Double-click a label to retype it on the spot."""
        target = self.target_at(event.position())
        if target is not None and target.part == "label":
            self.edit_label(target)

    def edit_label(self, target: Target) -> QLineEdit | None:
        """Show a small text box over a label; Enter or clicking away keeps what was typed."""
        assert self._rendering is not None
        key = f"{target.shape_id}/{target.key}/{target.index}"
        text = next(
            (i for i in self._rendering.items if isinstance(i, Text) and i.key == key), None
        )
        if text is None:
            return None
        shape = self.editor.diagram.shape(target.shape_id)
        mark = label_mark(shape, target.key, target.index)
        box = QLineEdit(mark.label, self)
        box.setObjectName("label_editor")
        box.setFixedWidth(130)
        at = self.to_screen(text.centre)
        box.move(int(at.x() - 65), int(at.y() - box.sizeHint().height() / 2))
        box.setPlaceholderText("type a label")

        def commit() -> None:
            if box.parent() is None:
                return
            value = box.text()
            box.setParent(None)
            box.deleteLater()
            if value != mark.label:
                part, index = target.key, target.index
                self.editor.edit(
                    lambda s: setattr(label_mark(s, part, index), "label", value), target.shape_id
                )

        box.editingFinished.connect(commit)
        box.show()
        box.setFocus()
        box.selectAll()
        return box

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        position = event.position()
        if self._pan_from is not None:
            moved = position - self._pan_from
            self.centre = self.centre + Point(-moved.x() / self.scale, moved.y() / self.scale)
            self._pan_from = position
            self.update()
            self.place_overlays()
            return
        if self._proto_drag:
            shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self._drag_protractor(position, shift)
            return
        if self.protractor is not None:
            self._hover = self.to_model(position)
            self.update()
        if self._drag is None or self._original is None:
            return
        self._shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if self._bar is not None:
            self._bar.hide()
        self._preview = self._dragged(self._drag, self._original, self.to_model(position))
        self.refresh()

    def _dragged(self, target: Target, original: Shape, to: Point) -> Shape:
        shape = copy.deepcopy(original)
        delta = to - self._drag_start
        self._snap_marker = None
        # Shift turns snapping off for this drag.
        settings = SnapSettings(points=False, grid=0.0, angle=1) if self._shift else self.snap
        tolerance = SNAP_RADIUS / self.scale
        diagram = self.editor.diagram
        if target.part == "vertex":
            wanted = handles(original)[target.index] + delta
            found = snap_point(wanted, settings, diagram, original.id, tolerance)
            if found.kind != SnapKind.NONE:
                self._snap_marker = found.point if found.kind != SnapKind.GRID else None
                wanted = found.point
            move_handle(shape, target.index, wanted)
        elif target.part == "rotate":
            middle = original.centre()
            turn = heading(to - middle) - heading(self._drag_start - middle)
            rotate(shape, snap_turn(turn, settings))
        elif target.part == "label":
            mark = label_mark(shape, target.key, target.index)
            mark.offset = mark.offset + delta
        else:
            delta, found = snap_move(original, delta, settings, diagram, tolerance)
            if found.kind in (SnapKind.POINT, SnapKind.LINE):
                self._snap_marker = found.point
            translate(shape, delta)
        return shape

    def reset_interaction(self) -> None:
        """Forget any drag, pan or click in progress and return to the default view."""
        self._drag = self._preview = self._original = self._pan_from = None
        self._snap_marker = None
        self._reselected = False
        self._shift = False
        self._keep_view = False
        self.set_protractor_visible(False)
        self._proto_drag = ""
        self._hover = None
        self.show_grid = False
        self.snap = SnapSettings()
        self.fit()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._pan_from = None
        if self._proto_drag:
            self._proto_drag = ""
            return
        preview, original = self._preview, self._original
        clicked = self._drag if preview is None else None
        self._drag = self._preview = self._original = None
        self._snap_marker = None
        if preview is not None and original is not None and preview != original:
            if preview.whole_numbers:  # a dropped handle lands on whole numbers
                preview = copy.deepcopy(preview)
                make_whole(preview)
            self.editor.history.push(ReplaceShape(original, preview))
        else:
            self.refresh()
        self.place_overlays()
        # Clicking a side or angle of a shape that is already selected offers its marks, so
        # nobody has to know about right-click.
        if clicked is not None and clicked.part in ("side", "angle") and self._reselected:
            self.context_menu(clicked).popup(event.globalPosition().toPoint())

    # Zoom, keys and menus ----------------------------------------------------------

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        self.zoom(1.0015 ** event.angleDelta().y(), event.position())

    def zoom(self, factor: float, about: QPointF | None = None) -> None:
        """Zoom, keeping the model point under `about` where it is."""
        anchor = about or QPointF(self.width() / 2, self.height() / 2)
        before = self.to_model(anchor)
        self.scale = max(1.0, min(self.scale * factor, 60.0))
        self.centre = self.centre + (before - self.to_model(anchor))
        self.update()
        self.place_overlays()

    def keep_view_on_resize(self) -> None:
        """Keep what is on screen where it is during the next resize (the panel shows or hides)."""
        self._keep_view = True

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        old, new = event.oldSize(), event.size()
        if self._keep_view and old.width() > 0 and old != new:
            self._keep_view = False
            # Pin the top-left corner: shift the centre by half of how much the size changed.
            self.centre = Point(
                self.centre.x + (new.width() - old.width()) / (2 * self.scale),
                self.centre.y - (new.height() - old.height()) / (2 * self.scale),
            )
        self.update()
        self.place_overlays()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        arrows = {
            Qt.Key.Key_Left: Point(-1, 0),
            Qt.Key.Key_Right: Point(1, 0),
            Qt.Key.Key_Up: Point(0, 1),
            Qt.Key.Key_Down: Point(0, -1),
        }
        step = arrows.get(Qt.Key(event.key()))
        shape = self.editor.selected
        if step is None or shape is None:
            super().keyPressEvent(event)
            return
        # Shift gives a fine nudge.
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            step = step * 0.2
        self.editor.edit(lambda s: translate(s, step), merge_key=f"nudge:{shape.id}")

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802
        if self._protractor_part(QPointF(event.pos())):
            self.protractor_menu().exec(QPoint(event.globalPos()))
            return
        target = self.target_at(QPointF(event.pos()))
        if target is None:
            return
        self.editor.select(target.shape_id)
        self.context_menu(target).exec(QPoint(event.globalPos()))

    def context_menu(self, target: Target) -> QMenu:
        """Right-click menu for the marks on whatever was clicked."""
        menu = QMenu(self)
        shape = self.editor.diagram.shape(target.shape_id)
        part = target.key if target.part == "label" else target.part
        heading = {"side": "This side", "angle": "This angle", "vertex": "This corner"}.get(part)
        if heading and not isinstance(shape, Circle):
            menu.addSection(heading)
        if isinstance(shape, Circle):
            self._circle_menu(menu, shape)
        elif isinstance(shape, Polygon):
            self._polygon_menu(menu, shape, target)
        else:
            self._straight_menu(menu, shape, target)
        menu.addSeparator()
        copy_action = menu.addAction("Duplicate")
        copy_action.triggered.connect(lambda _=False: self.editor.duplicate_selected())
        if menu.actions():
            menu.addSeparator()
        menu.addAction("Delete").triggered.connect(self.editor.delete_selected)
        translate_tree(menu)
        return menu

    def _entry(
        self,
        menu: QMenu,
        shape_id: str,
        title: str,
        change: Callable[[Any], None],
        checked: bool | None = None,
    ) -> None:
        item = menu.addAction(title)
        if checked is not None:
            item.setCheckable(True)
            item.setChecked(checked)
        item.triggered.connect(lambda _=False: self.editor.edit(change, shape_id))

    def _angle_entries(
        self,
        menu: QMenu,
        shape_id: str,
        mark: AngleMark,
        locate: Callable[[Any], AngleMark],
        degrees: float | None = None,
    ) -> None:
        def choose(style: AngleStyle, arcs: int) -> Callable[[Any], None]:
            def change(shape: Any) -> None:
                locate(shape).style, locate(shape).arcs = style, arcs

            return change

        for title, style, arcs in (
            ("No angle mark", AngleStyle.NONE, 1),
            ("Angle mark (automatic)", AngleStyle.AUTO, 1),
            ("Single arc", AngleStyle.ARC, 1),
            ("Double arc (for equal angles)", AngleStyle.ARC, 2),
            ("Triple arc (for equal angles)", AngleStyle.ARC, 3),
            ("Right angle (little square)", AngleStyle.RIGHT, 1),
        ):
            if style == AngleStyle.RIGHT and degrees is not None and abs(degrees - 90) > 0.05:
                continue  # the square is only for a real right angle
            current = mark.style == style and (style not in (AngleStyle.ARC,) or mark.arcs == arcs)
            self._entry(menu, shape_id, title, choose(style, arcs), current)
        menu.addSeparator()
        self._entry(
            menu,
            shape_id,
            "Show the angle size",
            lambda s: _toggle_value(locate(s), not mark.show_value),
            mark.show_value,
        )

    def _line_entries(
        self,
        menu: QMenu,
        shape_id: str,
        mark: SideMark,
        locate: Callable[[Any], SideMark],
        side: int | None = None,
    ) -> None:
        """Entries for a line's marks. `side` is given for a polygon side, so that equal-side
        marks and parallel arrows also go on the sides the shape's type pairs it with."""

        def put(name: str, value: object) -> Callable[[Any], None]:
            return lambda s: setattr(locate(s), name, value)

        def group_entry(name: str, count: int, title: str, current: int) -> None:
            """A tick or arrow entry for a polygon side: it marks every tied side, and is
            greyed out, with a hint, when there is no side to be equal or parallel to."""
            if side is None:
                self._entry(menu, shape_id, title, put(name, count), current == count)
                return
            item = menu.addAction(title)
            item.setCheckable(True)
            item.setChecked(current == count)
            item.triggered.connect(
                lambda _=False: self.editor.edit_diagram(
                    lambda d: set_group_mark(d, shape_id, side, name, count)
                )
            )
            if not group_for(self.editor.diagram, shape_id, side, name) and not current:
                item.setEnabled(False)
                item.setToolTip(NEEDS_EQUAL if name == "ticks" else NEEDS_PARALLEL)

        for count, title in enumerate(
            (
                "No equal-side marks",
                "One equal-side mark",
                "Two equal-side marks",
                "Three equal-side marks",
            )
        ):
            group_entry("ticks", count, title, mark.ticks)
        menu.addSeparator()
        for count, title in enumerate(
            ("No parallel arrows", "Parallel arrow >", "Parallel arrows >>", "Parallel arrows >>>")
        ):
            group_entry("arrows", count, title, mark.arrows)
        menu.addSeparator()
        for style in LineStyle:
            self._entry(
                menu,
                shape_id,
                f"{style.value.title()} line",
                put("line_style", style),
                mark.line_style == style,
            )
        menu.addSeparator()
        for title, name in (
            ("Show the length", "show_value"),
            ("Dot at the middle", "midpoint_dot"),
        ):
            current = getattr(mark, name)
            self._entry(menu, shape_id, title, put(name, not current), current)

    def _polygon_menu(self, menu: QMenu, shape: Polygon, target: Target) -> None:
        i = target.index
        part = target.key if target.part == "label" else target.part

        def action(title: str, change: Callable[[Any], None], checked: bool | None = None) -> None:
            self._entry(menu, shape.id, title, change, checked)

        def put(name: str, value: object) -> Callable[[Any], None]:
            return lambda s: setattr(s, name, value)

        if part in ("vertex", "angle") and i < shape.count:
            self._angle_entries(
                menu, shape.id, shape.angles[i], lambda s: s.angles[i], shape.angle(i)
            )
            dot = shape.vertices[i].dot
            action("Dot at this corner", lambda s: setattr(s.vertices[i], "dot", not dot), dot)
        elif part == "side" and i < shape.count:
            self._line_entries(menu, shape.id, shape.sides[i], lambda s: s.sides[i], i)
            if shape.count == 3:
                menu.addSeparator()
                through = menu.addAction("Add parallel line through opposite vertex")
                through.triggered.connect(
                    lambda _=False: self.editor.add_parallel_through(shape.id, i)
                )
        else:
            for shading in Shading:
                action(SHADING_NAMES[shading], put("shading", shading), shape.shading == shading)
            if isinstance(shape, Quadrilateral):
                menu.addSeparator()
                shown = not all(shape.diagonals)
                action("Diagonals", put("diagonals", [shown, shown]), not shown)
            if isinstance(shape, RegularPolygon):
                menu.addSeparator()
                action(
                    "Centre point",
                    put("show_centre", not shape.show_centre),
                    shape.show_centre,
                )
                action(
                    "Radii",
                    lambda s: s.set_all_radii(not s.show_radii),
                    shape.show_radii,
                )

    def _straight_menu(
        self, menu: QMenu, shape: AngleSetup | ParallelSet | LineShape, target: Target
    ) -> None:
        i = target.index
        part = target.key if target.part == "label" else target.part
        if part == "angle" and not isinstance(shape, LineShape):
            self._angle_entries(
                menu, shape.id, shape.angles[i], lambda s: s.angles[i], shape.sector(i)[1]
            )
        elif part in ("side", "line", "ray"):
            if isinstance(shape, LineShape):
                self._line_entries(menu, shape.id, shape.mark, lambda s: s.mark, 0)
            elif isinstance(shape, AngleSetup):
                self._line_entries(menu, shape.id, shape.rays[i].mark, lambda s: s.rays[i].mark, i)
            else:
                self._line_entries(menu, shape.id, shape.lines[i], lambda s: s.lines[i], i)
        if isinstance(shape, ParallelSet):
            menu.addSeparator()
            pairs = menu.addMenu("Highlight a pair")
            for kind, title in PAIR_NAMES.items():
                for option in range(pair_options(kind)):

                    def change(s: Any, kind: Any = kind, option: int = option) -> None:
                        mark_pair(s, kind, option)

                    self._entry(pairs, shape.id, f"{title} {option + 1}", change)

    def _circle_menu(self, menu: QMenu, shape: Circle) -> None:
        add = menu.addMenu("Add")
        used = self.editor.diagram.used_labels()
        for kind in ElementKind:

            def change(circle: Circle, kind: ElementKind = kind) -> None:
                circle.elements.append(new_element(kind, used))

            self._entry(add, shape.id, kind.value.replace("_", " ").capitalize(), change)
        self._entry(
            menu,
            shape.id,
            "Show centre",
            lambda c: setattr(c, "show_centre", not c.show_centre),
            shape.show_centre,
        )


def _toggle_value(mark: AngleMark, on: bool) -> None:
    """Show or hide an angle's size; showing it also turns on a mark that was off."""
    mark.show_value = on
    if on:
        mark.turn_on()
