"""The gold and real_estate flags: default OFF, account-scoped, enforced server side (not just in the UI)."""
import asyncio
import sys
from datetime import date, datetime, timezone
from decimal import Decimal as D
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.models.assets import Asset, AssetOwner, AssetValuation, GoldDetail
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.auth.session import get_asset_user, get_data_user
from app.services.settings import clear_settings_cache
from tests.api.test_head_change_consent import _signed_up_and_consented
from tests.api.test_head_change_routes import _db

pytestmark = pytest.mark.real_asset_flags
ON = date(2026, 12, 10)
GATED = [("/gold/dashboard", "gold"), ("/metals/rates", "gold"), ("/real-estate/dashboard", "real_estate"),
         ("/places/pin/411001", "real_estate")]


@pytest.fixture
def account(client):
    headers, uid = _signed_up_and_consented(client, "+919300009601")
    client.app.dependency_overrides[get_asset_user] = get_data_user
    clear_settings_cache()
    yield headers, UUID(uid), client
    client.app.dependency_overrides.pop(get_asset_user, None)
    clear_settings_cache()


def switch(client, key, *, on=True, allow=()):
    db = _db(client)
    db.add(FeatureFlag(key=key, environment=settings.environment, on=on, allow_list=[str(a) for a in allow],
                       approved_by="test"))
    db.commit()
    db.close()
    clear_settings_cache()


@pytest.mark.parametrize("path,key", GATED)
def test_routes_blocked_when_flag_off_and_open_when_on(account, path, key):
    headers, uid, client = account
    assert client.get(path, headers=headers).status_code == 404
    switch(client, key, on=False, allow=[uid])  # account allow-list works too
    assert client.get(path, headers=headers).status_code != 404


def test_one_flag_does_not_open_the_other_class(account):
    headers, _, client = account
    switch(client, "gold")
    assert client.get("/gold/dashboard", headers=headers).status_code == 200
    assert client.get("/real-estate/dashboard", headers=headers).status_code == 404


def test_mf_only_routes_unaffected_with_flags_off(account):
    headers, _, client = account
    assert client.get("/household-members", headers=headers).status_code == 200
    assert client.get("/assets/consent", headers=headers).status_code in {200, 403}


def test_me_exposes_both_flags(account):
    headers, uid, client = account
    assert client.get("/auth/me", headers=headers).json()["flags"]["gold"] is False
    switch(client, "gold")
    switch(client, "real_estate", on=False, allow=[uid])
    flags = client.get("/auth/me", headers=headers).json()["flags"]
    assert flags["gold"] is True and flags["real_estate"] is True


def test_flags_are_registered_for_admin():
    from app.services.admin.settings_admin import KNOWN_FLAG_KEYS
    assert {"gold", "real_estate", "assets.minors_enabled"} <= set(KNOWN_FLAG_KEYS)


def _seed_gold(db):
    from app.models.user import User
    user = User(phone_number="+919300009602", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name="Test investor", created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    row = Asset(user_id=user.id, asset_class="gold", subtype="physical", name="Test gold", status="active",
                acquired_on=date(2020, 1, 1), acquired_on_precision="day", cost_basis_kind="purchase",
                entry_precision="exact", source="manual")
    db.add(row)
    db.flush()
    db.add_all([AssetOwner(asset_id=row.id, household_member_id=member.id, share_pct=D("100")),
                AssetValuation(asset_id=row.id, as_of=ON, value=D("200"), source="self"),
                GoldDetail(asset_id=row.id, gold_type="physical", gross_weight_g=D("2"))])
    db.flush()
    return user, member


def test_home_allocation_ignores_assets_of_a_flag_off_account(db_session, monkeypatch):
    from app.services.home.allocation import build_allocation
    from app.services.metals.provider import RateQuote
    from app.services.networth import aggregator
    monkeypatch.setattr("app.services.gold.holdings_reader.EtfDerivedProvider.rate",
                        lambda *a: RateQuote(D("100"), ON, "test", "Test rate", False, 0))
    monkeypatch.setattr("app.services.home.allocation._load_mf_allocation", AsyncMock(
        return_value=build_allocation(total_value=D("0"), mix=None, buckets=None, members=None)))
    user, member = _seed_gold(db_session)
    clear_settings_cache()
    off = asyncio.run(aggregator.compute_networth(db_session, [member.id], ON, user_id=user.id))
    assert off.has_assets is False and off.classes["gold"].gross_value == 0
    db_session.add(FeatureFlag(key="gold", environment=settings.environment, on=True, allow_list=[],
                               approved_by="test"))
    db_session.flush()
    clear_settings_cache()
    on = asyncio.run(aggregator.compute_networth(db_session, [member.id], ON, user_id=user.id))
    assert on.classes["gold"].gross_value == D("200")
    clear_settings_cache()


def test_reminders_skip_a_flag_off_account(db_session):
    from app.services.assets import reminders
    user, _ = _seed_gold(db_session)
    clear_settings_cache()
    assert reminders._candidates(db_session, user.id, ON, digest=False) == []
    clear_settings_cache()


def test_manual_gold_fund_already_held_in_mf_folio_is_rejected(account, monkeypatch):
    headers, uid, client = account
    switch(client, "gold")
    db = _db(client)
    member = HouseholdMember(id=uuid4(), user_id=uid, name="Test investor", created_at=datetime.now(timezone.utc))
    scheme = Scheme(id=uuid4(), name="Test Gold Fund", amc_name="Synthetic AMC",
                    sebi_category="Other Scheme - Gold ETF")
    db.add_all([member, scheme])
    db.flush()
    db.add(Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="123"))
    db.commit()
    member_id, scheme_id = member.id, scheme.id
    db.close()
    from app.api import gold
    monkeypatch.setattr(gold, "classify_fund", lambda *a, **k: type("C", (), {"asset_class": gold.AssetClass.GOLD})())
    body = {"gold_type": "fund", "name": "Test Gold Fund", "scheme_id": str(scheme_id),
            "acquired_on": "2025-01-01", "quantity": "10", "amount_paid": "1000",
            "cost_basis_kind": "purchase", "member_id": str(member_id)}
    response = client.post("/gold/holdings", json=body, headers=headers)
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "This fund is already in your mutual fund holdings."


def test_asset_reminder_job_exits_one_when_an_account_failed(monkeypatch, capsys):
    sys.path.insert(0, ".")
    from scripts.jobs import asset_reminders_daily as job
    from app.services.assets.reminders import Counts
    monkeypatch.setattr(job, "SessionLocal", lambda: __import__("contextlib").nullcontext(type("S", (), {"commit": lambda s: None})()))
    for failed, code in ((1, 1), (0, 0)):
        monkeypatch.setattr(job, "run_daily", lambda db, now, f=failed: Counts(accounts_checked=1, accounts_failed=f))
        monkeypatch.setattr(sys, "argv", ["job"])
        assert job.main() == code
    assert "ASSET_REMINDER_ALERT" in capsys.readouterr().out


def test_pin_directory_job_exits_zero_with_info_when_no_csv(monkeypatch, tmp_path, capsys):
    from scripts.jobs import refresh_pin_directory_monthly as job
    monkeypatch.setattr(sys, "argv", ["job", "--csv", str(tmp_path / "missing.csv")])
    assert job.main() == 0
    assert "INFO" in capsys.readouterr().out


def test_delhi_loader_reports_a_missing_csv_clearly(db_session, tmp_path):
    from scripts.jobs import load_rr_delhi
    with pytest.raises(FileNotFoundError, match="--csv"):
        load_rr_delhi.load(db_session, tmp_path / "nope.csv")
    assert load_rr_delhi.DEFAULT_CSV.is_file()
