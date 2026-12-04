"""Write tests/fixtures/classification/golden_classes.tsv from the classifier (debt P0 Task 12).

Run from backend: python scripts/write_classification_golden.py
The file is reviewed heading by heading against the spec's section 4 before it is committed; a wrong class is
fixed in the classifier's table, never by editing this file.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.fund_classification import classify_fund

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "classification"
SOURCE = FIXTURES / "amfi_rows_2026-11-28.tsv"
GOLDEN = FIXTURES / "golden_classes.tsv"
COLUMNS = ["heading", "scheme_name", "plan_option", "asset_class", "debt_type", "tax_class", "source", "low_confidence"]


def classified_rows() -> list[dict[str, str]]:
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    out = []
    for row in rows:
        fc = classify_fund(row["heading"], row["scheme_name"])
        out.append({
            **row, "asset_class": fc.asset_class.value, "debt_type": fc.debt_type.value if fc.debt_type else "",
            "tax_class": fc.tax_class, "source": fc.source.value, "low_confidence": "1" if fc.low_confidence else "0",
        })
    return out


def main() -> int:
    with GOLDEN.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(classified_rows())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
