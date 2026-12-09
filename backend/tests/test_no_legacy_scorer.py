import re
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]


def test_forbidden_symbols_absent():
    forbidden = re.compile(
        r"\b(compute_fund_score|FundScoreRow|PortfolioScoreSummary|FundRanking|fund_scores)\b"
    )
    hits = []
    for path in sorted((BACKEND / "app").rglob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if forbidden.search(line):
                hits.append(f"{path.relative_to(BACKEND)}:{number}: {line.strip()}")
    assert not hits, "Legacy scorer references remain:\n" + "\n".join(hits)
