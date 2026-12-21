import json
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.enums import AssetType, DisclosureBatchStatus, SchemePlanType
from app.models.news import FundNewsItem
from app.models.reference import DisclosureBatch, Scheme, SchemeFundManager, SchemeHolding, SchemeTer

SID = UUID(int=120)
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
GOLDEN = Path(__file__).parents[2] / "golden/explore/updates.json"


def news(db, number, day, title, *, family="FP", host="www.example-news.in", source="Business Page", matched_by="fund_name"):
    db.add(FundNewsItem(id=UUID(int=number), family_key=family, url=f"https://{host}/n{number}",
                       title=title, source=source, published_at=datetime.fromisoformat(day + "T06:00:00+00:00"),
                       ingested_at=NOW, matched_by=matched_by))


def manager(db, name, period, since=None, scheme_id=SID):
    db.add(SchemeFundManager(scheme_id=scheme_id, manager_name=name,
                            reference_period=date.fromisoformat(period), managing_since=since,
                            sequence_order=1 if name == "Vikram Shah" else 0, match_method="MANUAL"))


@pytest.fixture
def fund(db_session):
    db_session.add(Scheme(id=SID, name="Meridian Flexi Cap Fund - Direct Growth", base_name="Meridian Flexi Cap Fund",
                          family_key="FP", amc_name="Meridian Mutual Fund", sebi_category="Flexi Cap Fund",
                          plan_type=SchemePlanType.DIRECT, option_kind="growth"))
    db_session.flush()
    manager(db_session, "Asha Rao", "2026-09-30", date(2025, 12, 8))
    manager(db_session, "Asha Rao", "2026-10-31", date(2025, 12, 8))
    manager(db_session, "Vikram Shah", "2026-10-31", date(2026, 10, 20))
    for day, value in [("2026-08-31", "0.95"), ("2026-09-30", "0.95"), ("2026-10-31", "0.90")]:
        db_session.add(SchemeTer(scheme_id=SID, reference_period=date.fromisoformat(day), ter_value=Decimal(value)))
    for day, stocks in [(date(2026, 9, 30), [("A", "5.000"), ("B", "4.000"), ("C", "3.000")]),
                        (date(2026, 10, 31), [("A", "5.100"), ("D", "4.000"), ("E", "3.500"), ("F", "3.000")])]:
        batch = DisclosureBatch(scheme_id=SID, as_of_date=day, amc_name="Meridian Mutual Fund",
                                status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        for name, weight in stocks:
            db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Example " + name,
                                        isin="INE00000000" + str(ord(name) - 64), sector_raw="Banking",
                                        asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal(weight),
                                        market_value=Decimal("0")))
    for number, day, title, kwargs in [
        (6, "2026-11-25", "Meridian Flexi Cap Fund adds new stocks, trims IT", {}),
        (7, "2026-11-22", "Meridian Flexi Cap Fund wins industry award", {}),
        (1, "2026-11-18", "Meridian Mutual Fund appoints a co-fund manager for Meridian Flexi Cap Fund", {"source": "AMFI", "host": "www.amfiindia.com"}),
        (2, "2026-11-05", "SEBI circular changes exit load rules for equity funds", {"source": "SEBI", "host": "www.sebi.gov.in", "matched_by": "house_and_manager"}),
        (3, "2026-02-10", "Meridian Flexi Cap Fund sees heavy outflows in January", {}),
        (4, "2025-11-01", "Meridian Flexi Cap Fund trims cash", {}),
        (5, "2026-11-20", "Another fund adds stocks", {"family": "FQ"}),
    ]:
        news(db_session, number, day, title, **kwargs)
    db_session.flush()
    return db_session


def payload(db, kind=None, scheme_id=SID):
    from app.services.explore.fund_updates import fund_updates
    return fund_updates(db, scheme_id, kind, now=NOW).model_dump(mode="json")


def ours(db, code):
    return [i for i in payload(db)["items"] if i["code"] == code]


@pytest.mark.parametrize("kind,count", [("manager_change", 2), ("strategy", 0), ("portfolio", 4), ("regulatory", 2), ("flows", 1)])
def test_kind_filter(fund, kind, count):
    result = payload(fund, kind)
    assert len(result["items"]) == count
    assert all(i["kind"] == kind for i in result["items"])
    assert result["kind_counts"] == payload(fund)["kind_counts"] == {
        "all": 10, "manager_change": 2, "strategy": 0, "portfolio": 4, "regulatory": 2, "flows": 1, "other": 1}
    assert result["kind"] == kind


def test_official_items_marked(fund):
    assert {i["id"] for i in payload(fund)["items"] if i["official"]} == {str(UUID(int=1)), str(UUID(int=2))}
    news(fund, 8, "2026-11-26", "Published document", host="amfiindia.com")
    fund.flush()
    assert payload(fund)["items"][0]["kind"] == "regulatory"


@pytest.mark.parametrize("title,kind", [
    ("Meridian Flexi Cap Fund adds new stocks, trims IT", "portfolio"),
    ("Meridian Flexi Cap Fund wins industry award", "other"),
    ("Meridian Mutual Fund appoints a co-fund manager for Meridian Flexi Cap Fund", "manager_change"),
    ("SEBI circular changes exit load rules for equity funds", "regulatory"),
    ("Meridian Flexi Cap Fund sees heavy outflows in January", "flows"),
    ("SEBI appoints a new fund manager", "manager_change"),
    ("A fund's mandate and strategy change", "strategy"),
    ("Tax change amid inflows and portfolio buys", "regulatory"),
    ("A fund draws inflows as it adds holdings", "flows"),
    ("Taxonomy of stakes", "other"),
])
def test_classify_news_kind_cases(title, kind):
    from app.services.explore.fund_updates import classify_news_kind
    assert classify_news_kind(title) == kind


@pytest.mark.parametrize("url,expected", [
    ("https://www.sebi.gov.in/x", True), ("https://SEBI.GOV.IN/x", True),
    ("https://amfiindia.com/x", True), ("https://a.nseindia.com/x", True), ("https://bseindia.com/x", True),
    ("https://sebi.gov.in.evil.example/x", False), ("https://notamfiindia.com/x", False),
    ("not a url", False), ("https://[invalid", False), ("https://evil.example/sebi.gov.in", False),
])
def test_is_official_url_cases(url, expected):
    from app.services.explore.fund_updates import is_official_url
    assert is_official_url(url) is expected


def test_manager_added_dated_inside_period(fund):
    assert ours(fund, "manager_added")[0]["occurred_on"] == "2026-10-20"
    row = fund.query(SchemeFundManager).filter_by(manager_name="Vikram Shah").one()
    row.managing_since = date(2020, 1, 1)
    fund.flush()
    assert ours(fund, "manager_added")[0]["occurred_on"] == "2026-10-31"


def test_manager_left(fund):
    manager(fund, "Old Mgr", "2026-09-30")
    fund.flush()
    item = ours(fund, "manager_left")[0]
    assert item["headline"] == "Old Mgr is no longer listed as a fund manager."
    assert item["occurred_on"] == "2026-10-31" and item["facts"] == {"name": "Old Mgr"}


def test_single_manager_period_gives_no_manager_item(fund):
    fund.query(SchemeFundManager).filter_by(reference_period=date(2026, 9, 30)).delete()
    assert not ours(fund, "manager_added") and not ours(fund, "manager_left")


def test_ter_change_pairs(fund):
    fund.add(SchemeTer(scheme_id=SID, reference_period=date(2026, 11, 30), ter_value=Decimal("1.10")))
    fund.add(SchemeTer(scheme_id=SID, reference_period=date(2026, 12, 1), ter_value=None))
    fund.add(SchemeTer(scheme_id=SID, reference_period=date(2026, 12, 2), ter_value=Decimal("1.20")))
    fund.flush()
    assert [i["facts"] for i in ours(fund, "ter_up")] == [{"from": "0.90", "to": "1.10"}]
    assert len(ours(fund, "ter_down")) == 1


def test_months_capped_at_12_and_window(fund, monkeypatch):
    from app.services.explore import fund_updates as module
    from app.services.analytics.holdings_history import MonthRef
    refs = [MonthRef(date(2026, m, 1), "history") for m in range(12, 0, -1)]
    refs += [MonthRef(date(2025, m, 1), "history") for m in (12, 11)]
    monkeypatch.setattr(module, "months_available", lambda *a: refs)
    monkeypatch.setattr(module, "holdings_changes", lambda *a, **k: SimpleNamespace(status="unavailable"))
    items = ours(fund, "month_published")
    assert len(items) == 12 and items[0]["occurred_on"] == "2026-11-30"
    assert items[-1]["occurred_on"] == "2025-12-31"


@pytest.mark.parametrize("new,exited,expected", [(1, 1, 0), (2, 1, 1), (None, None, 0)])
def test_portfolio_move_threshold(fund, monkeypatch, new, exited, expected):
    from app.services.explore import fund_updates as module
    calls = []
    def changes(db, scheme_id, month, *, now):
        calls.append((scheme_id, month, now))
        return SimpleNamespace(status="ready", model_dump=lambda **kw: {"counts": {"new": new, "exited": exited}})
    monkeypatch.setattr(module, "holdings_changes", changes)
    assert len(ours(fund, "portfolio_move")) == expected * 2
    assert calls == [(SID, date(2026, 10, 1), NOW), (SID, date(2026, 9, 1), NOW)]


def test_ordering_and_tiebreak(fund):
    news(fund, 9, "2026-10-31", "A fund update")
    news(fund, 8, "2026-10-31", "Another fund update")
    fund.flush()
    same_day = [i["id"] for i in payload(fund)["items"] if i["occurred_on"] == "2026-10-31"]
    assert same_day == [str(UUID(int=8)), str(UUID(int=9)), "unifolio:month_published:2026-10-31",
                        "unifolio:portfolio_move:2026-10-31", "unifolio:ter_down:2026-10-31"]


def test_cap_50_after_counts(fund):
    for n in range(100, 160):
        news(fund, n, "2026-12-01", "Fund strategy changed")
    fund.flush()
    result = payload(fund)
    assert len(result["items"]) == 50 and result["kind_counts"]["all"] == 70
    assert len(payload(fund, "portfolio")["items"]) == 4


def test_window_cutoff_is_365_days(fund):
    news(fund, 8, "2025-12-08", "Cutoff item")
    news(fund, 9, "2025-12-07", "Too old")
    news(fund, 10, "2026-12-09", "Future item")
    # UTC late evening on the day before cutoff falls on the cutoff in IST.
    news(fund, 11, "2025-12-07", "IST cutoff item")
    fund.flush()
    fund.get(FundNewsItem, UUID(int=11)).published_at = datetime(2025, 12, 7, 20, tzinfo=timezone.utc)
    fund.flush()
    ids = {i["id"] for i in payload(fund)["items"]}
    assert str(UUID(int=8)) in ids and str(UUID(int=11)) in ids
    assert str(UUID(int=9)) not in ids and str(UUID(int=10)) not in ids


def test_idcw_page_shows_family_updates(fund):
    twin = Scheme(id=UUID(int=121), name="Meridian IDCW", amc_name="Meridian Mutual Fund", family_key="FP",
                  sebi_category="Flexi Cap Fund", option_kind="idcw_payout")
    fund.add(twin)
    fund.flush()
    original = payload(fund)["items"]
    result = payload(fund, scheme_id=twin.id)["items"]
    assert [i for i in result if i["origin"] == "news"] == [i for i in original if i["origin"] == "news"]
    strip = lambda rows: [{k: v for k, v in r.items() if k != "url"} for r in rows]
    assert strip([i for i in result if i["kind"] == "manager_change"]) == strip([i for i in original if i["kind"] == "manager_change"])
    assert not any(i["code"] == "ter_down" for i in result)


def test_manager_fallback_latest_period_and_smallest_id(fund):
    for n, latest, name, active in [(122, "2026-11-30", "Later Manager", True),
                                     (123, "2026-11-30", "Tie Manager", True),
                                     (124, "2026-12-01", "Inactive Manager", False)]:
        fund.add(Scheme(id=UUID(int=n), name=name, amc_name="Meridian Mutual Fund", family_key="FP",
                        sebi_category="Flexi Cap Fund", is_active=active))
        fund.flush()
        manager(fund, "Asha Rao", "2026-09-30", scheme_id=UUID(int=n))
        manager(fund, "Asha Rao", latest, scheme_id=UUID(int=n))
        manager(fund, name, latest, scheme_id=UUID(int=n))
    fund.add(Scheme(id=UUID(int=125), name="IDCW", amc_name="Meridian Mutual Fund", family_key="FP", sebi_category="Flexi Cap Fund"))
    fund.flush()
    result = payload(fund, scheme_id=UUID(int=125))
    assert [i["facts"]["name"] for i in result["items"] if i["code"] == "manager_added"] == ["Later Manager"]
    assert ours(fund, "manager_added")[0]["facts"] == {"name": "Vikram Shah"}


def test_no_updates_reason(db_session):
    db_session.add(Scheme(id=SID, name="Empty Fund", amc_name="Example", sebi_category="Value Fund"))
    db_session.flush()
    assert payload(db_session) == {"status": "unavailable", "reason": "no_updates"}


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        payload(db_session)
    assert error.value.status_code == 404 and error.value.detail == "Scheme not found."


def test_no_float_and_no_write(fund):
    from app.services.explore import fund_updates as module
    writes = []
    def flush_seen(session, *args):
        writes.append((list(session.new), list(session.dirty), list(session.deleted)))
    event.listen(fund, "before_flush", flush_seen)
    try:
        result = payload(fund)
        def walk(value):
            assert not isinstance(value, float)
            if isinstance(value, dict):
                for child in value.values():
                    walk(child)
            elif isinstance(value, list):
                for child in value:
                    walk(child)
        walk(result)
        assert not writes and not fund.new and not fund.dirty and not fund.deleted
        assert not re.search(r"\bfloat\b", Path(module.__file__).read_text())
    finally:
        event.remove(fund, "before_flush", flush_seen)


def test_golden_payload(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text())
