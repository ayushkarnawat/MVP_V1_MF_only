"""Manual factsheet freshness uses stored reference months, never network calls."""
from datetime import date

import pytest

from app.models.reference import SchemeFundManager
from app.services.analytics import amfi_factsheet_client as fc
from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
from tests.services.analytics.test_amfi_factsheet_client import _scheme

TODAY = date(2026, 10, 15)


def _listed(monkeypatch):
    monkeypatch.setattr(fc, "AMC_RESOLVERS", {
        "Manual AMC": ResolverEntry(ResolverKind.MANUAL, "Manual Company", layout="hdfc"),
    })


def _import(db, amc, period, name="Synthetic Fund"):
    scheme = _scheme(name, amc=amc)
    db.add(scheme); db.flush()
    db.add(SchemeFundManager(scheme_id=scheme.id, manager_name="Synthetic Manager",
                            reference_period=period, match_method="MANUAL"))
    db.flush()


def test_manual_house_imported_this_month_is_not_stale(db_session, monkeypatch):
    _listed(monkeypatch)
    # Old managers on one scheme must not hide a current import on another.
    _import(db_session, "Manual AMC", date(2026, 8, 1), "Older Fund")
    _import(db_session, "Manual AMC", date(2026, 10, 1), "Current Fund")
    assert fc.stale_manual_houses(db_session, TODAY) == []


@pytest.mark.parametrize("today,last,days", [
    (TODAY, date(2026, 9, 1), 14),
    (date(2027, 1, 1), date(2026, 12, 1), 0),
    (date(2026, 10, 31), date(2026, 9, 1), 30),
])
def test_manual_house_last_imported_last_month_is_stale(db_session, monkeypatch, today, last, days):
    _listed(monkeypatch)
    _import(db_session, "Manual AMC", date(2025, 1, 1), "Older Fund")
    _import(db_session, "Manual AMC", last, "Latest Fund")
    # A different AMC's current rows cannot make this AMC current.
    _import(db_session, "Other AMC", today.replace(day=1))
    row, = fc.stale_manual_houses(db_session, today)
    assert (row.amc, row.last_import, row.days_overdue) == ("Manual AMC", last, days)


def test_never_imported_house_is_stale_with_no_last_import(db_session, monkeypatch):
    _listed(monkeypatch)
    # Also catches the no-scheme case: the registry, not an inner join, drives the list.
    row, = fc.stale_manual_houses(db_session, TODAY)
    assert (row.amc, row.last_import, row.days_overdue) == ("Manual AMC", None, 14)


def test_automatic_and_layoutless_houses_are_not_checked(db_session, monkeypatch):
    monkeypatch.setattr(fc, "AMC_RESOLVERS", {
        "Automatic AMC": ResolverEntry(ResolverKind.STATIC_LINK, "Auto", layout="hdfc"),
        "API AMC": ResolverEntry(ResolverKind.JSON_API, "API", layout="hdfc"),
        "Layoutless AMC": ResolverEntry(ResolverKind.MANUAL, "No reader"),
        "Manual AMC": ResolverEntry(ResolverKind.MANUAL, "Manual", layout="hdfc"),
    })
    # A MANUAL-written row from --this-month-only does not change registry kind.
    _import(db_session, "Automatic AMC", date(2026, 8, 1))
    _import(db_session, "Layoutless AMC", date(2026, 8, 1))
    _import(db_session, "Manual AMC", date(2026, 10, 1))
    assert fc.stale_manual_houses(db_session, TODAY) == []


