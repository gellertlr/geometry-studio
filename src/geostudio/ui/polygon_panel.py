"""Property tabs for triangles, quadrilaterals and regular polygons."""

from collections.abc import Callable
from functools import partial
from typing import Any

from PySide6.QtWidgets import (
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from geostudio.model import constraints
from geostudio.model.annotations import AngleStyle, Construction, ConstructionKind, ExteriorAngle
from geostudio.model.editing import set_angle, set_side_length
from geostudio.model.factory import change_quad_kind, regular_points
from geostudio.model.geometry import distance
from geostudio.model.shapes import (
    MAX_REGULAR_SIDES,
    MIN_REGULAR_SIDES,
    POLYGON_NAMES,
    Polygon,
    QuadKind,
    Quadrilateral,
    RegularPolygon,
    Triangle,
    TriangleKind,
)
from geostudio.model.side_marks import (
    NEEDS_EQUAL,
    NEEDS_PARALLEL,
    equal_group,
    parallel_group,
    set_group_mark,
)
from geostudio.ui.fields import (
    LINE_CHOICES,
    SHADING_CHOICES,
    ShapeFields,
    check_box,
    combo_box,
    count_box,
    item,
    lock_while_checked,
    whole,
)

TRIANGLE_NAMES = {
    TriangleKind.SCALENE: "Scalene",
    TriangleKind.ISOSCELES: "Isosceles",
    TriangleKind.EQUILATERAL: "Equilateral",
    TriangleKind.RIGHT: "Right-angled",
    TriangleKind.RIGHT_ISOSCELES: "Right-angled isosceles",
    TriangleKind.ACUTE: "Acute",
    TriangleKind.OBTUSE: "Obtuse",
}
QUAD_NAMES = {
    QuadKind.SQUARE: "Square",
    QuadKind.RECTANGLE: "Rectangle",
    QuadKind.PARALLELOGRAM: "Parallelogram",
    QuadKind.RHOMBUS: "Rhombus",
    QuadKind.TRAPEZIUM: "Trapezium",
    QuadKind.KITE: "Kite",
    QuadKind.IRREGULAR: "Irregular quadrilateral",
}
CONSTRUCTION_NAMES = {
    ConstructionKind.ALTITUDE: "Altitude",
    ConstructionKind.MEDIAN: "Median",
    ConstructionKind.ANGLE_BISECTOR: "Angle bisector",
}


def change_kind(shape: Triangle, kind: TriangleKind, special: int) -> None:
    """Switch triangle type, reshaping it and its right-angle marker to match."""
    shape.points = constraints.apply_kind(shape, kind, special)
    shape.kind, shape.special_vertex = kind, special
    has_right_angle = kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES)
    for i, mark in enumerate(shape.angles):
        if has_right_angle and i == special:
            mark.style = AngleStyle.RIGHT
        elif mark.style == AngleStyle.RIGHT and abs(shape.angle(i) - 90) > 0.05:
            mark.style = AngleStyle.NONE


def _central_angle(number: int, shape: Any) -> Any:
    return shape.central_angles[number]


def shape_centre_name(shape: RegularPolygon) -> str:
    """The letter for the centre in angle names such as AOE."""
    return shape.centre_label.strip() or "O"


def change_sides(shape: RegularPolygon, count: int) -> None:
    """Change how many sides a regular polygon has, keeping its size and centre."""
    centre = shape.centre()
    radius = distance(centre, shape.points[0])
    shape.points = regular_points(count, centre, radius)
    used = {mark.label for mark in shape.vertices}
    shape.pad_marks()
    spare = iter(c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c not in used)
    if any(used):
        for mark in shape.vertices:
            mark.label = mark.label or next(spare)
    shape.exterior_angles = [e for e in shape.exterior_angles if e.vertex < count]


def _set_length(index: int, shape: Polygon, centimetres: float) -> None:
    set_side_length(shape, index, centimetres * 10)


def _set_angle(index: int, shape: Polygon, degrees: float) -> None:
    set_angle(shape, index, degrees)


def _exterior_mark(position: int, shape: Polygon) -> Any:
    return shape.exterior_angles[position].mark


class PolygonFields(ShapeFields):
    """The tabs shown for a polygon."""

    def __init__(self, editor: Any, shape: Polygon) -> None:
        super().__init__(editor, shape)
        self.shape = shape
        self.names = [mark.label or str(i + 1) for i, mark in enumerate(shape.vertices)]

    def title(self) -> str:
        """Heading, e.g. "Rectangle ABCD"."""
        shape = self.shape
        if isinstance(shape, Triangle):
            kind = "Triangle"
        elif isinstance(shape, Quadrilateral):
            kind = QUAD_NAMES[shape.kind]
        else:
            kind = POLYGON_NAMES[shape.count]
        return f"{kind} {''.join(self.names)}"

    def tabs(self) -> list[tuple[str, Any]]:
        """(title, builder) pairs."""
        return [
            ("Sizes", self.shape_tab),
            ("Name the corners", self.vertex_tab),
            ("Mark the angles", self.angle_tab),
            ("Label the sides", self.side_tab),
            ("More things to add", self.extras_tab),
        ]

    def _side_name(self, index: int) -> str:
        return self.names[index] + self.names[(index + 1) % self.shape.count]

    # Shape ---------------------------------------------------------------------------

    def shape_tab(self, layout: QVBoxLayout) -> None:
        """Type, exact values and shading."""
        shape = self.shape
        form = QFormLayout()
        if isinstance(shape, Triangle):
            self._triangle_type(form, shape)
        elif isinstance(shape, Quadrilateral):
            form.addRow(
                "Type",
                combo_box(
                    [(title, k) for k, title in QUAD_NAMES.items()],
                    shape.kind,
                    lambda k: self.edit(lambda s: change_quad_kind(s, k)),
                    "quad_kind",
                ),
            )
        else:
            form.addRow(
                "Sides",
                count_box(
                    shape.count,
                    MIN_REGULAR_SIDES,
                    MAX_REGULAR_SIDES,
                    lambda n: self.edit(lambda s: change_sides(s, n)),
                    "side_count",
                ),
            )
        form.addRow(
            "Shading",
            self.choice(SHADING_CHOICES, whole, "shading", shape.shading, "shading"),
        )
        layout.addLayout(form)

        lengths = QGroupBox("Side lengths (cm)")
        length_form = QFormLayout(lengths)
        for i in range(shape.count):
            length_form.addRow(
                self._side_name(i),
                self.number(
                    shape.side_length(i) / 10,
                    partial(_set_length, i),
                    f"length{i}",
                ),
            )
        layout.addWidget(lengths)

        angles = QGroupBox("Angles (degrees)")
        angle_form = QFormLayout(angles)
        for i in range(shape.count):
            field = self.number(
                shape.angle(i),
                partial(_set_angle, i),
                f"degrees{i}",
                decimals=1,
            )
            field.setReadOnly(isinstance(shape, RegularPolygon))
            angle_form.addRow(f"∠{self.names[i]}", field)
        layout.addWidget(angles)

    def _triangle_type(self, form: QFormLayout, shape: Triangle) -> None:
        form.addRow(
            "Type",
            combo_box(
                [(title, k) for k, title in TRIANGLE_NAMES.items()],
                shape.kind,
                lambda k: self.edit(lambda s: change_kind(s, k, s.special_vertex)),
                "kind",
            ),
        )
        if shape.kind in (
            TriangleKind.ISOSCELES,
            TriangleKind.RIGHT,
            TriangleKind.RIGHT_ISOSCELES,
        ):
            form.addRow(
                "Apex" if shape.kind == TriangleKind.ISOSCELES else "Right angle at",
                combo_box(
                    [(name, i) for i, name in enumerate(self.names)],
                    shape.special_vertex,
                    lambda i: self.edit(lambda s: change_kind(s, s.kind, i)),
                    "special",
                ),
            )

    # Marks ---------------------------------------------------------------------------

    def vertex_tab(self, layout: QVBoxLayout) -> None:
        """Corner labels and dots."""
        for i, mark in enumerate(self.shape.vertices):
            box = QGroupBox(f"Vertex {self.names[i]}")
            form = QFormLayout(box)
            at = item("vertices", i)
            form.addRow("Label", self.text(at, "label", mark.label, f"vertex{i}"))
            form.addRow(self.check("Italic", at, "italic", mark.italic, f"italic{i}"))
            form.addRow(self.check("Dot", at, "dot", mark.dot, f"dot{i}"))
            layout.addWidget(box)

    def angle_tab(self, layout: QVBoxLayout) -> None:
        """Interior angle markings."""
        for i, mark in enumerate(self.shape.angles):
            box = QGroupBox(f"∠{self.names[i]}")
            self.angle_mark(
                QFormLayout(box), mark, item("angles", i), f"angle{i}", self.shape.angle(i)
            )
            layout.addWidget(box)

    def side_put(self, index: int, attribute: str) -> Callable[[Any], None]:
        """A callback that sets a mark of one side, and of every side tied to it, in one step."""

        def apply(value: Any) -> None:
            self.editor.edit_diagram(
                lambda diagram: set_group_mark(diagram, self.shape_id, index, attribute, value)
            )

        return apply

    def side_tab(self, layout: QVBoxLayout) -> None:
        """Side labels, ticks, arrows, line style and midpoints."""
        for i, mark in enumerate(self.shape.sides):
            box = QGroupBox(f"Side {self._side_name(i)}")
            form = QFormLayout(box)
            at = item("sides", i)
            label_box = self.text(at, "label", mark.label, f"side{i}")
            form.addRow("Label", label_box)
            measured = self.check(
                "Show the measured length", at, "show_value", mark.show_value, f"show_value{i}"
            )
            form.addRow(measured)
            lock_while_checked(measured, label_box)
            form.addRow(
                self.check(
                    "Keep the label level", at, "horizontal", mark.horizontal, f"horizontal{i}"
                )
            )
            diagram = self.editor.diagram
            # Marks that say "equal" or "parallel" need a side to be equal or parallel to.
            # Marks that are already there can still be taken off.
            can_equal = bool(equal_group(diagram, self.shape.id, i)) or mark.ticks > 0
            can_parallel = bool(parallel_group(diagram, self.shape.id, i)) or mark.arrows > 0
            ticks = count_box(mark.ticks, 0, 3, self.side_put(i, "ticks"), f"ticks{i}")
            arrows = count_box(mark.arrows, 0, 3, self.side_put(i, "arrows"), f"arrows{i}")
            reverse = check_box(
                "Point the arrows the other way",
                mark.reverse_arrows,
                self.side_put(i, "reverse_arrows"),
                f"reverse{i}",
            )
            for control, allowed, hint in (
                (ticks, can_equal, NEEDS_EQUAL),
                (arrows, can_parallel, NEEDS_PARALLEL),
                (reverse, can_parallel, NEEDS_PARALLEL),
            ):
                control.setEnabled(allowed)
                if not allowed:
                    control.setToolTip(hint)
            form.addRow("Equal-side marks", ticks)
            form.addRow("Parallel arrows", arrows)
            form.addRow(reverse)
            if not (can_equal and can_parallel):
                note = QLabel(NEEDS_EQUAL if not can_equal else NEEDS_PARALLEL)
                note.setObjectName("hint")
                note.setWordWrap(True)
                form.addRow(note)
            form.addRow(
                "Line",
                self.choice(LINE_CHOICES, at, "line_style", mark.line_style, f"line{i}"),
            )
            form.addRow(
                self.check(
                    "Dot at midpoint", at, "midpoint_dot", mark.midpoint_dot, f"midpoint_dot{i}"
                )
            )
            form.addRow(
                "Midpoint label",
                self.text(at, "midpoint_label", mark.midpoint_label, f"midpoint{i}"),
            )
            layout.addWidget(box)

    # Extras --------------------------------------------------------------------------

    def extras_tab(self, layout: QVBoxLayout) -> None:
        """What is particular to this kind of polygon, then exterior angles."""
        if isinstance(self.shape, Triangle):
            self._construction_box(layout, self.shape)
        elif isinstance(self.shape, Quadrilateral):
            self._diagonal_box(layout, self.shape)
        elif isinstance(self.shape, RegularPolygon):
            self._centre_box(layout, self.shape)
        for i in range(self.shape.count):
            self._exterior_box(layout, i)

    def _diagonal_box(self, layout: QVBoxLayout, shape: Quadrilateral) -> None:
        box = QGroupBox("Diagonals")
        form = QFormLayout(box)
        names = self.names
        for number, title in enumerate((names[0] + names[2], names[1] + names[3])):
            form.addRow(
                check_box(
                    f"Diagonal {title}",
                    shape.diagonals[number],
                    partial(self._set_diagonal, number),
                    f"diagonal{number}",
                )
            )
        form.addRow(
            "Line",
            self.choice(
                LINE_CHOICES, whole, "diagonal_style", shape.diagonal_style, "diagonal_style"
            ),
        )
        form.addRow(
            self.check(
                "Dot where they cross",
                whole,
                "intersection_dot",
                shape.intersection_dot,
                "intersection_dot",
            )
        )
        form.addRow(
            "Crossing label",
            self.text(whole, "intersection_label", shape.intersection_label, "intersection"),
        )
        layout.addWidget(box)

    def _set_diagonal(self, number: int, shown: bool) -> None:
        self.edit(lambda s: s.diagonals.__setitem__(number, shown))

    def _centre_box(self, layout: QVBoxLayout, shape: RegularPolygon) -> None:
        box = QGroupBox("Centre")
        form = QFormLayout(box)
        form.addRow(
            self.check("Centre point", whole, "show_centre", shape.show_centre, "show_centre")
        )
        form.addRow(
            "Centre label",
            self.text(whole, "centre_label", shape.centre_label, "centre_label"),
        )
        layout.addWidget(box)
        self._radii_box(layout, shape)

    def _set_radius(self, number: int, shown: bool) -> None:
        self.edit(lambda s: s.radii.__setitem__(number, shown))

    def _all_radii(self, shown: bool) -> None:
        self.edit(lambda s: s.set_all_radii(shown))

    def _radii_box(self, layout: QVBoxLayout, shape: RegularPolygon) -> None:
        """Choose which radii to draw, then mark the angle between each neighbouring pair."""
        box = QGroupBox("Radii")
        grid = QGridLayout(box)
        for i in range(shape.count):
            grid.addWidget(
                check_box(
                    self.names[i],
                    shape.radii[i],
                    partial(self._set_radius, i),
                    f"radius{i}",
                ),
                i // 4,
                i % 4,
            )
        buttons = QHBoxLayout()
        for title, shown in (("All", True), ("None", False)):
            button = QPushButton(title)
            button.setObjectName(f"radii_{title.lower()}")
            button.clicked.connect(lambda _=False, shown=shown: self._all_radii(shown))
            buttons.addWidget(button)
        grid.addLayout(buttons, shape.count // 4 + 1, 0, 1, 4)
        layout.addWidget(box)
        centre = shape_centre_name(shape)
        for first, second in shape.radius_gaps():
            title = f"Angle {self.names[first]}{centre}{self.names[second]}"
            group = QGroupBox(title)
            self.angle_mark(
                QFormLayout(group),
                shape.central_angles[first],
                partial(_central_angle, first),
                f"central{first}",
                shape.gap_sweep(first, second),
            )
            layout.addWidget(group)

    def _construction_box(self, layout: QVBoxLayout, shape: Triangle) -> None:
        box = QGroupBox("Construction lines")
        box_layout = QGridLayout(box)
        wanted = [
            (f"{title} from {self.names[i]}", kind, i)
            for kind, title in CONSTRUCTION_NAMES.items()
            for i in range(3)
        ]
        wanted += [
            (
                f"Perpendicular bisector of {self._side_name(i)}",
                ConstructionKind.PERPENDICULAR_BISECTOR,
                i,
            )
            for i in range(3)
        ]
        for row_number, (title, kind, i) in enumerate(wanted):
            position = next(
                (n for n, c in enumerate(shape.constructions) if c.kind == kind and c.index == i),
                None,
            )
            row = QHBoxLayout()
            row.addWidget(
                check_box(
                    title,
                    position is not None,
                    partial(self._toggle_construction, kind, i),
                    f"{kind.value}{i}",
                ),
                1,
            )
            if position is not None:
                field = self.text(
                    item("constructions", position),
                    "foot_label",
                    shape.constructions[position].foot_label,
                    f"{kind.value}{i}_foot",
                )
                field.setPlaceholderText("label")
                field.setFixedWidth(48)
                row.addWidget(field)
            box_layout.addLayout(row, row_number, 0)
        layout.addWidget(box)

    def _exterior_box(self, layout: QVBoxLayout, vertex: int) -> None:
        shape, names = self.shape, self.names
        found = next((n for n, e in enumerate(shape.exterior_angles) if e.vertex == vertex), None)
        box = QGroupBox(f"Exterior angle at {names[vertex]}")
        form = QFormLayout(box)
        form.addRow(
            check_box(
                "Show",
                found is not None,
                partial(self._toggle_exterior, vertex),
                f"exterior{vertex}",
            )
        )
        if found is not None:
            exterior = shape.exterior_angles[found]
            following = names[(vertex + 1) % shape.count]
            form.addRow(
                "Extend",
                self.choice(
                    [
                        (f"Side {names[vertex - 1]}{names[vertex]}", True),
                        (f"Side {following}{names[vertex]}", False),
                    ],
                    item("exterior_angles", found),
                    "extend_previous",
                    exterior.extend_previous,
                    f"extend{vertex}",
                ),
            )
            self.angle_mark(
                form,
                exterior.mark,
                partial(_exterior_mark, found),
                f"exterior{vertex}",
            )
        layout.addWidget(box)

    def _toggle_construction(self, kind: ConstructionKind, index: int, on: bool) -> None:
        def change(shape: Triangle) -> None:
            shape.constructions = [
                c for c in shape.constructions if not (c.kind == kind and c.index == index)
            ]
            if on:
                shape.constructions.append(Construction(kind, index))

        self.edit(change)

    def _toggle_exterior(self, vertex: int, on: bool) -> None:
        def change(shape: Polygon) -> None:
            shape.exterior_angles = [e for e in shape.exterior_angles if e.vertex != vertex]
            if on:
                shape.exterior_angles.append(ExteriorAngle(vertex=vertex))

        self.edit(change)
