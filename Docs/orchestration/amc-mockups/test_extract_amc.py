import json
import re
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
IDS = [f"a2c-{n}" for n in range(1, 7)] + [f"adm-{n}" for n in range(1, 5)]


def test_manifest_has_the_ten_states():
    rows = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    assert [Path(row["file"]).stem for row in rows] == IDS


@pytest.mark.parametrize("key", IDS)
def test_state_files_and_only_known_colours(key):
    for suffix in (".html", ".png", ".dark.png", ".tree.json", ".dark.tree.json"):
        assert (HERE / (key + suffix)).stat().st_size > 0
    assert re.findall(r"#[0-9A-Fa-f]{3,6}\b", (HERE / f"{key}.html").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("key,text", [("a2c-4", "31 of 44 files"), ("adm-2", "up to 60 MB each"), ("adm-4", "Remove this month?")])
def test_landmark_text(key, text):
    assert text in re.sub(r"<[^>]+>", "", (HERE / f"{key}.html").read_text(encoding="utf-8"))


@pytest.mark.parametrize("key", [f"a2c-{n}" for n in range(2, 7)])
def test_panel_states_hold_only_the_panel(key):
    tree = json.loads((HERE / f"{key}.tree.json").read_text(encoding="utf-8"))
    inside = [e for e in tree if e["tag"] not in ("html", "body") and e["class"] != "mock"]
    assert inside[1]["class"] == "spn" and inside[1]["box"]["w"] == 440
    assert all(e["box"]["x"] + e["box"]["w"] <= 440.5 for e in inside)


def test_theme_rules_have_no_unmapped_colour():
    css = (HERE / "amc.css").read_text(encoding="utf-8")
    rules = [line for line in css.splitlines() if re.match(r"\.(spn|pb|mu2)\b", line)]
    assert rules and not [line for line in rules if re.search(r"#[0-9A-Fa-f]{3,6}\b", line)]
