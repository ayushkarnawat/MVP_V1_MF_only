"""Short-query typo tie-break: bounded Damerau-Levenshtein (OSA) helpers in Explore search."""
import pytest
from sqlalchemy.dialects import postgresql

from app.models.reference import Scheme
from app.services.explore import search
from app.services.explore.search import _swap_variants, edit_distance, typo_distance


@pytest.mark.parametrize(("a", "b", "distance"), [
    ("dawn", "dawn", 0),
    ("danw", "dawn", 1),      # a swap of neighbours costs one edit
    ("duen", "dune", 1),
    ("eml", "elm", 1),
    ("dwn", "dawn", 1),       # deletion
    ("dawns", "dawn", 1),     # insertion
    ("dewn", "dawn", 1),      # substitution
    ("ca", "abc", 3),         # OSA, not unrestricted Damerau: no edits inside a swapped pair
    ("", "abc", 3),
    ("abc", "", 3),
])
def test_edit_distance_exact_within_cap(a, b, distance):
    assert edit_distance(a, b, max_distance=3) == distance


@pytest.mark.parametrize(("a", "b"), [("dune", "dawn"), ("abcdef", "ab"), ("kitten", "sitting")])
def test_edit_distance_is_capped(a, b):
    assert edit_distance(a, b, max_distance=1) == 2
    assert edit_distance(b, a, max_distance=1) == 2


def test_edit_distance_symmetric_and_bounded():
    words = ["dawn", "danw", "dune", "duen", "elm", "eml", "maple", "mapel", "amber"]
    for a in words:
        for b in words:
            assert edit_distance(a, b) == edit_distance(b, a)
            assert 0 <= edit_distance(a, b) <= 3


def test_typo_distance_budgets_and_prefixes():
    key = "dawn equity direct growth example mutual"
    assert typo_distance(key, ["danw", "equity"]) == 1
    assert typo_distance(key, ["dawn"]) == 0
    assert typo_distance("dawnstar equity", ["danw"]) == 1          # prefix of a longer word
    assert typo_distance("dune equity", ["danw", "equity"]) is None   # 2 edits on a 4-letter word
    assert typo_distance("maple equity", ["mpale"]) == 1
    assert typo_distance("maple equity", ["mpael"]) == 2              # 5 letters: budget of 2
    assert typo_distance("maple equity", ["pmael"]) is None


def test_typo_distance_only_for_short_queries():
    key = "dawn equity direct growth example mutual"
    assert typo_distance(key, ["danw", "equity", "direct", "growth"]) is None  # more than 3 words
    assert typo_distance(key, ["dawnstarling"]) is None                         # long word
    assert typo_distance(key, ["da"]) is None                                    # 2 letters: too short
    assert typo_distance(key, ["123"]) is None                                   # not a word


def test_swap_variants_bounded():
    assert _swap_variants(["danw", "equity"])[:3] == [["adnw", "equity"], ["dnaw", "equity"], ["dawn", "equity"]]
    assert ["danw", "eqiuty"] in _swap_variants(["danw", "equity"])
    assert _swap_variants(["aa"]) == []
    assert _swap_variants(["dawnstarling"]) == []
    assert len(_swap_variants(["abcdef", "ghijkl", "mnopqr"])) == search.MAX_SWAP_VARIANTS
    assert _swap_variants(["a", "b", "c", "dawn"]) == []


def test_swap_rescue_is_postgres_only():
    _, sqlite_condition = search._key_matches("sqlite", "danw", ["danw"], Scheme.search_key)
    _, pg_condition = search._key_matches("postgresql", "danw", ["danw"], Scheme.search_key)
    sqlite_sql = str(sqlite_condition.compile(compile_kwargs={"literal_binds": True}))
    pg_sql = str(pg_condition.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))
    assert "dawn" not in sqlite_sql
    assert "dawn" in pg_sql
