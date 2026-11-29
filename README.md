# Geometry Studio

A desktop app for Linux and Windows that draws clean, print-ready geometry diagrams for
Grade 7-9 maths question papers (South African CAPS).

**Status:** early development. Milestone 1 of 9 is done: the project skeleton and an empty window.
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
```

## Build

Standalone builds arrive in milestone 9.

## Features

No drawing features yet.

## Licence

MIT. See [LICENSE](LICENSE).
