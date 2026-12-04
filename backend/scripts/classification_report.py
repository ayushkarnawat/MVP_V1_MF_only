"""Offline comparison of frozen legacy buckets with the shared classifier."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.services.fund_classification import classify_fund, legacy_bucket


def old_bucket(heading: str) -> str:
    category = heading.lower()
    if "equity" in category:
        return "Equity"
    if any(word in category for word in ("debt", "income", "liquid", "money market")):
        return "Debt"
    if "hybrid" in category:
        return "Hybrid"
    return "Other"


def cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def comparison(heading: str, name: str) -> tuple[str, str, str]:
    result = classify_fund(heading, name)
    reason = f"{result.source.value}; {result.asset_class.value}"
    if result.debt_type:
        reason += f"; {result.debt_type.value}"
    if result.low_confidence:
        reason += "; low confidence"
    return old_bucket(heading), legacy_bucket(result), reason


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amfi-rows", type=Path, default=BACKEND / "tests/fixtures/classification/amfi_rows_2026-11-28.tsv")
    parser.add_argument("--synthetic-truth", type=Path, default=BACKEND.parent / "Docs/CAS Files/synthetic/truth.json")
    parser.add_argument("--output", type=Path, default=Path("classification_report.md"))
    args = parser.parse_args(argv)
    with args.amfi_rows.open(encoding="utf-8", newline="") as stream:
        rows = sorted({(row["heading"], row["scheme_name"]) for row in csv.DictReader(stream, delimiter="\t")})
    headings_by_name: dict[str, set[str]] = {}
    totals = Counter()
    changes = []
    for heading, name in rows:
        headings_by_name.setdefault(name.casefold(), set()).add(heading)
        old, new, reason = comparison(heading, name)
        totals[heading, old, new] += 1
        if old != new:
            changes.append(f"| {cell(name)} | {cell(heading)} | {old} -> {new} | {reason} |")
    lines = ["# Classification before and after", "", "Offline AMFI snapshot; unique heading/name pairs. No live data or PDF parsing.",
             "", "## AMFI headings", "", "| Heading | Before | After | Funds |", "| --- | --- | --- | --- |"]
    lines.extend(f"| {cell(heading)} | {old} | {new} | {count} |" for (heading, old, new), count in sorted(totals.items()))
    lines.extend(["", "### Changed funds", "", "| Fund | Heading | Change | Reason |", "| --- | --- | --- | --- |", *changes,
                  "", "## Synthetic households", "", "Each truth.json statement is a household scope; repeated folios are deduplicated by fund name.",
                  "Unmatched or ambiguous AMFI names use the name fallback; their old heading is unavailable, not an asserted historical class."])
    truth = json.loads(args.synthetic_truth.read_text(encoding="utf-8"))
    for statement, household in sorted(truth.items()):
        names = sorted({fund["fund"] for fund in household.get("funds", [])})
        lines.extend(["", f"### {cell(statement)}", "", "| Before | After | Funds |", "| --- | --- | --- |"])
        household_totals = Counter()
        household_changes = []
        for name in names:
            candidates = headings_by_name.get(name.casefold(), set())
            matched = len(candidates) == 1
            heading = next(iter(candidates)) if matched else ""
            old, new, reason = comparison(heading, name)
            if not matched:
                old = "Unavailable"
                reason = "Unmatched AMFI name; " + reason if not candidates else "Ambiguous AMFI name; " + reason
            household_totals[old, new] += 1
            if old != new:
                household_changes.append(f"| {cell(name)} | {old} -> {new} | {reason} |")
        lines.extend(f"| {old} | {new} | {count} |" for (old, new), count in sorted(household_totals.items()))
        lines.extend(["", "| Fund | Change | Reason |", "| --- | --- | --- |", *household_changes])
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
