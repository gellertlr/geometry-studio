# Geometry Studio

A desktop app for Linux and Windows that draws clean, print-ready geometry diagrams for
Grade 7-9 maths question papers (South African CAPS).

**Status:** early development. Milestones 1 and 2 of 9 are done.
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

In the model and renderer (the editor arrives in milestone 3):

- Triangles: scalene, isosceles, equilateral, right-angled, right-angled isosceles, acute, obtuse,
  with the type held while editing.
- Altitude, median, angle bisector, perpendicular bisector and exterior angles.
- Vertex labels, angle arcs, right-angle squares, angle and side labels, ticks, parallel arrows,
  dashed and dotted lines, grey fill and notes.
- SVG output with text drawn as outlines, so it looks the same on every computer.

## Licence

MIT. See [LICENSE](LICENSE). The bundled DejaVu fonts have their own
[licence](src/geostudio/resources/fonts/LICENSE-DejaVu.txt).
