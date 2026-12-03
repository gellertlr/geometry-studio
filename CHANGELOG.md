# Changelog

## Unreleased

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
- Angle labels sit slightly further from their arcs.
