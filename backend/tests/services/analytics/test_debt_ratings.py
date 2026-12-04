import pytest

from app.services.analytics.debt_ratings import RatingBucket, normalise_rating


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("CRISIL AAA", RatingBucket.AAA_A1PLUS),
        ("[ICRA]AAA", RatingBucket.AAA_A1PLUS),
        ("IND AAA(CE)", RatingBucket.AAA_A1PLUS),
        ("CARE AAA (SO)", RatingBucket.AAA_A1PLUS),
        ("[ICRA]A1+", RatingBucket.AAA_A1PLUS),
        ("CRISIL A1+", RatingBucket.AAA_A1PLUS),
        ("SOV", RatingBucket.SOVEREIGN),
        ("Sovereign", RatingBucket.SOVEREIGN),
        ("IND AA+(CE)", RatingBucket.AA),
        ("CRISIL AA-", RatingBucket.AA),
        ("ICRA AA", RatingBucket.AA),
        ("CRISIL A+", RatingBucket.A_AND_BELOW),
        ("ICRA A", RatingBucket.A_AND_BELOW),
        ("BWR BBB", RatingBucket.A_AND_BELOW),
        ("CARE A2", RatingBucket.A_AND_BELOW),
        ("ICRA D", RatingBucket.A_AND_BELOW),
        (None, RatingBucket.UNRATED),
        ("", RatingBucket.UNRATED),
        ("NA", RatingBucket.UNRATED),
        ("Unrated", RatingBucket.UNRATED),
        ("Equity Shares", RatingBucket.UNRATED),
    ],
)
def test_normalise_rating(raw: str | None, expected: RatingBucket):
    assert normalise_rating(raw) is expected
