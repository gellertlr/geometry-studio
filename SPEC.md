# Geometry Studio specification

## Decisions made after the original prompt

These override the text below where they differ.

- **Decimal separator:** comma (`7,5 cm`), as used in South African school papers.
- **Text in exports:** converted to vector outlines (with `fontTools`), so output does not depend on
  installed fonts. Only bundled fonts can be used.
- **Qt SVG limits:** hatching and arrowheads are drawn as ordinary paths, not SVG patterns, clipping
  or markers.
- **Fixed output width:** only the geometry is rescaled. Font size and line width stay the same.
- **PyInstaller:** GPL with an exception for built apps; accepted as a build tool.
- **PySide6:** depend on `PySide6-Essentials`, which holds every Qt module the app needs.
- **Repository:** the owner creates the GitHub repository and sets it up.
- **Licence holder:** Gellert le Roux.

---

You are building **Geometry Studio**, a cross-platform desktop app (Linux and Windows) for drawing clean, print-ready geometry diagrams for **Grade 7–9 maths question papers** (South African CAPS curriculum, so use SA/British terms: *trapezium*, *co-interior angles*, *vertically opposite angles*). A teacher picks a shape or angle setup, adjusts it, adds markings and labels, then exports an image to paste into a Word or PDF test.

The final output must look like a textbook diagram: thin black lines, consistent fonts, standard maths markings, nothing decorative.

## 0. How to work

1. **Plan first.** Before writing code, give me a short plan: folder structure, main modules, and the milestone order in §9. Ask me up to 5 questions only if something here is genuinely ambiguous. Otherwise use the defaults in this document and carry on.
2. Build **one milestone at a time**. Each one must run, pass its tests, and be committed with a clear message before the next starts.
3. Keep a `README.md` up to date (install, run, build, features) and a `CHANGELOG.md`.
4. I know Python well. Write readable, typed Python, with docstrings on public classes and functions. No clever metaprogramming.
5. If a requirement conflicts with a technical limit, tell me and propose the closest alternative. Don't silently drop it.

## 1. Tech stack (fixed)

- **Python 3.12**, **PySide6** (Qt 6) for the UI.
- **Rendering:** one pipeline only. The geometry model is turned into **SVG** by a pure-Python renderer with no Qt imports. The canvas displays that SVG, and every export is made from it. What you see is exactly what gets exported.
- **Export:** SVG directly; PNG via `QSvgRenderer` → `QImage` at a chosen DPI; PDF via `QPdfWriter` (vector).
- **Packaging:** PyInstaller.
- **Tooling:** `uv` or `pip` with `pyproject.toml`, `ruff` (lint + format), `mypy` (non-strict), `pytest`.
- **Licence:** MIT. Only use dependencies that are LGPL or more permissive.

## 2. Architecture

```
src/geostudio/
  model/        # pure data + geometry maths, no Qt
    geometry.py     # Point, vectors, angle maths, intersections, constraint solving
    shapes.py       # Triangle, Quadrilateral, RegularPolygon, Circle, AngleSetup, LineSet
    annotations.py  # VertexLabel, AngleMark, SideLabel, TickMarks, ParallelArrows, etc.
    document.py     # Diagram = list of objects + page/style settings; JSON (de)serialise
    constraints.py  # keeps shape types valid while editing (e.g. equilateral stays equilateral)
  render/
    svg.py          # Diagram -> SVG string (deterministic output)
    style.py        # Style dataclasses + presets
  ui/               # PySide6 only
    main_window.py, canvas.py, property_panel.py, shape_gallery.py, export_dialog.py
  io/
    export.py       # SVG/PNG/PDF/clipboard
    project.py      # .geostudio files (JSON with schema version)
  app.py            # entry point
tests/
```

- Keep `model/` and `render/` completely free of Qt, so they can be unit-tested headless.
- Use the command pattern for every edit, to give unlimited undo/redo.
- Coordinates are in **millimetres**, because teachers think in printed size. The y-axis points up in the model and is flipped only in the renderer.

## 3. Shapes and setups

Every shape is created from the **gallery** with sensible default proportions, then edited by dragging handles or typing exact values in the property panel.

### Triangles
Choose a type. The type is a **constraint that holds while editing**:
- Scalene (no constraint)
- Isosceles (two equal sides; choose which vertex is the apex)
- Equilateral
- Right-angled (choose the vertex with the right angle)
- Right-angled isosceles
- Acute / obtuse (warn if an edit breaks the type)

Options: show an altitude (dashed line plus a right-angle marker at its foot), median, angle bisector, or perpendicular bisector; extend a side to show an **exterior angle**.

### Quadrilaterals
Square, rectangle, parallelogram, rhombus, trapezium, kite, irregular quadrilateral. Each one keeps its defining properties while editing. Options: show the diagonals, and mark where they intersect.

### Regular polygons
Pentagon to decagon. Options: show the centre, radii, and interior or exterior angles.

### Circles
Centre point (with an optional label, e.g. O), radius line, diameter, chord, tangent (with a right-angle marker at the point of contact), arc, sector (optionally shaded), segment, central angle, inscribed angle, and cyclic quadrilateral. Label the radius length (e.g. `r = 5 cm`) or use a letter.

### Lines and angles
- A single angle of a chosen type: acute, right, obtuse, straight, reflex, revolution. When the type is reflex, the marker draws on the reflex side.
- Angles on a straight line; angles around a point (n rays).
- Vertically opposite angles (two intersecting lines).
- **Two (or three) parallel lines cut by a transversal**, with presets to highlight **corresponding, alternate, or co-interior** pairs.
- Perpendicular lines.
- Line segments, rays (with an arrowhead), and lines (arrowheads at both ends).

### Free composition
A canvas can hold **several objects**, for example a triangle with a line parallel to one side, or two triangles that share a side for congruence or similarity questions. Points can snap to other objects' vertices, midpoints and line positions so diagrams join cleanly.

## 4. Annotations and markings

All of these can be toggled per vertex, side or angle in the property panel, and also via right-click on the canvas.

| Feature | Options |
|---|---|
| **Vertex labels** | Letters (auto A, B, C… or custom). Placed automatically outside the shape on the angle bisector; can be dragged to adjust. Italic or upright. |
| **Angle markers** | Single, double or triple arc (to show equal angles); right-angle square; adjustable arc radius; optional fill (light grey). |
| **Angle labels** | Degree value (`65°`), variable (`x`, `2x + 10°`, `θ`, `α`, `β`), or `?`. Optionally computed from the geometry. Placed inside the arc, or outside with a leader line if space is tight. |
| **Side labels** | Length with a unit (`7 cm`, `12 mm`), a variable (`x`, `3y`), a letter, or `?`. Placed outside the shape, parallel to the side or horizontal (a setting). |
| **Equal-side ticks** | 1, 2 or 3 tick marks per side, to show equal lengths. |
| **Parallel arrows** | `>`, `>>`, `>>>` on lines or sides. |
| **Line styles** | Solid, dashed (construction or hidden), dotted. Arrowheads for rays. |
| **Points** | Dot plus label (midpoint, centre, intersection). |
| **Shading** | None, light grey, or hatching (for regions and sectors). |
| **Note text** | Free text box, e.g. *"Not drawn to scale"* (a one-click option). |

The automatic label placement must avoid overlapping lines and other labels. Use a simple scoring of candidate positions, plus manual dragging as an override.

## 5. Accuracy and validation

- Every shape can be **drawn to scale** from typed values (side lengths and/or angles) or freely dragged.
- If a typed label doesn't match the drawn geometry (e.g. a side is labelled 5 cm but drawn at 7 cm), show a gentle warning and offer either "redraw to match" or "add 'Not drawn to scale'".
- Check angle sums (triangle = 180°, quadrilateral = 360°, straight line = 180°) and the triangle inequality. Don't block the edit; show a warning icon.
- Snap: grid (1 mm / 5 mm), angle snap (1° / 5° / 15°), and snap to points of other objects. Hold Shift to temporarily turn snapping off.

## 6. Styling

- **Global style** plus per-object overrides: line width (default 0.35 mm), line colour (default black), font family (default a clean sans like DejaVu Sans, bundled so output is the same on every OS), font size (default 11 pt at 100 % scale), label italics, arc radius, tick length, dash pattern.
- **Presets:** *Exam (black & white)* is the default. Others: *Bold (projector)* and *Colour (worksheet)*. Users can save their own presets.
- Rotate and flip any object, so the same triangle doesn't always sit on its base.

## 7. UI

- **Left:** shape gallery with thumbnails, grouped as Triangles / Quadrilaterals / Polygons / Circles / Lines & Angles.
- **Centre:** canvas with zoom, pan, an optional grid, selection handles and a rotate handle.
- **Right:** property panel for the selected object. Shows its type, its exact values (editable), and toggles for every annotation on each vertex, side and angle.
- Toolbar: undo/redo, snap toggles, style preset, export.
- Keyboard: Ctrl+Z/Y, Ctrl+C (copy diagram as an image), Delete, arrow keys to nudge, Ctrl+E (export).
- Templates: ready-made examples, e.g. "Find x: isosceles triangle", "Parallel lines – alternate angles", "Circle with tangent". Each one becomes a starting point.
- Light theme, clean, works at 1366×768 and up.

## 8. Export

- Formats: **PNG** (DPI 150/300/600; white or transparent background), **SVG**, **PDF** (vector).
- **Copy to clipboard** as an image, so it pastes straight into Word or LibreOffice.
- Export crops to the content plus an adjustable margin (default 3 mm). An optional fixed output width in mm keeps diagrams the same size across a paper.
- Export the selection only, or the whole canvas.
- Exported files must look identical on Linux and Windows. The bundled fonts guarantee this.

## 9. Milestones

1. **Skeleton and CI:** project layout, `pyproject.toml`, empty window launches, ruff/mypy/pytest set up, GitHub Actions running tests on Ubuntu and Windows.
2. **Model and SVG renderer:** Point/geometry maths, Triangle (all types with constraints), vertex labels, angle arcs, right-angle marker, side labels, ticks. Golden-file SVG tests.
3. **Canvas editing:** display, select, drag vertices with constraints, property panel with exact values, undo/redo.
4. **Export:** PNG/SVG/PDF/clipboard with crop and DPI options.
5. **Quadrilaterals, polygons, circles** (all features in §3).
6. **Lines and angles setups** (parallel lines plus transversal and its presets, vertically opposite angles, angles at a point, reflex angles).
7. **Composition and snapping**, multiple objects, automatic label collision avoidance.
8. **Validation, styling presets, templates, save/load project files.**
9. **Packaging and releases** (see §10), app icon, final README with screenshots.

## 10. GitHub build and releases

Create `.github/workflows/`:
- **`ci.yml`:** runs on every push and PR. Matrix of `ubuntu-latest` and `windows-latest`, Python 3.12. Runs ruff, mypy and pytest. On Linux, run Qt headless (`QT_QPA_PLATFORM=offscreen`; install `libegl1` and the other needed system libraries).
- **`release.yml`:** runs on tags `v*`. Builds with PyInstaller on both OSes:
  - Windows: a one-folder build zipped as `GeometryStudio-<version>-windows-x64.zip` (an optional Inno Setup installer is a stretch goal).
  - Linux: an **AppImage** (preferred) or a `.tar.gz` of the one-folder build.
  - Smoke-test the built app (launch with `--self-test`, which renders a sample diagram to PNG and exits 0), then attach the artifacts to a GitHub Release.
- Add a `scripts/build.py` so I can build locally with the same steps.

## 11. Testing

- Unit tests for the geometry maths and constraints (e.g. an equilateral triangle stays equilateral after any vertex drag; angle sums hold).
- **Golden SVG tests:** render each template and compare it to stored SVGs. Provide a flag to update them.
- Round-trip tests: save → load → render gives the same SVG.
- A smoke test that exports PNG and PDF headless.
- Aim for over 80 % coverage on `model/` and `render/`.

## 12. Definition of done

A teacher on Windows or Linux can download the release, open it without installing Python, and make each of these in under a minute, exporting it as a 300-DPI PNG that pastes cleanly into Word:
1. An isosceles triangle ABC with AB = AC shown by single ticks, base angles marked with equal arcs, and the apex angle labelled `40°` and one base angle `x`.
2. Two parallel lines (with `>` arrows) cut by a transversal, with alternate angles marked, one labelled `72°` and the other `y`.
3. A circle with centre O, radius labelled `5 cm`, and a tangent at P with its right-angle marker.
4. A rectangle PQRS with its diagonals, side lengths `8 cm` and `5 cm`, and "Not drawn to scale".
