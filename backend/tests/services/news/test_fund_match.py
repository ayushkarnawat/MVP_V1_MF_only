import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

import pytest

from app.models.news import FundNewsItem, NewsItem
from app.models.reference import Scheme, SchemeFundManager
from app.services.news.ingest import RawArticle
from app.services.news.normalise import load_dictionaries
from app.services.news.fund_match import (
    build_fund_matcher, fund_key, match_fund_news, purge_fund_news, store_fund_news,
)

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


@pytest.fixture
def matcher_data(db_session):
    for i, name, house, managers in [
        (1, "Meridian Flexi Cap Fund", "Meridian", ["Asha Rao", "Vikram Shah"]),
        (2, "Harbor Value Fund", "Harbor", ["Ravi Menon"]),
        (3, "Meridian Large Cap Fund", "Meridian", ["Asha Rao"]),
        (4, "Value Fund", "Harbor", ["Solo"]),
    ]:
        db_session.add(Scheme(id=UUID(int=i), name=name + " - Direct Growth", base_name=name,
                              family_key=f"F{i}", amc_name=house + " Mutual Fund", sebi_category="Flexi Cap Fund"))
        db_session.flush()
        for manager in managers:
            db_session.add(SchemeFundManager(scheme_id=UUID(int=i), manager_name=manager,
                           reference_period=date(2026, 10, 31), match_method="MANUAL"))
    db_session.flush()
    return db_session, build_fund_matcher(db_session), load_dictionaries(db_session)


def matches(data, title):
    _, matcher, dictionaries = data
    return [(m.fund_key, m.matched_by) for m in match_fund_news(title, matcher, dictionaries)]


@pytest.mark.parametrize("title,expected", [
    ("Meridian Flexi Cap Fund adds new stocks", [("F1", "fund_name")]),
    ("Is the Meridian Flexi-Cap Fund a good buy?", [("F1", "fund_name")]),
    ("Harbor Value Fund NFO opens next week", [("F2", "fund_name")]),
    ("Meridian Mutual Fund: Asha Rao to take charge of two schemes", [("F1", "house_and_manager"), ("F3", "house_and_manager")]),
    ("Harbor Mutual Fund hires Asha Rao", []),
    ("Meridian Flexi Cap Fund: Asha Rao takes charge", [("F1", "fund_name"), ("F3", "house_and_manager")]),
    ("SuperMeridian Flexi Cap Funds", []),
])
def test_fund_matcher_by_name(matcher_data, title, expected):
    assert matches(matcher_data, title) == expected


def test_house_and_manager_needs_both(matcher_data):
    assert matches(matcher_data, "Harbor Mutual Fund: Ravi Menon appointed fund manager") == [("F2", "house_and_manager")]
    assert matches(matcher_data, "Meridian Mutual Fund: Ravi Menon appointed fund manager") == []


@pytest.mark.parametrize("title", ["Asha Rao shares views on markets", "Ravi Menon joins another firm"])
def test_manager_alone_never_matches(matcher_data, title):
    assert matches(matcher_data, title) == []


def test_house_alone_never_matches(matcher_data):
    assert matches(matcher_data, "Meridian Mutual Fund launches a new fund") == []


def test_alias_under_3_words_ignored(matcher_data):
    assert matches(matcher_data, "Value Fund launches") == []


def test_manager_alias_under_2_words_ignored(matcher_data):
    assert matches(matcher_data, "Harbor Mutual Fund appoints Solo as fund manager") == []


def test_hyphen_and_case_insensitive(matcher_data):
    assert matches(matcher_data, "MERIDIAN FLEXI-CAP FUND update") == [("F1", "fund_name")]


def test_latest_manager_period_per_active_scheme(matcher_data):
    db, _, dictionaries = matcher_data
    db.add(SchemeFundManager(scheme_id=UUID(int=1), manager_name="Old Manager",
                            reference_period=date(2026, 9, 30), match_method="MANUAL"))
    db.add(Scheme(id=UUID(int=5), name="Inactive Unique Fund", base_name="Inactive Unique Fund",
                  amc_name="Harbor Mutual Fund", sebi_category="Value Fund", is_active=False))
    db.add(Scheme(id=UUID(int=6), name="Harbor Value Fund", base_name="Harbor Value Fund",
                  amc_name="Meridian Mutual Fund", sebi_category="Value Fund"))
    db.flush()
    matcher = build_fund_matcher(db)
    assert match_fund_news("Meridian Mutual Fund appoints Old Manager", matcher, dictionaries) == []
    assert match_fund_news("Inactive Unique Fund adds stocks", matcher, dictionaries) == []
    assert {m.fund_key for m in match_fund_news("Harbor Value Fund adds stocks", matcher, dictionaries)} == {"F2", str(UUID(int=6))}
    assert fund_key(db.get(Scheme, UUID(int=6))) == str(UUID(int=6))


def article(url="https://example.in/a", origin="indian"):
    return RawArticle(url=url, title="Meridian Flexi Cap Fund adds stocks", domain="example.in",
                      source="Example", published_at=NOW, origin=origin)


def test_store_fund_news_inserts_and_dedupes(matcher_data):
    db, matcher, dictionaries = matcher_data
    a = article()
    first = store_fund_news(db, [a, a], matcher, dictionaries, NOW)
    assert (first.inserted, first.skipped_existing, first.skipped_global) == (1, 1, 0)
    second = store_fund_news(db, [a], matcher, dictionaries, NOW)
    assert (second.inserted, second.skipped_existing) == (0, 1)
    row = db.query(FundNewsItem).one()
    assert row.id == uuid5(NAMESPACE_URL, f"F1|{a.url}")
    assert row.source == "Example" and row.matched_by == "fund_name"


def test_global_origin_skipped(matcher_data):
    db, matcher, dictionaries = matcher_data
    result = store_fund_news(db, [article(origin="global")], matcher, dictionaries, NOW)
    assert result.skipped_global == 1 and result.inserted == 0


def test_store_does_not_touch_news_items(matcher_data):
    db, matcher, dictionaries = matcher_data
    before = db.query(NewsItem).count()
    store_fund_news(db, [article()], matcher, dictionaries, NOW)
    db.flush()
    assert db.query(NewsItem).count() == before


def test_fund_tagged_retention_12_months(matcher_data):
    db, matcher, dictionaries = matcher_data
    for age in (400, 365, 300, 5):
        a = article(url=f"https://example.in/{age}")
        a = RawArticle(a.url, a.title, a.domain, a.source, NOW - timedelta(days=age), a.origin)
        store_fund_news(db, [a], matcher, dictionaries, NOW)
    db.flush()
    assert purge_fund_news(db, NOW) == 1
    assert {r.url for r in db.query(FundNewsItem)} == {f"https://example.in/{a}" for a in (365, 300, 5)}


def test_no_float_in_fund_match():
    from app.services.news import fund_match
    assert not re.search(r"\bfloat\b", Path(fund_match.__file__).read_text())


def test_purge_includes_pending_store_rows(matcher_data):
    db, matcher, dictionaries = matcher_data
    a = article()
    expired = RawArticle(a.url, a.title, a.domain, a.source, NOW - timedelta(days=400), a.origin)
    store_fund_news(db, [expired], matcher, dictionaries, NOW)
    assert purge_fund_news(db, NOW) == 1
    assert db.query(FundNewsItem).count() == 0


def test_house_and_manager_attaches_to_every_fund_of_that_manager(matcher_data):
    """documents current behaviour; owner decision pending"""
    assert matches(matcher_data, "Meridian Mutual Fund: Asha Rao comments on markets") == [
        ("F1", "house_and_manager"), ("F3", "house_and_manager")]
    assert matches(matcher_data, "Meridian Flexi Cap Fund: Asha Rao takes charge") == [
        ("F1", "fund_name"), ("F3", "house_and_manager")]
