# Geometry Studio

A desktop app for Linux and Windows that draws clean, print-ready geometry diagrams for
Grade 7-9 maths question papers (South African CAPS).

**Status:** early development. Milestones 1 to 8 of 9 are done: every shape family in the
specification can be drawn, combined, edited, saved and exported.
The full specification is in [SPEC.md](SPEC.md).

## Install

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.12 if necessary.

```sh
uv sync
```

## Run

```sh
uv run geometry-studio
```

## Check

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run pytest --update-golden   # after an intended change to the drawn output
```

## Build

Standalone builds arrive in milestone 9.

## Features

- Triangles: scalene, isosceles, equilateral, right-angled, right-angled isosceles, acute, obtuse,
  with the type held while editing.
- Altitude, median, angle bisector, perpendicular bisector and exterior angles.
- Quadrilaterals: square, rectangle, parallelogram, rhombus, trapezium, kite and irregular, with
  diagonals and their crossing point.
- Regular polygons from pentagon to decagon, with centre, radii, central, interior and exterior
  angles.
- Circles: radius, diameter, chord, tangent, arc, sector, segment, central angle, inscribed angle
  and cyclic quadrilateral. Several can be combined on one circle.
- Grey shading and hatching, and labelled midpoints.
- Single angles (acute to revolution), angles on a straight line or around a point, vertically
  opposite angles and perpendicular lines.
- Two or three parallel lines with a transversal, with presets for corresponding, alternate and
  co-interior angles.
- Line segments, rays and lines.
- Vertex labels, angle arcs, right-angle squares, angle and side labels, ticks, parallel arrows,
  dashed and dotted lines, grey fill and notes.
- SVG output with text drawn as outlines, so it looks the same on every computer.
- Editor: shape gallery, drag vertices, labels and whole shapes, rotate, flip, typed side lengths
  and angles (decimal comma), right-click markings, unlimited undo and redo, grid, zoom and pan.
- Export to PNG (150, 300 or 600 DPI, white or transparent), SVG and vector PDF, or copy the
  picture to the clipboard. Exports are cropped with an adjustable margin and can have a fixed
  width or hold only the selected shape.

## Using the editor

| Action | How |
|---|---|
| Add a shape | Click it in the list on the left |
| Reshape | Drag a square handle at a vertex |
| Move or rotate | Drag inside the shape, or drag the round handle above it |
| Take the tour | Help > Quick tour (it also runs the first time you start the app) |
| Light or dark | Settings > Colour scheme |
| Move a label | Drag the label; double-click it to retype it |
| Markings | Right-click a corner or side, or use the panel on the right |
| Snap | Dragged points snap to other objects' vertices, midpoints and lines; toolbar adds a grid (1 or 5 mm) and a rotation step (1, 5 or 15°). Hold Shift to skip |
| Duplicate | Ctrl+D copies the selected shape (letters become A', B', C') |
| Parallel line | Right-click a triangle's side, then *Add parallel line through opposite vertex* |
| Nudge | Arrow keys (1 mm; with Shift 0,2 mm) |
| Zoom and pan | Mouse wheel; drag empty space or drag with the middle button |
| Save, open, new | Ctrl+S, Ctrl+O, Ctrl+N (Ctrl+Shift+S saves under a new name). Projects are `.geostudio` files. File > New from template gives ready-made starting points |
| Warnings | A label that disagrees with the drawing, angles that do not add up, or an impossible triangle show a warning in the panel with a fix (*Redraw to match* or *Add "Not drawn to scale"*) |
| Style | Toolbar: Exam, Bold or Colour; *Customise* adjusts widths, colours and sizes; *Save style* keeps your own preset |
| Undo, redo, delete | Ctrl+Z, Ctrl+Y, Delete |
| Copy into Word | *Copy for Word* (Ctrl+C), then paste |
| Save as a picture file | *Save picture* (Ctrl+E): PNG, SVG or PDF |

## Licence

MIT. See [LICENSE](LICENSE). The bundled DejaVu fonts have their own
[licence](src/geostudio/resources/fonts/LICENSE-DejaVu.txt).
