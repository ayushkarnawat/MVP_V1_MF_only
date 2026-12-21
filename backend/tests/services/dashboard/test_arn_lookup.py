import uuid
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.enums import ArnStatus
from app.models.reference import ArnDirectory
from app.services.dashboard.arn_lookup import _bare_arn_digits, _fetch_arn_record, resolve_arn, resolve_arn_details


def _session():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    return sessionmaker(autoflush=False, bind=engine)()


def test_bare_arn_digits_strips_arn_prefix_case_insensitively():
    assert _bare_arn_digits("ARN-0671") == "0671"
    assert _bare_arn_digits("arn-0671") == "0671"
    assert _bare_arn_digits("0671") == "0671"


# Real response captured live against AMFI's distributor-search endpoint
# during design (2026-08-07):
# GET https://www.amfiindia.com/api/distributor-agent?strOpt=ALL&search=0671&page=1&pageSize=1
# -> {"data": [{"ARN": "0671", "ARNHolderName": "Multiplize Investment
#     Services", "ARNValidTill": "2027-10-18T00:00:00.000Z", ...}],
#     "meta": {"total": 1, ...}}
# Confirms the endpoint is real and this shape is correct. Every test below
# mocks _fetch_arn_record directly (same convention as test_nav.py mocking
# _fetch_nav_history) — no live network call in the suite.
#
# The captured ARNValidTill (2027-10-18) is real but not permanently in the
# future — hardcoding it as an "ACTIVE" fixture would make this test start
# failing the day that date passes. _REAL_ACTIVE_RECORD stays as the
# verified example only; test payloads below use a synthetic 2099 date for
# "definitely active" and a synthetic 2020 date for "definitely expired".
_REAL_ACTIVE_RECORD = {
    "ARN": "0671",
    "ARNHolderName": "Multiplize Investment Services",
    "ARNValidTill": "2027-10-18T00:00:00.000Z",
}


def test_resolve_arn_returns_cached_row_without_fetching():
    import asyncio

    db = _session()
    db.add(ArnDirectory(arn_code="ARN-0671", distributor_name="Cached Name", status=ArnStatus.ACTIVE))
    db.commit()

    with patch(
        "app.services.dashboard.arn_lookup._fetch_arn_record",
        new=AsyncMock(side_effect=AssertionError("should not fetch")),
    ):
        result = asyncio.run(resolve_arn(db, "ARN-0671"))

    assert result.distributor_name == "Cached Name"
    assert result.status == ArnStatus.ACTIVE


def test_resolve_arn_writes_active_when_found_with_future_valid_till():
    import asyncio

    db = _session()
    active_record = {**_REAL_ACTIVE_RECORD, "ARNValidTill": "2099-01-01T00:00:00.000Z"}

    with patch(
        "app.services.dashboard.arn_lookup._fetch_arn_record",
        new=AsyncMock(return_value=active_record),
    ):
        result = asyncio.run(resolve_arn(db, "ARN-0671"))

    assert result.status == ArnStatus.ACTIVE
    assert result.distributor_name == "Multiplize Investment Services"
    cached = db.get(ArnDirectory, "ARN-0671")
    assert cached is not None and cached.status == ArnStatus.ACTIVE


def test_resolve_arn_writes_suspended_when_found_with_past_valid_till():
    import asyncio

    db = _session()
    expired_record = {**_REAL_ACTIVE_RECORD, "ARN": "0999", "ARNValidTill": "2020-01-01T00:00:00.000Z"}

    with patch(
        "app.services.dashboard.arn_lookup._fetch_arn_record",
        new=AsyncMock(return_value=expired_record),
    ):
        result = asyncio.run(resolve_arn(db, "ARN-0999"))

    assert result.status == ArnStatus.SUSPENDED


def test_resolve_arn_writes_invalid_when_amfi_has_no_record():
    import asyncio

    db = _session()

    with patch(
        "app.services.dashboard.arn_lookup._fetch_arn_record",
        new=AsyncMock(return_value=None),
    ):
        result = asyncio.run(resolve_arn(db, "ARN-9999999"))

    assert result.status == ArnStatus.INVALID
    assert result.distributor_name is None


def test_resolve_arn_writes_nothing_and_returns_none_on_fetch_failure():
    import asyncio

    db = _session()

    with patch(
        "app.services.dashboard.arn_lookup._fetch_arn_record",
        new=AsyncMock(side_effect=httpx.ConnectError("boom")),
    ):
        result = asyncio.run(resolve_arn(db, "ARN-5555"))

    assert result is None
    assert db.get(ArnDirectory, "ARN-5555") is None


def test_resolve_arn_writes_nothing_and_returns_none_on_malformed_record():
    """AMFI's endpoint is undocumented/reverse-engineered — a 200 response
    missing an expected field (or with an unparseable date) is just as real
    a failure mode as a network error, and must degrade the same way:
    nothing cached, caller falls back to the raw ARN, retried next time."""
    import asyncio

    db = _session()
    malformed_record = {"ARN": "0671"}  # missing ARNHolderName/ARNValidTill

    with patch(
        "app.services.dashboard.arn_lookup._fetch_arn_record",
        new=AsyncMock(return_value=malformed_record),
    ):
        result = asyncio.run(resolve_arn(db, "ARN-0671"))

    assert result is None
    assert db.get(ArnDirectory, "ARN-0671") is None


_DETAILS_RECORD = {
    "ARN": "112233",
    "ARNHolderName": "Alpha Wealth Services",
    "Address": "Office 4, Example Road",
    "City": "Pune",
    "Pin": "411045",
    "TelephoneNumber_O": "9000000001",
    "TelephoneNumber_R": "9000000002",
    "Email": "contact@alpha.example",
    "EUIN": "E123456",
    "ARNValidTill": "2099-01-01T00:00:00.000Z",
}


@pytest.mark.parametrize(("office_phone", "valid_till", "expected_status"), [
    ("9000000001", "2099-01-01T00:00:00.000Z", ArnStatus.ACTIVE),
    ("", "2099-01-01T00:00:00.000Z", ArnStatus.ACTIVE),
    (None, "2020-01-01T00:00:00.000Z", ArnStatus.SUSPENDED),
])
def test_details_fill_old_cached_row_once(office_phone, valid_till, expected_status):
    import asyncio

    with _session() as db:
        db.add(ArnDirectory(arn_code="ARN-112233", distributor_name="Old Name", status=ArnStatus.INVALID))
        db.commit()
        record = {**_DETAILS_RECORD, "TelephoneNumber_O": office_phone, "ARNValidTill": valid_till}
        with patch(
            "app.services.dashboard.arn_lookup._fetch_arn_record", new=AsyncMock(return_value=record),
        ) as fetch:
            row, outcome = asyncio.run(resolve_arn_details(db, "ARN-112233"))
            assert outcome == "found"
            assert row is not None
            checked_at = row.details_checked_at
            db.expire_all()
            again, outcome = asyncio.run(resolve_arn_details(db, "ARN-112233"))
            fetch.assert_awaited_once_with("ARN-112233")
        assert outcome == "found" and again is row
        assert row.distributor_name == "Alpha Wealth Services"
        assert row.status == expected_status
        assert row.address == "Office 4, Example Road"
        assert row.city == "Pune" and row.pin == "411045"
        assert row.phone == (office_phone or "9000000002")
        assert row.email == "contact@alpha.example" and row.euin == "E123456"
        assert row.valid_till == datetime.strptime(valid_till, "%Y-%m-%dT%H:%M:%S.%fZ").date()
        assert row.last_checked_at is not None and checked_at is not None
        assert row.details_checked_at.replace(tzinfo=timezone.utc) == checked_at.replace(tzinfo=timezone.utc)


@pytest.mark.parametrize("cached", [False, True])
@pytest.mark.parametrize("failure", ["http", "missing_key", "bad_date", "wrong_type"])
def test_details_failure_caches_nothing(cached, failure):
    import asyncio

    with _session() as db:
        if cached:
            db.add(ArnDirectory(
                arn_code="ARN-445566", distributor_name="Keep Name", status=ArnStatus.ACTIVE,
                phone="9000000003", email="keep@alpha.example",
            ))
            db.commit()
        record = {**_DETAILS_RECORD, "ARN": "445566"}
        if failure == "missing_key":
            del record["ARNHolderName"]
        elif failure == "bad_date":
            record["ARNValidTill"] = "invalid"
        elif failure == "wrong_type":
            record["ARNValidTill"] = None
        fetch = AsyncMock(side_effect=httpx.ConnectError("unavailable")) if failure == "http" else AsyncMock(return_value=record)
        with patch("app.services.dashboard.arn_lookup._fetch_arn_record", new=fetch):
            assert asyncio.run(resolve_arn_details(db, "ARN-445566")) == (None, "unavailable")
        assert not db.new and not db.dirty
        db.expire_all()
        row = db.get(ArnDirectory, "ARN-445566")
        if cached:
            assert row.distributor_name == "Keep Name" and row.status == ArnStatus.ACTIVE
            assert row.phone == "9000000003" and row.email == "keep@alpha.example"
            assert row.last_checked_at is None and row.details_checked_at is None
        else:
            assert row is None


@pytest.mark.parametrize("cached", [False, True])
def test_details_not_found_caches_invalid(cached):
    import asyncio

    with _session() as db:
        if cached:
            db.add(ArnDirectory(
                arn_code="ARN-445566", distributor_name="Old Name", status=ArnStatus.ACTIVE,
                address="Old Address", city="Pune", pin="411045", phone="9000000003",
                email="old@alpha.example", euin="E123456", valid_till=date(2099, 1, 1),
            ))
            db.commit()
        with patch(
            "app.services.dashboard.arn_lookup._fetch_arn_record", new=AsyncMock(return_value=None),
        ) as fetch:
            row, outcome = asyncio.run(resolve_arn_details(db, "ARN-445566"))
            assert outcome == "not_found" and row.status == ArnStatus.INVALID
            db.expire_all()
            again, outcome = asyncio.run(resolve_arn_details(db, "ARN-445566"))
            fetch.assert_awaited_once_with("ARN-445566")
        assert outcome == "not_found" and again is row
        assert row.last_checked_at is not None and row.details_checked_at is not None
        for field in ("distributor_name", "address", "city", "pin", "phone", "email", "euin", "valid_till"):
            assert getattr(row, field) is None


@pytest.mark.parametrize("checked_at", [None, datetime(2026, 1, 1, tzinfo=timezone.utc)])
def test_resolve_arn_unchanged_for_cached_rows(checked_at):
    import asyncio

    with _session() as db:
        row = ArnDirectory(
            arn_code="ARN-112233", distributor_name="Cached Name", status=ArnStatus.ACTIVE,
            phone="9000000001", details_checked_at=checked_at,
        )
        db.add(row)
        db.commit()
        with patch(
            "app.services.dashboard.arn_lookup._fetch_arn_record",
            new=AsyncMock(side_effect=AssertionError("must use cached row")),
        ) as fetch:
            assert asyncio.run(resolve_arn(db, "ARN-112233")) is row
            fetch.assert_not_awaited()
        assert row.distributor_name == "Cached Name" and row.phone == "9000000001"
        assert (row.details_checked_at is None) == (checked_at is None)


@pytest.mark.parametrize(("returned_arn", "matches"), [
    ("99112233", False), ("arn-112233", True), ("112233", True),
])
def test_fetch_arn_record_rejects_a_different_arn_first(returned_arn, matches):
    first = {**_DETAILS_RECORD, "ARN": returned_arn}
    response = httpx.Response(200, request=httpx.Request("GET", "https://www.amfiindia.com/api/distributor-agent"),
                              json={"data": [first, _DETAILS_RECORD], "meta": {"total": 2}})
    with patch("app.services.dashboard.arn_lookup.httpx.AsyncClient") as client_class:
        client = client_class.return_value.__aenter__.return_value
        client.get = AsyncMock(return_value=response)
        coroutine = _fetch_arn_record("ARN-112233")
        with pytest.raises(StopIteration) as result:
            coroutine.send(None)
        assert result.value.value == (first if matches else None)


@pytest.mark.parametrize("details", [False, True])
def test_resolvers_do_not_cache_another_distributors_details(details):
    import asyncio

    with _session() as db:
        with patch("app.services.dashboard.arn_lookup._fetch_arn_record", new=AsyncMock(
            return_value={**_DETAILS_RECORD, "ARN": "99112233"},
        )):
            if details:
                row, outcome = asyncio.run(resolve_arn_details(db, "ARN-112233"))
                assert outcome == "not_found"
            else:
                row = asyncio.run(resolve_arn(db, "ARN-112233"))
        assert row.status == ArnStatus.INVALID and row.distributor_name is None
        assert row.phone is None and row.email is None
        assert db.get(ArnDirectory, "ARN-99112233") is None
