"""The model and renderer must stay free of Qt so they can be tested headless."""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[1] / "src" / "geostudio"
PURE_MODULES = sorted([*(PACKAGE / "model").rglob("*.py"), *(PACKAGE / "render").rglob("*.py")])


def imported_names(path: Path) -> list[str]:
    """Return the absolute module names imported anywhere in a source file."""
    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
    return names


@pytest.mark.parametrize("path", PURE_MODULES, ids=lambda p: str(p.relative_to(PACKAGE)))
def test_no_qt_imports(path: Path) -> None:
    forbidden = ("PySide6", "geostudio.ui", "geostudio.io")
    assert [name for name in imported_names(path) if name.startswith(forbidden)] == []
