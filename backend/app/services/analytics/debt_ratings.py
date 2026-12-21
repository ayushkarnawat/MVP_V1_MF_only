import re
from enum import StrEnum


class RatingBucket(StrEnum):
    SOVEREIGN = "sovereign"
    AAA_A1PLUS = "aaa_a1plus"
    AA = "aa"
    A_AND_BELOW = "a_and_below"
    UNRATED = "unrated"


def normalise_rating(raw: str | None) -> RatingBucket:
    grade = (raw or "").strip().upper()
    grade = re.sub(
        r"^(?:\[(?:CRISIL|ICRA|IND|CARE|BWR)\]|(?:CRISIL|ICRA|IND|CARE|BWR)\b)\s*",
        "",
        grade,
    )
    grade = re.sub(r"\s*\((?:CE|SO)\)$", "", grade).strip()
    if grade in {"SOV", "SOVEREIGN"}:
        return RatingBucket.SOVEREIGN
    if grade in {"AAA", "A1+"}:
        return RatingBucket.AAA_A1PLUS
    if re.fullmatch(r"AA[+-]?", grade):
        return RatingBucket.AA
    if re.fullmatch(r"(?:A|BBB|BB|B|C)[+-]?|A[1-4][+-]?|D", grade):
        return RatingBucket.A_AND_BELOW
    return RatingBucket.UNRATED
