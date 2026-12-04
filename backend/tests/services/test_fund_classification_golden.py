"""The classifier against the reviewed table for every AMFI series (debt P0 Task 12)."""
import csv
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "write_classification_golden", Path(__file__).resolve().parents[2] / "scripts" / "write_classification_golden.py")
writer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(writer)


def _golden() -> list[dict[str, str]]:
    with writer.GOLDEN.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def test_every_row_matches_the_golden_file():
    fresh, golden = writer.classified_rows(), _golden()
    assert len(fresh) == len(golden)
    wrong = [(a["heading"], a["scheme_name"], a["plan_option"]) for a, b in zip(fresh, golden) if a != b]
    assert wrong == [], f"{len(wrong)} rows differ, first: {wrong[:3]}"


def test_golden_file_covers_every_fixture_row():
    with writer.SOURCE.open(encoding="utf-8", newline="") as handle:
        source = [(r["heading"], r["scheme_name"], r["plan_option"]) for r in csv.DictReader(handle, delimiter="\t")]
    golden = [(r["heading"], r["scheme_name"], r["plan_option"]) for r in _golden()]
    assert golden == source
    assert len({heading for heading, _, _ in source}) >= 100
