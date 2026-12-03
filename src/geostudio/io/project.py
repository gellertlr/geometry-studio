"""Saving and loading `.geostudio` project files (JSON with a schema version)."""

import json
import os
from dataclasses import dataclass
from pathlib import Path

from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.render.style import EXAM, Style, style_from_dict, style_to_dict

SUFFIX = ".geostudio"
FORMAT_NAME = "geometry-studio"


class ProjectError(Exception):
    """A file could not be read as a project. The message is fit to show the user."""


@dataclass
class Project:
    """A diagram with the style it is drawn in."""

    diagram: Diagram
    style: Style = EXAM
    style_name: str = ""


def project_text(project: Project) -> str:
    """The file contents."""
    data = {
        "format": FORMAT_NAME,
        "style_name": project.style_name,
        "style": style_to_dict(project.style),
        "diagram": to_dict(project.diagram),
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def save_project(path: Path, project: Project) -> None:
    """Write the file, replacing any old one only once the new one is complete."""
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(project_text(project), encoding="utf-8")
    os.replace(temporary, path)


def parse_project(text: str) -> Project:
    """Read file contents, raising `ProjectError` with a plain message on any fault."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ProjectError("This file is not a Geometry Studio project.") from error
    if not isinstance(data, dict) or data.get("format") != FORMAT_NAME:
        raise ProjectError("This file is not a Geometry Studio project.")
    try:
        diagram = from_dict(data["diagram"])
        style = style_from_dict(data.get("style", {}))
    except ValueError as error:
        raise ProjectError(str(error)) from error
    except (KeyError, TypeError, IndexError) as error:
        raise ProjectError("This project file is damaged and cannot be opened.") from error
    return Project(diagram, style, str(data.get("style_name", "")))


def load_project(path: Path) -> Project:
    """Open a project file."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ProjectError(f"Could not read {path.name}: {error}") from error
    return parse_project(text)
