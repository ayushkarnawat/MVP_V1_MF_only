from decimal import Decimal

from .spec_9_4_fixture import ROWS

PDF_W = (20, 15, 25, 10, 10, 5, 5)
CORRECTED_W = (20, 15, 25, 10, 15, 10, 5)


def score(row, weights):
    return sum((p * Decimal(w) for p, w in zip(row.percentiles, weights)), Decimal(0)) / Decimal(100)


def test_fixture_has_25_rows_and_pdf_weights_sum_to_90():
    assert len(ROWS) == len({row.name for row in ROWS}) == 25
    assert all(len(row.percentiles) == 7 for row in ROWS)
    assert sum(PDF_W) == 90
    assert sum(CORRECTED_W) == 100


def test_pdf_scores_reproduce_spec_within_0_06():
    for row in ROWS:
        assert abs(score(row, PDF_W) - row.pdf_score) <= Decimal("0.06"), row.name


def test_corrected_scores_exact_and_published():
    scores = {row.name: score(row, CORRECTED_W) for row in ROWS}
    for row in ROWS:
        assert scores[row.name] == row.exact_corrected, row.name
        assert abs(scores[row.name] - row.published_corrected) <= Decimal("0.1"), row.name
    for name, expected in (
        ("DSP Large Cap Fund", "84.245"), ("Nippon India Large Cap Fund", "77.705"),
        ("Bandhan Large Cap Fund", "73.980"), ("Invesco India Large Cap Fund", "72.795"),
        ("Taurus Large Cap Fund", "68.745"), ("Mahindra Manulife Large Cap Fund", "26.125"),
    ):
        assert scores[name] == Decimal(expected)


def test_corrected_order():
    order = [row.name for row in sorted(ROWS, key=lambda row: score(row, CORRECTED_W), reverse=True)]
    expected_indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 11, 13, 15, 14, 16, 17, 18, 19, 21, 20, 22, 23, 24]
    assert order == [ROWS[i].name for i in expected_indices]
    assert order[1] == "Nippon India Large Cap Fund"
