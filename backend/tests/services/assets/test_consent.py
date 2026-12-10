from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.enums import ConsentAction, ConsentPurpose
from app.services.admin import content
from app.services.assets import consent, sources
from app.services.auth.session import get_asset_user
from app.services.legal import consent as legal_consent


@pytest.fixture
def published(monkeypatch):
    row = SimpleNamespace(version=3, body={"text": "Admin-published asset notice"})
    def current(db, kind, key, *, on):
        assert (kind, key) == ("consent", "asset_tracking")
        assert isinstance(on, date)
        return row
    monkeypatch.setattr(content, "current", current)
    monkeypatch.setattr(legal_consent, "latest_state", lambda db, uid: {})
    return row


def test_consent_required_before_first_add(published):
    with pytest.raises(HTTPException) as exc:
        get_asset_user(user=SimpleNamespace(id=uuid4()), db=None)
    assert exc.value.status_code == 403
    assert exc.value.detail == {"code": "asset_consent_required"}


def test_consent_text_comes_from_admin_published_version(published):
    result = consent.status(None, uuid4())
    assert result.model_dump() == {"document_type": "asset_tracking", "document_version": "3",
                                   "content": published.body["text"], "accepted": False}
    published.version, published.body = 4, {"text": "Revised admin notice"}
    result = consent.status(None, uuid4())
    assert result.document_version == "4"
    assert result.content == "Revised admin notice"


@pytest.mark.parametrize("action,version,accepted", [
    (ConsentAction.GIVEN, "3", True), (ConsentAction.GIVEN, "2", False),
    (ConsentAction.WITHDRAWN, "3", False),
])
def test_status_requires_current_given_consent(published, monkeypatch, action, version, accepted):
    monkeypatch.setattr(legal_consent, "latest_state", lambda db, uid: {
        ConsentPurpose.ASSET_TRACKING: SimpleNamespace(action=action, document_version=version)})
    assert consent.status(None, uuid4()).accepted is accepted


@pytest.mark.parametrize("row", [None, SimpleNamespace(version=1, body={}),
                                    SimpleNamespace(version=1, body={"text": "  "}),
                                    SimpleNamespace(version=1, body={"text": 42})])
def test_missing_published_text_fails_closed(monkeypatch, row):
    monkeypatch.setattr(content, "current", lambda *args, **kwargs: row)
    with pytest.raises(HTTPException) as exc:
        consent.status(None, uuid4())
    assert exc.value.detail == {"code": "asset_consent_required"}


def test_gold_for_minor_member_blocked_until_counsel_flag(monkeypatch):
    monkeypatch.setattr(consent, "flag_enabled", lambda db, key, **kwargs: False)
    with pytest.raises(HTTPException) as exc:
        consent.require_gold_member(None, user_id=uuid4(), is_minor=True)
    assert exc.value.detail == {"code": "minor_gold_disabled"}
    consent.require_gold_member(None, user_id=uuid4(), is_minor=False)
    monkeypatch.setattr(consent, "flag_enabled", lambda db, key, **kwargs: key == "assets.minors_enabled")
    consent.require_gold_member(None, user_id=uuid4(), is_minor=True)


def test_data_sources_payload_lists_amfi_rbi_nhb_india_post_godl_india_and_states_with_update_cadence():
    rows = {row.key: row for row in sources.data_sources()}
    assert set(rows) == {"amfi", "rbi", "nhb", "india_post", "maharashtra", "delhi"}
    assert all(row.name and row.update_cadence and row.used_for for row in rows.values())
    assert rows["amfi"].update_cadence == "Daily"
    assert rows["rbi"].update_cadence == "Weekly notice checks"
    assert rows["nhb"].update_cadence == "Quarterly"
    assert rows["india_post"].update_cadence == "Monthly"
    assert rows["maharashtra"].update_cadence == "User-entered rate from the official lookup"
    assert rows["delhi"].update_cadence == "Annual review of the manually entered table"


def test_godl_india_attribution_string_present():
    row = next(row for row in sources.data_sources() if row.key == "india_post")
    assert row.attribution == "Source: Department of Posts, Government of India, via data.gov.in. Licensed under the Government Open Data License - India (GODL-India)."


def test_withdrawal_erases_gold_and_property_data(db_session, populated):
    from app.models import assets as models
    from app.models.user import HouseholdMember, User
    from app.services.assets import privacy

    user, members, _ = populated
    property_asset = models.Asset(user_id=user.id, asset_class="real_estate", subtype="residential",
                                  name="Test property", status="active", acquired_on_precision="day",
                                  cost_basis_kind="purchase", entry_precision="exact", source="manual")
    db_session.add(property_asset)
    db_session.flush()
    db_session.add(models.PropertyDetail(asset_id=property_asset.id))
    db_session.flush()
    privacy.delete_for_user(db_session, user.id)
    assert all(not rows for rows in privacy.export_for_user(db_session, user.id).values())
    assert db_session.get(User, user.id) is user
    assert db_session.query(HouseholdMember).filter_by(user_id=user.id).count() == len(members)
