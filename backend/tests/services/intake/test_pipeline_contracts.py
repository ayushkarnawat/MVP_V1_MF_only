"""The frozen shapes of the AMC pipelines page. The browser's copy of these fixtures must be identical."""

import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas.pipelines import CollectorDevice, DueList, Intake

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pipelines"
BROWSER = Path(__file__).resolve().parents[4] / "frontend/src/admin/features/pipelines/panel/fixtures"
SHAPES = {
    "due_list": DueList, "due_list_admin": DueList, "due_list_empty": DueList,
    "intake_ready_edelweiss": Intake, "intake_collecting_hsbc": Intake, "intake_problems_jm": Intake,
    "intake_needs_look_hsbc": Intake, "intake_error": Intake,
    "history": list[Intake], "collectors": list[CollectorDevice],
}


def load(name: str):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def test_every_fixture_has_a_shape():
    assert {path.stem for path in FIXTURES.glob("*.json")} == set(SHAPES)


@pytest.mark.parametrize("name", SHAPES)
def test_fixture_round_trips_unchanged(name):
    adapter = TypeAdapter(SHAPES[name])
    assert adapter.dump_python(adapter.validate_python(load(name)), mode="json") == load(name)


@pytest.mark.parametrize("name", SHAPES)
def test_browser_copy_is_identical(name):
    if not BROWSER.is_dir():
        pytest.skip("front end not in this checkout")
    assert (BROWSER / f"{name}.json").read_bytes() == (FIXTURES / f"{name}.json").read_bytes()


def test_unknown_fields_are_refused():
    with pytest.raises(ValidationError):
        DueList.model_validate({**load("due_list"), "extra": 1})
    with pytest.raises(ValidationError):
        Intake.model_validate({**load("intake_error"), "extra": 1})


@pytest.mark.parametrize("name", ["due_list", "due_list_admin", "due_list_empty"])
def test_due_counts_add_up(name):
    due = DueList.model_validate(load(name))
    assert due.done + due.needs_look + due.to_do == due.total


def test_collecting_fixture_matches_the_drawing():
    intake = Intake.model_validate(load("intake_collecting_hsbc"))
    # The drawing says 31 of 44: 30 received plus the one being sent, which only the browser knows about.
    assert (len(intake.files), len(intake.expected_labels), len(intake.missing_labels)) == (30, 44, 14)
