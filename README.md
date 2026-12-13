# Geometry Studio

Draw clean, print-ready geometry diagrams for Grade 7-9 maths question papers (South African
CAPS) and paste them straight into Word. Works on Linux and Windows, with no Python needed to
use a release.

![The editor, drawing an isosceles triangle](docs/screenshots/editing.png)

| Start screen | Dark mode |
|---|---|
| ![Start screen with examples](docs/screenshots/start.png) | ![Dark colour scheme](docs/screenshots/dark.png) |

## Get it

Download the latest file from the project's **Releases** page:

- **Windows:** `GeometryStudio-<version>-windows-x64.zip`. Unzip it anywhere and run
  `GeometryStudio.exe`. Windows may warn that the publisher is unknown, because the app is not
  code-signed: choose *More info*, then *Run anyway*.
- **Linux:** `GeometryStudio-<version>-linux-x86_64.AppImage`. Make it executable
  (`chmod +x GeometryStudio-*.AppImage`) and run it. A `.tar.gz` of the same app is also
  provided; unpack it and run `GeometryStudio/GeometryStudio`.

The first time it starts it offers a short tour; you can repeat it under **Help**.

## Make a diagram in a minute

1. Pick a shape from the list on the left (or start from an example on the start screen).
2. Drag the blue squares to reshape it, or type exact lengths and angles in the panel that
   opens on the right when you click a shape. Click a side or angle to jump to its marks.
3. Press **Copy for Word**, then paste into your document. The picture is 300 DPI.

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
| Decimal comma or point, "Not drawn to scale", a note under the picture | Settings > This diagram |
| Move a label | Drag the label; double-click it to retype it |
| Markings | Right-click a corner or side, or use the panel on the right. An angle mark is an arc, or the little square at exactly 90° |
| Snap | Dragged points snap to other objects' vertices, midpoints and lines; toolbar adds a grid (1 or 5 mm) and a rotation step (1, 5 or 15°). Hold Shift to skip |
| Duplicate | Ctrl+D copies the selected shape (letters become A', B', C') |
| Parallel line | Right-click a triangle's side, then *Add parallel line through opposite vertex* |
| Nudge | Arrow keys (1 mm; with Shift 0,2 mm) |
| Zoom and pan | Mouse wheel; drag empty space or drag with the middle button |
| Save, open, new | Ctrl+S, Ctrl+O, Ctrl+N (Ctrl+Shift+S saves under a new name). Projects are `.geostudio` files. File > New from template gives ready-made starting points, and File > Open recent reopens your last eight diagrams |
| Warnings | A label that disagrees with the drawing, angles that do not add up, or an impossible triangle show a warning in the panel with a fix (*Redraw to match* or *Add "Not drawn to scale"*) |
| Look | Settings > *Look of diagram*: Exam, Bold or Colour. Settings > *Colour scheme*: Light or Dark. *Look of this shape* in a shape's panel changes one shape only |
| Protractor (for teaching) | *Protractor* button or Ctrl+Shift+P lays a see-through protractor over the diagram. Drag it to move it, drag the round handle to turn it (it lines up with a nearby side; Shift turns freely), drag the square handle on the rim to resize it, right-click to reverse the scale (or Ctrl+Shift+R) or flip it. A blue inner row of numbers counts the other way round. The pointer shows its reading. It is never saved or exported |
| Undo, redo, delete | Ctrl+Z, Ctrl+Y, Delete |
| Copy into Word | *Copy for Word* (Ctrl+C), then paste |
| Save as a picture file | *Save picture* (Ctrl+E): PNG, SVG or PDF |

## Language

Geometry Studio speaks English and Afrikaans. Pick the language under **Settings**;
it changes straight away. Translations live in `src/geostudio/translations/`; to add a language,
copy `af.py`, translate it and add the code to `LANGUAGES` in `src/geostudio/i18n.py`.

## Run from source

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.12 if necessary.

```sh
uv sync
uv run geometry-studio
```

`uv run geometry-studio --self-test out.png` renders a sample diagram without opening a window
and exits with 0 on success. `--version` prints the version.

## Check

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run pytest --update-golden   # after an intended change to the drawn output
```

## Build a release locally

```sh
uv run --group build python scripts/build.py              # PyInstaller build, smoke test, archive
uv run --group build python scripts/build.py --appimage   # Linux only: also an AppImage
```

Results are written to `dist/`. The script runs the built program with `--self-test` before
packaging. To publish, set `__version__` in `src/geostudio/__init__.py`, commit, then push a
matching tag (`git tag v0.1.2 && git push origin v0.1.2`). The *Release* workflow builds both
systems and attaches the files to a GitHub Release. `scripts/screenshots.py` retakes the
pictures above.

The full specification is in [SPEC.md](SPEC.md); changes are listed in
[CHANGELOG.md](CHANGELOG.md).

## Licence

MIT. See [LICENSE](LICENSE). The bundled DejaVu fonts have their own
[licence](src/geostudio/resources/fonts/LICENSE-DejaVu.txt).
