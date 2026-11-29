"""The drawing area.

The diagram itself is the SVG from `geostudio.render`, painted unchanged. Handles and the
grid are drawn separately on top and underneath, so they can never reach an export.
"""

import copy
import math
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QByteArray, QPoint, QPointF, QRectF, Qt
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
from PySide6.QtWidgets import QMenu, QWidget

from geostudio.model import constraints
from geostudio.model.annotations import AngleMark, AngleStyle, LineStyle, SideMark, VertexMark
from geostudio.model.commands import ReplaceShape
from geostudio.model.document import Diagram
from geostudio.model.geometry import (
    Point,
    centroid,
    distance,
    distance_to_segment,
    heading,
    point_in_polygon,
)
from geostudio.model.shapes import Triangle
from geostudio.model.transforms import rotate, translate
from geostudio.render.primitives import Text
from geostudio.render.svg import Rendering, render
from geostudio.ui.editor import Editor

HANDLE_RADIUS = 5.0  # pixels
PICK_RADIUS = 8.0  # pixels
ROTATE_STEM = 12.0  # pixels, on top of the room a label needs
ACCENT = QColor("#1565c0")


@dataclass(frozen=True)
class Target:
    """What is under the pointer: a rotate handle, vertex, label, angle, side or body."""

    part: str
    shape_id: str
    index: int = 0
    key: str = ""


class Canvas(QWidget):
    """Shows the diagram and lets the user drag it about."""

    def __init__(self, editor: Editor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self.scale = 6.0  # pixels per mm
        self.centre = Point(30.0, 20.0)  # model point in the middle of the widget
        self.show_grid = False
        self._rendering: Rendering | None = None
        self._svg = QSvgRenderer()
        self._drag: Target | None = None
        self._drag_start = Point(0, 0)
        self._original: Triangle | None = None
        self._preview: Triangle | None = None
        self._pan_from: QPointF | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setMinimumSize(300, 300)
        editor.changed.connect(self.refresh)
        editor.selection_changed.connect(self.update)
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

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("white"))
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
        painter.end()

    def _paint_grid(self, painter: QPainter) -> None:
        low = self.to_model(QPointF(0, self.height()))
        high = self.to_model(QPointF(self.width(), 0))
        step = 1 if self.scale >= 5 else 5
        for x in range(math.floor(low.x / step) * step, math.ceil(high.x) + 1, step):
            painter.setPen(QPen(QColor("#d5dde8" if x % 10 == 0 else "#eef1f6"), 1))
            sx = self.to_screen(Point(x, 0)).x()
            painter.drawLine(QPointF(sx, 0), QPointF(sx, self.height()))
        for y in range(math.floor(low.y / step) * step, math.ceil(high.y) + 1, step):
            painter.setPen(QPen(QColor("#d5dde8" if y % 10 == 0 else "#eef1f6"), 1))
            sy = self.to_screen(Point(0, y)).y()
            painter.drawLine(QPointF(0, sy), QPointF(self.width(), sy))

    def _selected_shape(self) -> Triangle | None:
        shape = self.editor.selected
        if shape is not None and self._preview is not None and self._preview.id == shape.id:
            return self._preview
        return shape

    def rotate_handle(self, shape: Triangle) -> QPointF:
        """Widget position of the rotate handle, above the shape."""
        middle = self.to_screen(centroid(shape.points))
        top = min(self.to_screen(p).y() for p in shape.points)
        return QPointF(middle.x(), top - self._stem())

    def _stem(self) -> float:
        """Length of the rotate handle's stem in pixels, long enough to clear a vertex label."""
        style = self.editor.style
        return ROTATE_STEM + (style.font_size + 2 * style.label_gap) * self.scale

    def _paint_handles(self, painter: QPainter) -> None:
        shape = self._selected_shape()
        if shape is None:
            return
        handle = self.rotate_handle(shape)
        painter.setPen(QPen(ACCENT, 1, Qt.PenStyle.DashLine))
        painter.drawLine(handle, QPointF(handle.x(), handle.y() + HANDLE_RADIUS * 3))
        painter.setPen(QPen(ACCENT, 1.5))
        painter.setBrush(QColor("white"))
        painter.drawEllipse(handle, HANDLE_RADIUS, HANDLE_RADIUS)
        for point in shape.points:
            at = self.to_screen(point)
            painter.drawRect(
                QRectF(
                    at.x() - HANDLE_RADIUS,
                    at.y() - HANDLE_RADIUS,
                    2 * HANDLE_RADIUS,
                    2 * HANDLE_RADIUS,
                )
            )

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
            for i, vertex in enumerate(s.points):
                if distance(point, vertex) <= tolerance:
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
            for i in range(3):
                if distance_to_segment(point, s.points[i], s.points[(i + 1) % 3]) <= tolerance:
                    return Target("side", s.id, i)
        reach = self.editor.style.arc_radius + 3
        for s in shapes:
            if point_in_polygon(point, s.points):
                nearest = min(range(3), key=lambda i: distance(point, s.points[i]))
                if distance(point, s.points[nearest]) <= reach:
                    return Target("angle", s.id, nearest)
                return Target("body", s.id)
        return None

    # Dragging ----------------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        position = event.position()
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_from = position
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        target = self.target_at(position)
        if target is None:
            self.editor.select(None)
            self._pan_from = position  # dragging empty space pans
            return
        self.editor.select(target.shape_id)
        self._drag = target
        self._drag_start = self.to_model(position)
        self._original = copy.deepcopy(self.editor.diagram.shape(target.shape_id))

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        position = event.position()
        if self._pan_from is not None:
            moved = position - self._pan_from
            self.centre = self.centre + Point(-moved.x() / self.scale, moved.y() / self.scale)
            self._pan_from = position
            self.update()
            return
        if self._drag is None or self._original is None:
            return
        self._preview = self._dragged(self._drag, self._original, self.to_model(position))
        self.refresh()

    def _dragged(self, target: Target, original: Triangle, to: Point) -> Triangle:
        shape = copy.deepcopy(original)
        delta = to - self._drag_start
        if target.part == "vertex":
            grabbed = original.points[target.index] + delta
            shape.points = constraints.move_vertex(original, target.index, grabbed)
        elif target.part == "rotate":
            middle = centroid(original.points)
            turn = heading(to - middle) - heading(self._drag_start - middle)
            rotate(shape, round(turn))
        elif target.part == "label":
            mark: VertexMark | AngleMark | SideMark
            if target.key == "vertex":
                mark = shape.vertices[target.index]
            elif target.key == "angle":
                mark = shape.angles[target.index]
            elif target.key == "side":
                mark = shape.sides[target.index]
            else:
                mark = shape.exterior_angles[target.index].mark
            mark.offset = mark.offset + delta
        else:
            translate(shape, delta)
        return shape

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._pan_from = None
        preview, original = self._preview, self._original
        self._drag = self._preview = self._original = None
        if preview is not None and original is not None and preview != original:
            self.editor.history.push(ReplaceShape(original, preview))
        else:
            self.refresh()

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

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        self.update()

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
        target = self.target_at(QPointF(event.pos()))
        if target is None:
            return
        self.editor.select(target.shape_id)
        self.context_menu(target).exec(QPoint(event.globalPos()))

    def context_menu(self, target: Target) -> QMenu:
        """Right-click menu for the marks on whatever was clicked."""
        menu = QMenu(self)
        shape = self.editor.diagram.shape(target.shape_id)
        i = target.index

        def action(
            title: str, change: Callable[[Triangle], None], checked: bool | None = None
        ) -> None:
            item = menu.addAction(title)
            if checked is not None:
                item.setCheckable(True)
                item.setChecked(checked)
            item.triggered.connect(lambda: self.editor.edit(change, shape.id))

        part = target.key if target.part == "label" else target.part
        if part in ("vertex", "angle"):
            angle = shape.angles[i]

            def set_angle_mark(style: AngleStyle, arcs: int = 1) -> Callable[[Triangle], None]:
                def change(s: Triangle) -> None:
                    s.angles[i].style, s.angles[i].arcs = style, arcs

                return change

            for title, style, arcs in (
                ("No angle mark", AngleStyle.NONE, 1),
                ("Single arc", AngleStyle.ARC, 1),
                ("Double arc", AngleStyle.ARC, 2),
                ("Triple arc", AngleStyle.ARC, 3),
                ("Right-angle square", AngleStyle.RIGHT, 1),
            ):
                current = angle.style == style and (style != AngleStyle.ARC or angle.arcs == arcs)
                action(title, set_angle_mark(style, arcs), current)
            menu.addSeparator()

            def toggle_value(s: Triangle) -> None:
                s.angles[i].show_value = not s.angles[i].show_value

            def toggle_dot(s: Triangle) -> None:
                s.vertices[i].dot = not s.vertices[i].dot

            action("Show angle size", toggle_value, angle.show_value)
            action("Dot at vertex", toggle_dot, shape.vertices[i].dot)
        elif part == "side":
            side = shape.sides[i]

            def set_side(name: str, value: object) -> Callable[[Triangle], None]:
                return lambda s: setattr(s.sides[i], name, value)

            for count, title in enumerate(("No ticks", "1 tick", "2 ticks", "3 ticks")):
                action(title, set_side("ticks", count), side.ticks == count)
            menu.addSeparator()
            for count, title in enumerate(("No arrows", "Arrows >", "Arrows >>", "Arrows >>>")):
                action(title, set_side("arrows", count), side.arrows == count)
            menu.addSeparator()
            for line_style in LineStyle:
                action(
                    f"{line_style.value.title()} line",
                    set_side("line_style", line_style),
                    side.line_style == line_style,
                )
            menu.addSeparator()
            action("Show length", set_side("show_value", not side.show_value), side.show_value)
        else:
            menu.addAction("Delete").triggered.connect(self.editor.delete_selected)
        return menu
