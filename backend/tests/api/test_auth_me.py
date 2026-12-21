"""Task 5.6: /auth/me gains `head_member_id` and `head_change_pending`, read-only and additive."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import event

from app.models.auth import HeadChangeRequest
from app.models.user import HouseholdMember
from tests.api.test_head_change_routes import (
    _db,
    _household,
    _signup,
    _start,
    _verify_all_codes,
)

OLD_KEYS = {
    "user_id",
    "phone_number",
    "email",
    "onboarding_step",
    "onboarding_completed",
    "investor_type",
    "primary_goals",
    "pending_deletion",
    "deletion_scheduled_at",
    "self_name",
    "created_at",
    "consent_outdated",
}


def _me(client, household):
    return client.get("/auth/me", headers=household["headers"])


def _head_id(client, household) -> str:
    db = _db(client)
    try:
        return str(
            db.query(HouseholdMember.id)
            .filter(
                HouseholdMember.user_id == uuid.UUID(household["user_id"]),
                HouseholdMember.is_head.is_(True),
            )
            .scalar()
        )
    finally:
        db.close()


def _without_clock(status: dict) -> dict:
    return {key: value for key, value in status.items() if key != "expires_in_seconds"}


def test_auth_me_returns_head_member_id_and_pending_request(client):
    household = _household(client)
    head_id = _head_id(client, household)

    before = _me(client, household)
    assert before.status_code == 200
    assert before.json()["head_member_id"] == head_id
    assert before.json()["head_change_pending"] is None

    started = _start(client, household)
    pending = _me(client, household).json()["head_change_pending"]

    assert pending is not None
    assert _without_clock(pending) == _without_clock(started.json()["request"])
    assert pending["status"] == "pending"
    assert pending["verified_count"] == 1
    assert 0 < pending["expires_in_seconds"] <= 600
    assert set(pending) == set(started.json()["request"])

    _verify_all_codes(client, household, started)
    ready = _me(client, household).json()["head_change_pending"]
    assert (ready["status"], ready["ready"], ready["verified_count"]) == ("ready", True, 4)

    cancelled = client.post(
        "/auth/head-change/cancel", json={}, headers=household["headers"]
    )
    assert cancelled.status_code == 200
    assert _me(client, household).json()["head_change_pending"] is None


def test_auth_me_keeps_every_existing_field(client):
    household = _household(client, suffix="2")

    body = _me(client, household).json()

    assert OLD_KEYS <= set(body)
    assert set(body) == OLD_KEYS | {
        "head_member_id",
        "head_change_pending",
        "consent_outdated_reason",
        "flags",
    }
    assert body["email"] == "head-route-2@example.com"
    assert body["self_name"] == "Head 2"


def test_auth_me_for_an_account_with_no_head_and_no_request_returns_nulls(client):
    token, _ = _signup(client, "+919100000033")

    body = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    assert body["head_member_id"] is None
    assert body["head_change_pending"] is None


def test_the_pending_state_is_the_callers_own_never_another_accounts(client):
    first = _household(client, suffix="3")
    second = _household(client, suffix="4")
    _start(client, first)

    assert _me(client, first).json()["head_change_pending"] is not None
    assert _me(client, second).json()["head_change_pending"] is None
    assert _me(client, second).json()["head_member_id"] == _head_id(client, second)
    assert _me(client, second).json()["head_member_id"] != _head_id(client, first)


def test_auth_me_writes_nothing_even_when_a_pending_request_has_expired(client):
    household = _household(client, suffix="5")
    started = _start(client, household)
    request_id = uuid.UUID(started.json()["request"]["request_id"])
    db = _db(client)
    request = db.get(HeadChangeRequest, request_id)
    request.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    engine = db.get_bind()
    db.close()

    writes: list[str] = []

    def record_writes(_conn, _cursor, statement, _params, _context, _executemany):
        if statement.lstrip().split(None, 1)[0].upper() in {"INSERT", "UPDATE", "DELETE"}:
            writes.append(statement.split("(", 1)[0][:80])

    event.listen(engine, "before_cursor_execute", record_writes)
    try:
        response = _me(client, household)
    finally:
        event.remove(engine, "before_cursor_execute", record_writes)

    assert response.status_code == 200
    assert response.json()["head_change_pending"] is None
    assert writes == []
    db = _db(client)
    try:
        assert db.get(HeadChangeRequest, request_id).status == "pending"
    finally:
        db.close()


def test_a_completed_or_undone_request_is_not_reported_as_pending(client):
    household = _household(client, suffix="6")
    started = _start(client, household)
    request_id = uuid.UUID(started.json()["request"]["request_id"])
    db = _db(client)
    for status in ("completed", "undone", "cancelled", "expired"):
        db.get(HeadChangeRequest, request_id).status = status
        db.commit()
        assert _me(client, household).json()["head_change_pending"] is None
    db.close()


def test_me_flags_schema_defaults_to_empty():
    from app.services.auth.schemas import MeResponse

    assert MeResponse.model_fields["flags"].get_default(call_default_factory=True) == {}


def test_me_flags_empty_when_settings_reader_fails(client, monkeypatch):
    from app.api import auth

    token, _ = _signup(client, "+919000000098")

    def failed_reader(*args, **kwargs):
        raise auth.FlagReadError("settings unavailable")

    monkeypatch.setattr(auth, "flag_enabled", failed_reader)
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    assert response.json()["flags"] == {}


def test_me_flags_reads_the_real_settings_reader_and_account_allow_list(client):
    from app.config import settings
    from app.models.app_settings import FeatureFlag
    from app.services.settings import clear_settings_cache

    allowed_token, allowed_id = _signup(client, "+919000000080")
    other_token, _ = _signup(client, "+919000000081")
    headers = {"Authorization": f"Bearer {allowed_token}"}
    assert client.get("/auth/me", headers=headers).json()["flags"] == {"mfcentral": False, "vault_forwarding": False, "gold": False, "real_estate": False}
    db = _db(client)
    try:
        db.add(FeatureFlag(
            key="mfcentral", environment=settings.environment,
            on=False, allow_list=[allowed_id], approved_by="test-approver",
        ))
        db.add(FeatureFlag(
            key="vault_forwarding", environment=settings.environment,
            on=True, allow_list=[], approved_by="test-approver",
        ))
        db.commit()
        clear_settings_cache()
        for token, expected in ((allowed_token, True), (other_token, False)):
            response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert response.status_code == 200, response.text
            # vault_forwarding is on for everyone in this environment, so both accounts see it.
            assert response.json()["flags"] == {"mfcentral": expected, "vault_forwarding": True, "gold": False, "real_estate": False}
    finally:
        db.close()
        clear_settings_cache()


def test_me_flags_has_mfcentral_false_by_default(client, monkeypatch):
    from unittest.mock import Mock
    from app.api import auth

    reader = Mock(return_value=False)
    monkeypatch.setattr(auth, "flag_enabled", reader, raising=False)
    token, user_id = _signup(client, "+919000000099")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    assert response.json()["flags"] == {"mfcentral": False, "vault_forwarding": False, "gold": False, "real_estate": False}
    assert [call.args[1] for call in reader.call_args_list] == ["mfcentral", "vault_forwarding", "gold", "real_estate"]
    assert all(call.kwargs == {"account_id": uuid.UUID(user_id)} for call in reader.call_args_list)


def test_me_flags_true_for_an_allow_listed_account_only(client, monkeypatch):
    from app.api import auth

    allowed_token, allowed_id = _signup(client, "+919000000090")
    other_token, _ = _signup(client, "+919000000089")

    def reader(db, key, *, account_id=None):
        assert key in {"mfcentral", "vault_forwarding", "gold", "real_estate"}
        return key == "mfcentral" and account_id == uuid.UUID(allowed_id)

    monkeypatch.setattr(auth, "flag_enabled", reader, raising=False)
    for token, enabled in ((allowed_token, True), (other_token, False)):
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200, response.text
        assert response.json()["flags"] == {"mfcentral": enabled, "vault_forwarding": False, "gold": False, "real_estate": False}


def test_me_flags_never_lists_other_flags(client, monkeypatch):
    from unittest.mock import Mock
    from app.api import auth

    reader = Mock(return_value=True)
    monkeypatch.setattr(auth, "flag_enabled", reader, raising=False)
    token, _ = _signup(client, "+919000000088")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    # Only the allow-listed flags the customer app reads, never every flag.
    assert set(response.json()["flags"]) == {"mfcentral", "vault_forwarding", "gold", "real_estate"}
    assert reader.call_count == 4


def test_me_does_not_hide_database_or_programming_errors(client, monkeypatch):
    import pytest
    from sqlalchemy.exc import OperationalError
    from app.api import auth

    token, _ = _signup(client, "+919000000079")
    for error in (OperationalError("SELECT flags", {}, Exception("database unavailable")), RuntimeError("unexpected bug")):
        def failed_reader(*args, **kwargs):
            raise error
        monkeypatch.setattr(auth, "flag_enabled", failed_reader)
        with pytest.raises(type(error)):
            client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_me_flags_reports_vault_forwarding_per_account(client, monkeypatch):
    # VaultScreen shows the forwarding section only when /auth/me says vault_forwarding is on.
    from app.api import auth

    allowed_token, allowed_id = _signup(client, "+919000000077")
    other_token, _ = _signup(client, "+919000000076")

    def reader(db, key, *, account_id=None):
        return key == "vault_forwarding" and account_id == uuid.UUID(allowed_id)

    monkeypatch.setattr(auth, "flag_enabled", reader, raising=False)
    for token, enabled in ((allowed_token, True), (other_token, False)):
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200, response.text
        assert response.json()["flags"]["vault_forwarding"] is enabled
