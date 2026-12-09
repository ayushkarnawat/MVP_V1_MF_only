import re
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]


def test_forbidden_symbols_absent():
    forbidden = re.compile(
        r"\b(compute_fund_score|FundScoreRow|PortfolioScoreSummary|FundRanking|fund_scores)\b"
    )
    # The PDF export carries the Scorer V2 table under the key "fund_scores"; the V1 table of that name is gone.
    v2_pdf_files = {"app/api/export.py", "app/services/export/render.py"}
    hits = []
    for path in sorted((BACKEND / "app").rglob("*.py")):
        if path.relative_to(BACKEND).as_posix() in v2_pdf_files:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if forbidden.search(line):
                hits.append(f"{path.relative_to(BACKEND)}:{number}: {line.strip()}")
    assert not hits, "Legacy scorer references remain:\n" + "\n".join(hits)
