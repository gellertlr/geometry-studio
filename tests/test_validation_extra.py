"""Warnings for circles and for parallel lines cut by a transversal."""

from geostudio.model.document import Diagram
from geostudio.model.factory import new_circle
from geostudio.model.geometry import Point
from geostudio.model.shapes import ElementKind, ParallelSet
from geostudio.model.validation import IssueKind, check


def test_circle_radius_label_must_match_the_drawing() -> None:
    circle = new_circle("shape1", ElementKind.RADIUS)
    drawn_cm = circle.radius / 10
    circle.elements[0].mark.label = f"{drawn_cm:.1f} cm".replace(".", ",")
    assert check(Diagram([circle])) == []
    circle.elements[0].mark.label = f"{drawn_cm + 2:.1f} cm"
    (issue,) = check(Diagram([circle]))
    assert issue.kind == IssueKind.CIRCLE_LENGTH and not issue.redrawable
    assert "radius" in issue.message


def test_diameter_and_chord_labels_are_checked() -> None:
    circle = new_circle("shape1", ElementKind.DIAMETER, ElementKind.CHORD)
    circle.elements[0].mark.label = f"{circle.radius / 10:.1f} cm"  # that is the radius
    circle.elements[1].mark.label = "99 cm"
    kinds = [i.message.split()[1] for i in check(Diagram([circle]))]
    assert kinds == ["diameter", "chord"]


def test_central_angle_label_must_match() -> None:
    circle = new_circle("shape1", ElementKind.CENTRAL_ANGLE)
    element = circle.elements[0]
    sweep = (element.at[1] - element.at[0]) % 360
    element.angles[0].label = f"{sweep:.0f}°"
    assert check(Diagram([circle])) == []
    element.angles[0].label = f"{sweep + 20:.0f}°"
    (issue,) = check(Diagram([circle]))
    assert issue.kind == IssueKind.CIRCLE_ANGLE


def test_parallel_angles_must_agree_with_the_transversal() -> None:
    lines = ParallelSet("shape1", Point(0.0, 0.0))
    lines.transversal = 62.0
    lines.angles[0].label = "62°"  # drawn 62
    lines.angles[1].label = "118°"  # drawn 180 - 62
    assert check(Diagram([lines])) == []
    lines.angles[2].label = "100°"
    (issue,) = check(Diagram([lines]))
    assert issue.kind == IssueKind.PARALLEL_ANGLE and issue.index == 2


def test_not_to_scale_silences_these_warnings() -> None:
    from geostudio.model.annotations import Note

    circle = new_circle("shape1", ElementKind.RADIUS)
    circle.elements[0].mark.label = "99 cm"
    assert check(Diagram([circle], [Note("Not drawn to scale")])) == []


def test_new_warnings_are_translated() -> None:
    from geostudio.i18n import tr

    assert tr("The chord is labelled 9 cm but drawn 2,8 cm.", "af").startswith("Die koord")
    text = "An angle between the parallel lines is labelled 100° but drawn 62°."
    assert "ewewydige" in tr(text, "af")
