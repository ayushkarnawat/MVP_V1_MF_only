import asyncio
import uuid
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.reference import Scheme, SchemeAaum
from app.services.analytics.amfi_aaum_client import (
    _extract_aaum_value,
    _most_recent_by_id,
    _parse_years_csv,
    _period_end_date,
    refresh_aaum_data,
)


def _session():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    return sessionmaker(autoflush=False, bind=engine)()


def _scheme(db, amfi_code):
    scheme = Scheme(
        id=uuid.uuid4(),
        amfi_code=amfi_code,
        isin="INF123",
        name="Test Fund",
        amc_name="HDFC AMC",
        sebi_category="Equity Scheme - Flexi Cap Fund",
    )
    db.add(scheme)
    db.commit()
    return scheme


def test_period_end_date_parses_full_month_name():
    assert _period_end_date({"period": "August 2026"}) == date(2026, 8, 31)


def test_period_end_date_parses_abbreviated_month_name():
    assert _period_end_date({"text": "Feb 2026"}) == date(2026, 2, 28)


def test_period_end_date_returns_none_for_unrecognized_label():
    assert _period_end_date({"period": "Q1 FY26"}) is None


def test_extract_aaum_value_reads_nested_field():
    row = {"AverageAumForTheMonth": {"ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas": "125000000.50"}}
    assert _extract_aaum_value(row) == Decimal("125000000.50")


def test_extract_aaum_value_returns_none_when_missing():
    assert _extract_aaum_value({}) is None


def test_parse_years_csv_reads_label_and_id_skipping_header():
    raw = "[3]{financial_year:string,id:int}\nApril 2026 - March 2027,1\nApril 2025 - March 2026,2\nApril 2024 - March 2025,3\n"
    assert _parse_years_csv(raw) == [
        {"financial_year": "April 2026 - March 2027", "id": 1},
        {"financial_year": "April 2025 - March 2026", "id": 2},
        {"financial_year": "April 2024 - March 2025", "id": 3},
    ]


def test_most_recent_by_id_picks_smallest_id():
    # AMFI counts down from the most recent entry (id 1 = newest).
    items = [{"id": 3}, {"id": 1}, {"id": 2}]
    assert _most_recent_by_id(items) == {"id": 1}


def test_most_recent_by_id_returns_none_for_empty_list():
    assert _most_recent_by_id([]) is None


def test_refresh_aaum_data_upserts_matched_scheme_by_amfi_code():
    db = _session()
    scheme = _scheme(db, "119551")

    # AMFI's id counts down from the most recent entry (id 1 = newest) —
    # `_most_recent_by_id` picks min(id), so id 1 must be the 2026-27 year
    # and August 2026 period here for the assertion below to hold.
    years = [{"id": 1, "financial_year": "April 2026 - March 2027"}, {"id": 2, "financial_year": "April 2025 - March 2026"}]
    periods = [{"id": 1, "period": "August 2026"}, {"id": 2, "period": "June 2026"}]
    rows = [
        {
            "AMFI_Code": "119551",
            "AverageAumForTheMonth": {"ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas": "50000000.00"},
        },
        {
            "AMFI_Code": "999999",
            "AverageAumForTheMonth": {"ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas": "10000000.00"},
        },
    ]

    with (
        patch("app.services.analytics.amfi_aaum_client._fetch_financial_years", new=AsyncMock(return_value=years)),
        patch("app.services.analytics.amfi_aaum_client._fetch_periods", new=AsyncMock(return_value=periods)),
        patch("app.services.analytics.amfi_aaum_client._fetch_aaum_rows", new=AsyncMock(return_value=rows)),
    ):
        result = asyncio.run(refresh_aaum_data(db))

    assert result.saved == 1 and result.reason is None and result.quarter_end == date(2026, 8, 31)
    aaum = db.get(SchemeAaum, (scheme.id, date(2026, 8, 31)))
    assert aaum.aaum_value == Decimal("50000000.00")
    # Unmatched AMFI_Code (999999) has no local scheme — no row created for it.
    assert db.query(SchemeAaum).count() == 1


def test_refresh_aaum_data_returns_false_when_no_financial_years():
    db = _session()
    with patch("app.services.analytics.amfi_aaum_client._fetch_financial_years", new=AsyncMock(return_value=[])):
        result = asyncio.run(refresh_aaum_data(db))
    assert result.saved == 0 and result.reason


def test_refresh_aaum_data_returns_false_on_fetch_failure():
    db = _session()
    with patch(
        "app.services.analytics.amfi_aaum_client._fetch_financial_years",
        new=AsyncMock(side_effect=httpx.ConnectError("boom")),
    ):
        result = asyncio.run(refresh_aaum_data(db))
    assert result.saved == 0 and result.reason


def test_refresh_aaum_data_returns_false_when_no_scheme_matches():
    db = _session()
    years = [{"id": 1, "financial_year": "April 2026 - March 2027"}]
    periods = [{"id": 1, "period": "August 2026"}]
    rows = [{"AMFI_Code": "000000", "AverageAumForTheMonth": {"ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas": "1.00"}}]

    with (
        patch("app.services.analytics.amfi_aaum_client._fetch_financial_years", new=AsyncMock(return_value=years)),
        patch("app.services.analytics.amfi_aaum_client._fetch_periods", new=AsyncMock(return_value=periods)),
        patch("app.services.analytics.amfi_aaum_client._fetch_aaum_rows", new=AsyncMock(return_value=rows)),
    ):
        result = asyncio.run(refresh_aaum_data(db))

    assert result.saved == 0 and result.reason
    assert db.query(SchemeAaum).count() == 0


def test_reason_says_what_was_missing(db_session, monkeypatch):
    from app.services.analytics import amfi_aaum_client as client
    from tests.scripts.broken_files import _aaum_handler
    handler = _aaum_handler(rows=[{"AMFICode": "100001"}] * 1840)
    original = httpx.AsyncClient.__init__

    def init(self, *args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        original(self, *args, **kwargs)
    monkeypatch.setattr(httpx.AsyncClient, "__init__", init)
    result = asyncio.run(client.refresh_aaum_data(db_session))
    assert result.saved == 0
    assert result.reason == "1840 rows, none with the field AMFI_Code"


@pytest.mark.parametrize("years,periods", [([], []), ([{"id": 1}], [])])
def test_no_years_or_periods_has_a_reason(db_session, monkeypatch, years, periods):
    from app.services.analytics import amfi_aaum_client as client
    monkeypatch.setattr(client, "_fetch_financial_years", AsyncMock(return_value=years))
    monkeypatch.setattr(client, "_fetch_periods", AsyncMock(return_value=periods))
    result = asyncio.run(client.refresh_aaum_data(db_session))
    assert result.saved == 0 and result.reason


def _job_result(db_session, monkeypatch, saved, quarter_end, reason):
    from types import SimpleNamespace
    from scripts.jobs import refresh_aaum_quarterly as job
    monkeypatch.setattr(job, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(job, "refresh_aaum_data", AsyncMock(return_value=SimpleNamespace(
        saved=saved, quarter_end=quarter_end, reason=reason)))
    return job.main()


def test_job_exits_1_when_nothing_was_saved(db_session, monkeypatch, capsys):
    assert _job_result(db_session, monkeypatch, 0, None, "no years") == 1
    assert "ALERT aaum-quarterly: no years" in capsys.readouterr().err


def test_job_exits_1_when_the_quarter_ended_more_than_200_days_ago(db_session, monkeypatch, capsys):
    from datetime import timedelta
    assert _job_result(db_session, monkeypatch, 1, date.today() - timedelta(days=201), None) == 1
    assert "ALERT aaum-quarterly:" in capsys.readouterr().err


def test_job_exits_0_on_a_good_file(db_session, monkeypatch):
    from datetime import timedelta
    assert _job_result(db_session, monkeypatch, 1, date.today() - timedelta(days=200), None) == 0


def test_reading_the_same_quarter_again_is_a_success(db_session, monkeypatch):
    from app.services.analytics import amfi_aaum_client as client
    _scheme(db_session, "100001")
    monkeypatch.setattr(client, "_fetch_financial_years", AsyncMock(return_value=[{"id": 1}]))
    monkeypatch.setattr(client, "_fetch_periods", AsyncMock(return_value=[{"id": 1, "period": "December 2026"}]))
    monkeypatch.setattr(client, "_fetch_aaum_rows", AsyncMock(return_value=[{
        "AMFI_Code": "100001", "AverageAumForTheMonth": {client._AAUM_VALUE_FIELD: "12.5"}}]))
    for _ in range(2):
        result = asyncio.run(client.refresh_aaum_data(db_session))
        assert result.saved == 1 and result.quarter_end == date(2026, 12, 31) and result.reason is None
    assert db_session.query(SchemeAaum).count() == 1


def test_a_new_year_without_a_quarter_yet_reads_the_year_before(db_session, monkeypatch):
    from app.services.analytics import amfi_aaum_client as client
    seen = []

    async def periods(year_id):
        seen.append(year_id)
        return [] if year_id == 1 else [{"id": 1, "period": "January - March 2027"}]
    monkeypatch.setattr(client, "_fetch_financial_years", AsyncMock(return_value=[{"id": 1}, {"id": 2}]))
    monkeypatch.setattr(client, "_fetch_periods", periods)
    monkeypatch.setattr(client, "_fetch_aaum_rows", AsyncMock(return_value=[]))
    result = asyncio.run(client.refresh_aaum_data(db_session))
    assert seen == [1, 2]
    assert result.quarter_end == date(2027, 3, 31)
