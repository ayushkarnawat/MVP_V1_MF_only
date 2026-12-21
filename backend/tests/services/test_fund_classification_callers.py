"""Task 6's release gate: only the reviewed section-4 changes may move buckets."""

import csv
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path

from app.services.analytics.scheme_universe import canonical_category
from app.services.fund_classification import AssetClass, classify_fund, legacy_bucket, legacy_bucket


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "classification"


def _old_bucket(category: str) -> str:
    # Frozen pre-Task-6 allocation_labels.asset_class_bucket implementation.
    category = category.lower()
    if "equity" in category:
        return "Equity"
    if "debt" in category or "income" in category or "liquid" in category or "money market" in category:
        return "Debt"
    if "hybrid" in category:
        return "Hybrid"
    return "Other"


def test_legacy_parity_every_amfi_row_matches_old_buckets_except_listed_changes():
    with (FIXTURES / "intended_changes.tsv").open(encoding="utf-8", newline="") as stream:
        allowed = list(csv.DictReader(stream, delimiter="\t"))
    with (FIXTURES / "amfi_rows_2026-11-28.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(rows) == 14492
    unexpected = Counter()
    examples = {}
    for row in rows:
        heading, name = row["heading"], row["scheme_name"]
        old = _old_bucket(heading)
        fc = classify_fund(heading, name)
        # The required legacy projection, checked before switching live callers.
        new = {
            AssetClass.EQUITY: "Equity", AssetClass.DEBT: "Debt",
            AssetClass.HYBRID: "Hybrid", AssetClass.ARBITRAGE: "Hybrid",
        }.get(fc.asset_class, "Other")
        assert legacy_bucket(fc) == new
        assert legacy_bucket(fc) == new
        if old == new:
            continue
        if any(
            fnmatchcase(canonical_category(heading), change["heading_pattern"])
            and (old, new) == (change["old_bucket"], change["new_bucket"])
            for change in allowed
        ):
            continue
        key = (heading, old, new)
        unexpected[key] += 1
        examples.setdefault(key, name)
    assert not unexpected, "Unreviewed legacy changes:\n" + "\n".join(
        f"{count} rows: {heading!r}: {old} -> {new}; example={examples[heading, old, new]!r}"
        for (heading, old, new), count in sorted(unexpected.items())
    )


def test_callers_pass_scheme_name():
    import ast
    from app.services.dashboard.allocation_labels import asset_class_bucket
    from app.services.home.allocation import bucket_class
    from app.services.analytics.benchmark_selection import category_row

    assert asset_class_bucket(
        "Other Scheme - Index Funds", "Delta CRISIL-IBX Gilt Apr 2029 Index Fund",
    ) == "Debt"
    assert bucket_class("Other Scheme - Index Funds", "Delta CRISIL-IBX Gilt Apr 2029 Index Fund") == "debt"
    assert category_row("Hybrid Scheme - Equity Savings", "Echo Equity Savings Fund") is None
    app = Path(__file__).resolve().parents[2] / "app"
    for path in app.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in {"asset_class_bucket", "underlying_asset_class"}:
                    assert len(node.args) >= 2, f"{path}:{node.lineno} omits scheme name"


def test_bucket_projections():
    from app.services.fund_classification import legacy_bucket, scenario_bucket

    cases = [
        ("Equity Scheme - Flexi Cap Fund", "Alpha", "Equity", "Equity"),
        ("Other Scheme - Index Funds", "Alpha Nifty 50 Index Fund", "Equity", "Index/ETF"),
        ("Debt Scheme - Low Duration Fund", "Alpha", "Debt", "Debt-short"),
        ("Debt Scheme - Short Duration Fund", "Alpha", "Debt", "Debt-long"),
        ("Hybrid Scheme - Arbitrage Fund", "Alpha", "Hybrid", "Debt-short"),
        ("Hybrid Scheme - Equity Savings", "Alpha", "Hybrid", "Hybrid"),
        ("Other Scheme - Gold ETF", "Alpha", "Other", "Gold"),
        ("Exchange Traded Funds (ETFs) - Silver ETF", "Alpha", "Other", "Silver"),
        ("Other Scheme - FoF Overseas", "Alpha", "Other", "Overseas"),
        ("Unknown", "Alpha", "Other", "Other"),
    ]
    for category, name, legacy, scenario in cases:
        fc = classify_fund(category, name)
        assert legacy_bucket(fc) == legacy
        assert scenario_bucket(fc) == scenario


def test_no_module_outside_classifier_decides_debt():
    import ast

    app = Path(__file__).resolve().parents[2] / "app"
    excluded = {
        "services/fund_classification.py", "services/dashboard/allocation_labels.py",
        "services/analytics/scenario_asset_class.py",
    }
    offenders = []
    for path in app.rglob("*.py"):
        if path.relative_to(app).as_posix() in excluded:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare) and any(isinstance(op, ast.In) for op in node.ops):
                if isinstance(node.left, ast.Constant) and node.left.value == "debt":
                    if any(isinstance(right, ast.Name) and right.id == "category" for right in node.comparators):
                        offenders.append(f"{path.relative_to(app)}:{node.lineno}")
    assert not offenders, offenders
