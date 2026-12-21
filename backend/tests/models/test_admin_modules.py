import csv
import io
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from app.api.admin.csv import csv_response
from app.models.admin import AdminUser
from app.models.admin_modules import AdminNote, ContentVersion, EmailEvent, PrivacyRequest, SiteBanner
from app.models.notifications import NotificationDelivery
from app.models.user import User


NOW = datetime(2026, 11, 30, 3, 42, tzinfo=timezone.utc)
MODELS = (AdminNote, ContentVersion, PrivacyRequest, EmailEvent, SiteBanner)


@pytest.fixture
def records(db_session):
    owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner")
    account = User(phone_number="+919000000001", created_at=NOW)
    db_session.add_all([owner, account])
    db_session.flush()
    return owner, account


def make_row(model, owner, account, **changes):
    values = {
        AdminNote: dict(account_id=account.id, note="Support note", by_admin_id=owner.id, at=NOW),
        ContentVersion: dict(kind="consent", key="vault_storing", version=1, body={"text": "Invented consent"},
                             effective_from=date(2026, 11, 30), created_by=owner.id),
        PrivacyRequest: dict(account_id=account.id, account_label="Family 0001", kind="access", detail="Export requested",
                             received_at=NOW, due_at=NOW, record={"ticket": "SUP-1184"}),
        EmailEvent: dict(provider_id="invented-provider-id", delivery_id=None, kind="bounce", permanent=True, at=NOW),
        SiteBanner: dict(text="Service update", tone="info", starts_at=NOW, created_by=owner.id),
    }[model]
    return model(**(values | changes))


@pytest.mark.parametrize("model", MODELS)
def test_tables_roundtrip_uuid_and_defaults(db_session, records, model):
    row = make_row(model, *records)
    db_session.add(row)
    db_session.flush()
    assert isinstance(row.id, uuid.UUID)
    db_session.expire_all()
    saved = db_session.get(model, row.id)
    if model is ContentVersion:
        assert saved.status == "draft" and saved.needs_legal_ok is False
        assert saved.body == {"text": "Invented consent"}
        assert saved.approved_by is None and saved.published_at is None
    elif model is PrivacyRequest:
        assert saved.status == "open" and saved.closed_at is None
        assert saved.record == {"ticket": "SUP-1184"}
    elif model is SiteBanner:
        assert saved.ends_at is None and saved.ended_at is None


@pytest.mark.parametrize("model,changes", [
    (ContentVersion, {"kind": "unknown"}), (ContentVersion, {"status": "unknown"}),
    (PrivacyRequest, {"kind": "unknown"}), (PrivacyRequest, {"status": "unknown"}),
    (EmailEvent, {"kind": "unknown"}), (SiteBanner, {"tone": "unknown"}),
    (AdminNote, {"note": "x" * 2001}), (SiteBanner, {"text": "x" * 301}),
])
def test_database_rejects_invalid_values(db_session, records, model, changes):
    db_session.add(make_row(model, *records, **changes))
    with pytest.raises(IntegrityError):
        db_session.flush()


@pytest.mark.parametrize("model,field,values", [
    (ContentVersion, "kind", ("consent", "tutorial", "email_template", "registrar_steps")),
    (ContentVersion, "status", ("draft", "approved", "published", "retired")),
    (PrivacyRequest, "kind", ("access", "correction", "erasure", "consent_withdrawal", "grievance")),
    (PrivacyRequest, "status", ("open", "export_ready", "in_grace", "done", "rejected")),
    (EmailEvent, "kind", ("delivered", "bounce", "complaint")),
    (SiteBanner, "tone", ("info", "warn")),
])
def test_all_contract_choices_are_accepted(db_session, records, model, field, values):
    for index, value in enumerate(values):
        changes = {field: value}
        if model is ContentVersion:
            changes["version"] = index + 1
        row = make_row(model, *records, **changes)
        db_session.add(row)
        db_session.flush()


@pytest.mark.parametrize("model", (ContentVersion, EmailEvent))
def test_duplicate_content_and_feedback_rejected(db_session, records, model):
    db_session.add(make_row(model, *records))
    db_session.flush()
    db_session.add(make_row(model, *records))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_privacy_record_survives_account_deletion(db_session, records):
    row = make_row(PrivacyRequest, *records)
    db_session.add(row)
    db_session.flush()
    assert not PrivacyRequest.__table__.c.account_id.foreign_keys
    db_session.delete(records[1])
    db_session.flush()
    assert db_session.scalar(select(PrivacyRequest)).account_label == "Family 0001"


def test_references_and_length_boundaries(db_session, records):
    for model, field, size in ((AdminNote, "note", 2000), (SiteBanner, "text", 300)):
        db_session.add(make_row(model, *records, **{field: "x" * size}))
    db_session.flush()
    for model, field, target in (
        (AdminNote, "account_id", User), (AdminNote, "by_admin_id", AdminUser),
        (ContentVersion, "created_by", AdminUser), (ContentVersion, "approved_by", AdminUser),
        (EmailEvent, "delivery_id", NotificationDelivery), (SiteBanner, "created_by", AdminUser),
    ):
        assert next(iter(model.__table__.c[field].foreign_keys)).column.table is target.__table__
    assert {model.__tablename__ for model in MODELS} <= set(inspect(db_session.bind).get_table_names())


@pytest.mark.parametrize("value", ["=SUM(A1)", "+1", "-1", "@SUM(A1)", "\t=1", " \r+1"])
def test_csv_escapes_formula_cells(value):
    response = csv_response([{"a": value}], [("a", "A")], "x.csv")
    assert response.body.startswith(b"\xef\xbb\xbf")
    assert list(csv.reader(io.StringIO(response.body.decode("utf-8-sig")))) == [["A"], ["'" + value]]


def test_csv_preserves_order_unicode_decimal_and_quoting():
    response = csv_response([{"a": 'Invented, "name"\nNext', "b": Decimal("12.3400"), "c": None}],
                            [("c", "Empty"), ("b", "₹ value"), ("a", "Name")], "x.csv")
    assert list(csv.reader(io.StringIO(response.body.decode("utf-8-sig")))) == [
        ["Empty", "₹ value", "Name"], ["", "12.3400", 'Invented, "name"\nNext']]
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    assert "x.csv" in response.headers["content-disposition"]


def test_csv_empty_list_still_has_headers_and_safe_filename():
    response = csv_response([], [("a", "=Heading")], '₹\r\n".csv')
    assert response.body.decode("utf-8-sig") == "'=Heading\r\n"
    assert "\r" not in response.headers["content-disposition"]
    assert "\n" not in response.headers["content-disposition"]
