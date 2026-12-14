import json

import pytest

from app.models.reference import ExploreFundMetrics
from tests.services.explore.test_search import GOLDEN, NAMES, NOW, run, seed, variant


def store(db, rows):
    for row in rows:
        db.add(ExploreFundMetrics(
            scheme_id=row.id, name=row.name, amc_name=row.amc_name,
            category_raw=row.sebi_category, category_key="flexi_cap", plan_type=row.plan_type.value,
            search_key=row.search_key, family_key=row.family_key, option_kind=row.option_kind,
            eligibility="ok", is_live=True, computed_at=NOW, formula_version="explore-v1",
        ))
    db.flush()


@pytest.mark.parametrize("stored", [False, True])
def test_thirty_name_sample_in_both_modes(db_session, stored):
    rows = seed(db_session)
    if stored:
        store(db_session, rows)
        for row in rows:
            row.search_key = "obsolete"
        db_session.flush()
    for row, name in zip(rows, NAMES):
        for query in (name[:4], f"{name} dir", f"{name} cumulative", f"equ {name[:4]}"):
            assert row.id in [result.scheme_id for result in run(db_session, query).all_funds[:5]]
    assert run(db_session, "amber").model_dump(mode="json") == json.loads(GOLDEN.read_text())


def test_fallback_per_fund_keeps_new_funds_searchable(db_session):
    rows = seed(db_session)
    regular = variant(db_session, rows[0], 101, "Regular Plan - Growth")
    store(db_session, rows[:1])
    # A fund with no metrics row yet (added after the last J2 write) is still found by its scheme key,
    # even though other funds in the same pool have rows.
    assert run(db_session, "birch").total_matches == 1
    # The Regular pool has not been written, so its scheme key is still usable.
    assert run(db_session, "amber reg").all_funds[0].scheme_id == rows[0].id
    assert run(db_session, regular.name).total_matches == 1


def test_stored_key_controls_matching_and_order(db_session):
    rows = seed(db_session)
    store(db_session, rows[:3])
    keys = ["amber", "amber equity", "equity amber"]
    for row, key in zip(rows, keys):
        db_session.get(ExploreFundMetrics, row.id).search_key = key
        row.search_key = "equity amber" if key == "amber" else "amber"
    db_session.flush()
    assert [row.scheme_id for row in run(db_session, "amber").all_funds] == [row.id for row in rows[:3]]
    assert run(db_session, "100001").all_funds[0].scheme_id == rows[0].id
    assert run(db_session, rows[0].isin.lower()).all_funds[0].scheme_id == rows[0].id
