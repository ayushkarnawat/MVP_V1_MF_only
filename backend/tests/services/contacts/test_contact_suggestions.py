import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest

from app.models.contacts import Contact
from app.models.enums import ArnStatus
from app.models.reference import ArnDirectory
from app.services.contacts import suggestions as module
from app.services.contacts.service import MemberNotYours
from app.services.dashboard import arn_lookup
from app.services.import_.facts import write_fact
from tests.services.contacts.test_suggestions import family, _folio, NOW


def grouped(db, user, member_id=None):
    build = getattr(module, "build_suggestions", None)
    assert build is not None, "grouped suggestions service is missing"
    return asyncio.run(build(db, user_id=user.id, member_id=member_id)).model_dump()


@pytest.fixture
def held(db_session, family, monkeypatch):
    user, other, member, sibling, _, foreign = family
    folio = _folio(db_session, member, "ARN-112233")
    monkeypatch.setattr(arn_lookup, "_fetch_arn_record", AsyncMock(return_value=None))
    return user, other, member, sibling, foreign, folio


def test_grouped_distributor_name_from_arn_directory(db_session, held):
    user, _, member, _, foreign, _ = held
    db_session.add(ArnDirectory(arn_code="ARN-112233", distributor_name="Alpha Services",
        status=ArnStatus.ACTIVE, details_checked_at=datetime.now(timezone.utc)))
    db_session.commit()
    item = grouped(db_session, user, member.id)["groups"][0]["items"][0]
    assert (item["name"], item["name_source"], item["arn"]) == ("Alpha Services", "amfi", "ARN-112233")
    with pytest.raises(MemberNotYours):
        grouped(db_session, user, foreign.id)


def test_grouped_unknown_arn_name_null(db_session, held):
    item = grouped(db_session, held[0])["groups"][0]["items"][0]
    assert item["arn"] == "ARN-112233"
    assert item["name"] is None and item["name_source"] is None


def test_grouped_register_timeout_returns_null_not_error(db_session, held, monkeypatch):
    assert module.REGISTER_TIMEOUT_SECONDS == 3
    async def slow_register(arn):
        await asyncio.sleep(1)
    monkeypatch.setattr(arn_lookup, "_fetch_arn_record", slow_register)
    monkeypatch.setattr(module, "REGISTER_TIMEOUT_SECONDS", 0.001, raising=False)
    item = grouped(db_session, held[0])["groups"][0]["items"][0]
    assert item["name"] is None and item["name_source"] is None
    assert db_session.get(ArnDirectory, "ARN-112233") is None


def test_grouped_name_cached(db_session, held, monkeypatch):
    now = datetime.now(timezone.utc)
    row = ArnDirectory(arn_code="ARN-112233", distributor_name="Cached Services",
        status=ArnStatus.ACTIVE, details_checked_at=now - timedelta(hours=23))
    db_session.add(row)
    db_session.commit()
    fetch = AsyncMock(return_value={"ARN": "112233", "ARNHolderName": "Refreshed Services",
        "ARNValidTill": "2029-10-18T00:00:00.000Z"})
    monkeypatch.setattr(arn_lookup, "_fetch_arn_record", fetch)
    assert grouped(db_session, held[0])["groups"][0]["items"][0]["name"] == "Cached Services"
    row.details_checked_at = now - timedelta(hours=25)
    db_session.commit()
    assert grouped(db_session, held[0])["groups"][0]["items"][0]["name"] == "Refreshed Services"
    assert grouped(db_session, held[0])["groups"][0]["items"][0]["name"] == "Refreshed Services"
    assert fetch.await_count == 1


def test_grouped_houses_and_registrars_from_holdings(db_session, held):
    user, _, member, sibling, foreign, folio = held
    write_fact(db_session, folio_id=folio.id, fact="registrar", value="KFintech", state="known",
        reason=None, source="cas_cams", as_of=NOW.date(), import_id=None)
    _folio(db_session, sibling, None, number=2, amc="Beacon MF")
    _folio(db_session, foreign, None, number=3, amc="Foreign MF")
    houses = grouped(db_session, user)["groups"][1]["items"]
    assert {row["name"] for row in houses} == {"Alpha MF", "Beacon MF", "KFintech"}
    assert {row["name"] for row in grouped(db_session, user, member.id)["groups"][1]["items"]} == {"Alpha MF", "KFintech"}
    assert next(row for row in houses if row["name"] == "KFintech")["detail"] == "Registrar for 1 of your funds"


def test_grouped_regulators_static_list_includes_sebi_scores(db_session, held):
    regulators = grouped(db_session, held[0])["groups"][2]["items"]
    assert {row["name"] for row in regulators} == {
        "SEBI SCORES", "AMFI investor help", "KFintech investor help", "CAMS investor help"}
    assert all(row["arn"] is None and row["detail"].startswith("https://") for row in regulators)


def test_grouped_existing_contacts_excluded(db_session, held):
    user, other, member, _, _, _ = held
    _folio(db_session, member, "ARN-445566", number=2)
    db_session.add(ArnDirectory(arn_code="ARN-445566", distributor_name="Saved By Name",
        status=ArnStatus.ACTIVE, details_checked_at=datetime.now(timezone.utc)))
    db_session.add_all([
        Contact(user_id=user.id, role="mf_distributor", name="Saved", registration_id="112233"),
        Contact(user_id=user.id, role="mf_distributor", name="Saved By Name"),
        Contact(user_id=user.id, role="other", name=" alpha mf "),
        Contact(user_id=user.id, role="other", name="SEBI SCORES"),
        Contact(user_id=other.id, role="other", name="AMFI investor help"),
        Contact(user_id=user.id, role="other", name="CAMS investor help", deleted_at=NOW),
    ])
    db_session.commit()
    groups = grouped(db_session, user)["groups"]
    assert groups[0]["items"] == groups[1]["items"] == []
    assert {row["name"] for row in groups[2]["items"]} == {
        "AMFI investor help", "KFintech investor help", "CAMS investor help"}


def test_old_suggestions_response_unchanged(db_session, held):
    user, _, member, *_ = held
    row = ArnDirectory(arn_code="ARN-112233", distributor_name="Legacy Services", status=ArnStatus.ACTIVE,
        details_checked_at=datetime.now(timezone.utc) - timedelta(days=2))
    db_session.add(row)
    db_session.commit()
    result = asyncio.run(module.suggestions(db_session, user_id=user.id))
    assert [item.model_dump() for item in result] == [{"arn": "ARN-112233", "name": "Legacy Services",
        "fund_count": 1, "member_names": [member.name], "amfi": "found"}]
