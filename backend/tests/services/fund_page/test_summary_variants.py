import asyncio
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import event

from app.models.enums import SchemePlanType
from app.services.fund_page import summary
from app.services.fund_page.schemas import SummaryResponse
from app.services.fund_page.scope import ScopeContext
from tests.services.fund_page.factories import (
    TODAY, add_folio, add_purchase, add_scheme, add_user_household,
    fx_hold, make_session, put_section,
)


@pytest.fixture
def family():
    with make_session() as db:
        household = add_user_household(db)
        rows = []
        for key, plan, option in (
            ("variant-rp", SchemePlanType.REGULAR, "idcw_payout"),
            ("variant-dp", SchemePlanType.DIRECT, "idcw_payout"),
            ("variant-rg", SchemePlanType.REGULAR, "growth"),
            ("variant-dg", SchemePlanType.DIRECT, "growth"),
        ):
            scheme = add_scheme(db, key, "Equity", plan, key)
            scheme.family_key = "invented:variant"
            scheme.option_kind = option
            rows.append(scheme)
        db.flush()
        yield db, household, rows


def _not_held(family):
    db, household, rows = family
    ctx = ScopeContext([household.asha_id, household.dev_id], "combined", True)
    return summary._not_held_summary(db, rows[-1], ctx, TODAY).model_dump(mode="json")


def test_variants_lists_family_in_order(family):
    _, _, rows = family
    assert _not_held(family)["variants"] == [
        {"scheme_id": str(rows[i].id), "plan": plan, "option": option, "held": False}
        for i, plan, option in (
            (3, "direct", "growth"), (1, "direct", "idcw_payout"),
            (2, "regular", "growth"), (0, "regular", "idcw_payout"),
        )
    ]


def test_variants_held_flag_per_variant(family):
    db, household, rows = family
    foreign = add_user_household(db, key="foreign")
    for scheme, member in ((rows[3], household.asha_id), (rows[0], household.dev_id),
                           (rows[1], foreign.asha_id)):
        folio = add_folio(db, scheme, member, "SYN-VARIANT")
        add_purchase(db, folio, date(2025, 1, 1), Decimal("1"), Decimal("10"))
    statements = []
    def record(_conn, _cursor, statement, _parameters, _context, _many):
        statements.append(statement)
    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        variants = summary._scheme_variants(db, rows[3], household.user_id, held=True)
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)
    assert {row.scheme_id for row in variants if row.held} == {str(rows[3].id), str(rows[0].id)}
    assert len([sql for sql in statements if "transactions" in sql.lower()]) == 1
    assert not db.new and not db.dirty


def test_variants_none_when_no_family_key(family):
    db, _, rows = family
    rows[3].family_key = None
    rows[3].option_kind = None
    db.flush()
    assert _not_held(family)["variants"] == [
        {"scheme_id": str(rows[3].id), "plan": "direct", "option": "other", "held": False},
    ]


def test_variants_exclude_inactive(family):
    db, _, rows = family
    rows[0].is_active = False
    db.flush()
    assert {row["scheme_id"] for row in _not_held(family)["variants"]} == {
        str(row.id) for row in rows[1:]
    }


def test_not_held_variants_carry_no_member_names(family):
    db, household, rows = family
    folio = add_folio(db, rows[0], household.dev_id, "SYN-SIBLING")
    add_purchase(db, folio, date(2025, 1, 1), Decimal("1"), Decimal("10"))
    payload = _not_held(family)
    assert payload["held_by_other_members"] == []
    assert all(row["held"] is False for row in payload["variants"])
    assert all(set(row) == {"scheme_id", "plan", "option", "held"} for row in payload["variants"])
    assert "Dev Rao" not in json.dumps(payload)


def test_variants_same_option_uses_scheme_id_order(family):
    db, _, rows = family
    rows[1].option_kind = "bonus"
    rows[3].option_kind = "idcw_reinvest"
    db.flush()
    direct = [row["scheme_id"] for row in _not_held(family)["variants"] if row["plan"] == "direct"]
    assert direct == sorted([str(rows[1].id), str(rows[3].id)])


def test_variants_default_keeps_old_payload_valid(family):
    payload = _not_held(family)
    payload.pop("variants", None)
    assert SummaryResponse.model_validate(payload).variants == []


def test_variants_preserve_unknown_stored_plan(family):
    db, _, rows = family
    rows[3].plan_type = None
    db.flush()
    variant = next(row for row in _not_held(family)["variants"] if row["scheme_id"] == str(rows[3].id))
    assert variant["plan"] is None


def test_variants_not_held_summary_golden():
    with make_session() as db:
        household = add_user_household(db)
        scheme = add_scheme(db, "unheld", "Equity Scheme - Flexi Cap Fund", SchemePlanType.DIRECT, "UNHELD")
        from app.models.reference import NavHistory
        db.add(NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal("13")))
        db.flush()
        ctx = ScopeContext([household.asha_id, household.dev_id], "combined", True)
        payload = summary._not_held_summary(db, scheme, ctx, TODAY).model_dump(mode="json")
        golden = Path(__file__).parents[2] / "golden/fund_page/summary_not_held.json"
        assert payload == json.loads(golden.read_text(encoding="utf-8"))


@pytest.mark.parametrize("member_held", [True, False])
def test_variants_summary_uses_household_flags_only_when_held(family, monkeypatch, member_held):
    db, household, rows = family
    monkeypatch.setattr(summary, "warm_nav_history", AsyncMock())
    from app.services.dashboard import holdings
    monkeypatch.setattr(holdings, "today_ist", lambda: TODAY)
    for scheme, member in ((rows[3], household.asha_id), (rows[0], household.dev_id)):
        folio = add_folio(db, scheme, member, "SYN-HELD")
        add_purchase(db, folio, date(2025, 1, 1), Decimal("1"), Decimal("10"))
    member_id = household.asha_id if member_held else household.dev_id
    ctx = ScopeContext([member_id], str(member_id), False)
    payload = asyncio.run(summary.build_summary(db, rows[3], ctx, household.user_id, TODAY)).model_dump(mode="json")
    assert payload["held"] is member_held
    assert {row["scheme_id"] for row in payload["variants"] if row["held"]} == (
        {str(rows[3].id), str(rows[0].id)} if member_held else set()
    )


def test_variants_held_summary_golden(monkeypatch):
    monkeypatch.setattr(summary, "warm_nav_history", AsyncMock())
    with make_session() as db:
        household = add_user_household(db)
        hold = fx_hold(db, household)
        hold.scheme.family_key = "alpha:invented"
        hold.scheme.option_kind = "growth"
        for key, plan, option in (
            ("variant-dp", SchemePlanType.DIRECT, "idcw_payout"),
            ("variant-rg", SchemePlanType.REGULAR, "growth"),
            ("variant-rp", SchemePlanType.REGULAR, "idcw_payout"),
        ):
            sibling = add_scheme(db, key, "Equity", plan, key)
            sibling.family_key = hold.scheme.family_key
            sibling.option_kind = option
        put_section(db, household.user_id, "combined", "benchmark_funds",
                    {"comparison": {"funds": [{"scheme_id": str(hold.scheme.id), "fund_xirr": "0.123456"}]}},
                    computed_at=datetime(2026, 10, 23, tzinfo=timezone.utc))
        db.flush()
        ctx = ScopeContext([household.asha_id, household.dev_id], "combined", True)
        payload = asyncio.run(summary.build_summary(db, hold.scheme, ctx, household.user_id, TODAY)).model_dump(mode="json")
        golden = Path(__file__).parents[2] / "golden/fund_page/summary_held.json"
        assert payload == json.loads(golden.read_text(encoding="utf-8"))
