import csv
import json

from scripts.classification_report import main


def test_report_lists_every_changed_fund_once(tmp_path):
    rows = tmp_path / "rows.tsv"
    with rows.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(["heading", "scheme_name", "plan_option"])
        writer.writerows([
            ["Other Scheme - Index Funds", "Delta CRISIL-IBX Gilt Apr 2029 Index Fund", "Growth"],
            ["Other Scheme - Index Funds", "Delta CRISIL-IBX Gilt Apr 2029 Index Fund", "Growth"],
            ["Debt Scheme - Liquid Fund", "Beacon Liquid Fund", "Growth"],
        ])
    truth = tmp_path / "truth.json"
    truth.write_text(json.dumps({"family.pdf": {"funds": [
        {"fund": "Delta CRISIL-IBX Gilt Apr 2029 Index Fund"},
        {"fund": "Delta CRISIL-IBX Gilt Apr 2029 Index Fund"},
        {"fund": "Beacon Liquid Fund"},
        {"fund": "Gamma FMP Series 312"},
    ]}}), encoding="utf-8")
    output = tmp_path / "classification_report.md"
    assert main(["--amfi-rows", str(rows), "--synthetic-truth", str(truth), "--output", str(output)]) == 0
    report = output.read_text(encoding="utf-8")
    universe, households = report.split("## Synthetic households")
    assert universe.count("| Delta CRISIL-IBX Gilt Apr 2029 Index Fund |") == 1
    assert households.count("| Delta CRISIL-IBX Gilt Apr 2029 Index Fund |") == 1
    assert "Other -> Debt" in universe and "Other -> Debt" in households
    assert "name" in report and "target_maturity" in report
    assert "Unmatched AMFI name" in households and "Gamma FMP Series 312" in households
    assert "| Beacon Liquid Fund |" not in report
    assert "Debt Scheme - Liquid Fund" in report


def test_unmatched_and_ambiguous_historical_classes_are_unavailable(tmp_path):
    rows = tmp_path / "rows.tsv"
    with rows.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(["heading", "scheme_name", "plan_option"])
        writer.writerows([
            ["Debt Scheme - Liquid Fund", "Beacon Liquid Fund", "Growth"],
            ["Other Scheme - Other ETFs", "Beacon Liquid Fund", "Growth"],
        ])
    truth = tmp_path / "truth.json"
    truth.write_text(json.dumps({"family.pdf": {"funds": [
        {"fund": "Beacon Liquid Fund"},
        {"fund": "Gamma FMP Series 312"},
    ]}}), encoding="utf-8")
    output = tmp_path / "report.md"
    assert main(["--amfi-rows", str(rows), "--synthetic-truth", str(truth), "--output", str(output)]) == 0
    households = output.read_text(encoding="utf-8").split("## Synthetic households")[1]
    fund_rows = [line for line in households.splitlines() if " -> " in line]
    assert len(fund_rows) == 2
    assert all("| Unavailable -> " in line for line in fund_rows)
    assert "| Beacon Liquid Fund | Unavailable -> Debt | Ambiguous AMFI name;" in households
    assert "| Gamma FMP Series 312 | Unavailable -> Debt | Unmatched AMFI name;" in households
