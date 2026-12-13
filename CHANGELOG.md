# Changelog

## 0.1.5

### Fixed

- The shape panel could need sideways scrolling in Afrikaans with some system fonts (it did on
  Ubuntu). It now widens to fit its contents.

### Changed

- The protractor looks like a school protractor: a clear middle, a frosted band with large bold
  numbers that follow the curve, and a centimetre ruler on the flat edge. A second, blue row
  of numbers counts the other way round; the two rows can be swapped (right-click, View menu or Ctrl+Shift+R).
- The release build keeps its temporary build files for 1 day instead of 90, which saves GitHub Actions storage. The finished downloads stay on the release.

### Added

- **Protractor** (toolbar button, View menu, Ctrl+Shift+P): a see-through protractor laid over the
  diagram for showing a class how to measure an angle. Drag it to move it (its centre mark jumps
  onto nearby corners; hold Shift to switch that off), drag the round handle on the baseline to
  turn it, right-click to flip it over, level it or hide it. While the pointer is over the scale
  a red line shows the reading on the scale. Degree lines run from the centre to the scale every
  10° (90° stronger), as on a real one. Turning sticks to the direction of a nearby side (hold
  Shift to turn freely) and the square handle on the rim resizes it (25 to 100 mm). It is true to size (radius 50 mm), zooms with the
  diagram and is a teaching aid only: it is never saved, exported or copied to Word.

## 0.1.4

### Tests

- The suite runs in about 20 seconds instead of over 4 minutes: each test file shares one main window (reset between tests), and only files marked `themed` build the real stylesheet.

### Added

- **Whole numbers only** (first section of every shape's panel): lengths in whole centimetres
  and angles in whole degrees, for simpler grade 7-9 diagrams. Ticking it rounds the shape in
  one undoable step, typed values are rounded, a dropped handle lands on whole numbers, and
  computed labels are written without decimals. A triangle with whole sides cannot always have
  whole angles; those are shown rounded.
- The angle mark is automatic: an arc, or the little square at exactly 90°. Turning on an
  angle (choosing a mark, ticking Show size or typing a label) gives it this mark.
- Regular polygons: choose which radii to draw, one by one (or All / None). The angle at the
  centre can be marked between each pair of neighbouring drawn radii (for example A and E of a
  hexagon give 240° and 120°). Old files that showed all radii open as before.
- More colour: toolbar icons, shape-list group headings and a coloured edge on each panel
  section, in both light and dark.
- One **Angle** in the shape list instead of six: its type follows its size, and the little
  square appears by itself at exactly 90°. A right-angle mark is only offered (and only drawn)
  on a real right angle, for every shape.
- Changing the language under Settings applies straight away; no restart.
- Drop-down lists show every choice as a plain list (no scroll arrows); a very long list
  gets a scroll bar. The Language box is wider.

### Removed

- Custom styles and user presets ("Customise…", "Keep this look…") and the Automatic colour
  scheme: Settings offers Light and Dark only. A saved Automatic setting now means Light.

### Changed

- Angle values that do not fit inside the angle are shown as plain text just outside the arc,
  with no leader line (a very narrow angle's value sits clear of the sliver). A plain arc you
  choose stays an arc even at 90°; only the automatic mark switches to the little square.
- The home page has no properties panel: it opens on the right when a shape is selected, and
  the drawing stays where it is. The decimal separator, "Not drawn to scale" and the note under
  the picture are in Settings, under "This diagram".
- Parallel arrows and equal-side marks now go on every side the shape's type pairs together
  (both opposite sides of a rectangle, both equal sides of an isosceles triangle, ...) in one
  undoable step, from the panel and the right-click menu.
- Equal-side marks and parallel arrows are only offered where something is really equal or
  parallel. A side shared with another shape (for example a triangle on a square's side) counts:
  it takes on that shape's relations, and the marks go on every side tied to it. Otherwise the
  controls are greyed out with a hint.
- Ticks and arrows on a pair of sides sit in the same order along each side (for example the
  ticks always before the arrow when reading up or left to right), however the side is drawn.
- The equal-side and parallel-arrow controls are greyed out, with a hint, everywhere nothing
  could match: single lines, rays, a transversal, chords, a lone radius. Radii of one circle are
  equal (a diameter and a sector count as two radii each), and the parallel lines of a set are
  parallel and equal. Ticks on a diameter or sector now mark both of its radii.
- The label box of a side, angle, line, radius or chord is greyed out (its text is kept) while
  "Show length" or "Show size" is ticked.

## 0.1.3

### Added

- Warnings for circles (radius, diameter, chord and centre-angle labels that do not match the
  drawing) and for angles between parallel lines that disagree with the drawn transversal.
- File > Open recent lists the last eight diagrams opened or saved.
- Per-shape look: each shape can have its own line thickness, colour, text size, angle arc
  size and equal-side mark length ("Look of this shape" in the panel). Saved in project files.
- New shapes that would sit partly outside the window now bring the whole diagram into view.
- Whole-number boxes line their text up with the other fields.
- Afrikaans: choose the language under Settings (applies on the next start). The whole
  interface, hints, warnings and the "Not drawn to scale" note are translated; anything
  missing falls back to English.
- Plainer wording in menus and the Save picture dialog; clicking a side or angle of a selected
  shape offers its marks.
- The style dialog is in plain words, with a note that points to the per-shape look; colour
  buttons show a proper swatch; the packaged app now includes the Afrikaans translations.
- Dragged points now snap onto a circle's edge.

## 0.1.2

### Added

- Project skeleton with an empty main window.
- ruff, mypy and pytest setup, including a check that `model/` and `render/` do not import Qt.
- GitHub Actions CI for Ubuntu and Windows.
- Geometry maths, triangle types with editing constraints, and annotations.
- SVG renderer with outlined DejaVu text, basic label placement and golden-file tests.
- Diagram JSON serialisation.
- Editor with shape gallery, canvas dragging, property panel and unlimited undo/redo.
- Export to PNG, SVG, PDF and the clipboard, with DPI, margin, background and width options.
- Quadrilaterals, regular polygons and circles with all their features.
- Hatching, midpoint and intersection points.
- Angle arrangements, parallel lines with a transversal and its pair presets, segments, rays
  and lines.
- Several objects on one canvas: snapping to other objects' points, midpoints and lines, grid
  and rotation-step snapping (Shift skips), Duplicate, and a parallel line through a triangle's
  opposite vertex.
- Point and side labels move automatically to clear lines and other labels; dragged labels stay put.
- Save and open `.geostudio` project files, with a prompt before unsaved work is lost.
- Warnings for labels that disagree with the drawing, angle sums and impossible triangles, with
  one-click fixes.
- Bold and Colour style presets, a style dialog and user-saved presets.
- Ten ready-made templates under File > New from template.
- Redesigned front end: modern theme with drawn icons, a plain-language toolbar (Copy for Word,
  Save picture, Settings), a start card with examples on an empty canvas, a bar under the
  selected shape (copy, flip, turn, delete), shape search, double-click to retype a label,
  shorter panel tab names and a live tip in the status bar.
- Light and dark colour schemes (Settings > Colour scheme, Automatic by default) with one calm
  teal-blue accent.
- The property panel is now a set of plainly named sections that open and close (Sizes, Name
  the corners, Mark the angles, Label the sides, More things to add); clicking a side or angle
  on the diagram opens its section.
- A six-step quick tour on first launch, repeatable from Help > Quick tour.
- Packaging: `scripts/build.py` (PyInstaller, smoke test, zip or tar.gz, AppImage), a release
  workflow for version tags, a drawn app icon, and `--self-test` and `--version` options.
- Tests now delete their windows before exit, to stop a Qt crash after the run on CI.
- Fixed number boxes in the panel showing nothing under the new theme.
- Angle labels sit slightly further from their arcs.
