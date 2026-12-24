import asyncio
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest

from app.models.enums import TransactionType
from app.models.imports import Import
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.dashboard import sip
from app.services.dashboard.schemas import SipRow
from tests.services.dashboard.test_sip import (
    _folio, _household_member, _scheme, _session, _sip_txn, sip_folio,
)


def payments(days, amount="5000", units="10"):
    return [Transaction(date=day, amount=Decimal(amount), units=Decimal(units),
                        type=TransactionType.PURCHASE_SIP) for day in days]


def streams(rows):
    assert hasattr(sip, "sip_streams"), "due-date SIP tracking is missing"
    return sip.sip_streams(rows)


@pytest.mark.parametrize("last,statement,stopped", [
    (date(2026, 8, 5), date(2026, 11, 11), False),
    (date(2026, 8, 5), date(2026, 11, 12), True),
    (date(2026, 8, 15), date(2026, 11, 22), True),
    (date(2026, 8, 28), date(2026, 12, 4), False),
    (date(2026, 8, 28), date(2026, 12, 5), True),
])
def test_monthly_sip_stops_after_three_missed(last, statement, stopped):
    [stream] = streams(payments([last]))
    assert sip.is_stopped(stream, Decimal("10"), statement) is stopped
    assert sip.is_stopped(stream, Decimal("0"), last)


def test_two_skipped_payments_never_show_as_stopped():
    [stream] = streams(payments([date(2026, m, 5) for m in range(1, 7)]))
    for n in range(1, 92):
        assert not sip.is_stopped(stream, Decimal("10"), date(2026, 6, 5) + timedelta(days=n))


def test_three_skipped_then_paid_again_is_active_by_itself():
    [stream] = streams(payments([date(2026, m, 5) for m in (1, 2, 3, 4, 8)]))
    assert stream.every == 1
    assert not sip.is_stopped(stream, Decimal("10"), date(2026, 8, 20))


def test_quarterly_is_active_between_payments_and_stops_on_12_jan():
    [stream] = streams(payments([date(2025, 10, 5), date(2026, 1, 5), date(2026, 4, 5)]))
    assert stream.every == 3
    for n in range(282):
        assert not sip.is_stopped(stream, Decimal("10"), date(2026, 4, 5) + timedelta(days=n))
    assert sip.is_stopped(stream, Decimal("10"), date(2027, 1, 12))


def test_quarterly_with_two_payments_so_far_is_active_on_the_third_due_date():
    [stream] = streams(payments([date(2026, 1, 5), date(2026, 4, 5)]))
    assert stream.every == 1
    assert not sip.is_stopped(stream, Decimal("10"), date(2026, 7, 5))


def test_payment_six_days_late_is_not_missed():
    [stream] = streams(payments([date(2026, 7, 5), date(2026, 8, 11)]))
    assert stream.paid[-1][0] == date(2026, 8, 11)
    assert stream.missed(date(2026, 8, 12)) == 0


def test_statement_date_uses_last_seen_unless_units_differ():
    db = _session()
    f = sip_folio(db, [date(2026, 8, 5)], date(2026, 9, 1))
    f.last_seen_as_of = date(2026, 12, 20)
    db.commit()
    assert sip.compute_active_sips(db, [f.household_member_id], today=date(2026, 12, 23)) == []
    f.units_check = "differs"
    db.commit()
    [row] = sip.compute_active_sips(db, [f.household_member_id], today=date(2026, 12, 23))
    assert row.status == "active"


def test_missing_last_seen_falls_back_to_todays_rule():
    db = _session()
    m = _household_member(db)
    f = _folio(db, m, _scheme(db))
    _sip_txn(db, f, date(2026, 8, 5))
    assert sip.compute_active_sips(db, [m.id], today=date(2026, 11, 12)) == []


def test_deleting_the_newer_import_brings_back_the_older_date():
    db = _session()
    f = sip_folio(db, [date(2026, 8, 5)], date(2026, 9, 1))
    old = db.query(Import).one()
    newer = Import(household_member_id=f.household_member_id, status=old.status,
                   statement_to_date=date(2026, 12, 20), uploaded_at=old.uploaded_at)
    db.add(newer)
    db.flush()
    t = db.query(Transaction).filter_by(type=TransactionType.PURCHASE_SIP).one()
    db.add(TransactionImport(transaction_id=t.id, transaction_date=t.date, import_id=newer.id))
    db.commit()
    assert sip.compute_active_sips(db, [f.household_member_id], today=date(2026, 12, 23)) == []
    db.query(TransactionImport).filter_by(import_id=newer.id).delete()
    db.delete(newer)
    db.commit()
    assert len(sip.compute_active_sips(db, [f.household_member_id], today=date(2026, 12, 23))) == 1


def test_equal_sips_on_5th_and_20th_are_two():
    rows = payments([date(2026, m, d) for m in range(1, 13) for d in (5, 20)])
    result = streams(rows)
    assert sorted(s.last_date for s in result) == [date(2026, 12, 5), date(2026, 12, 20)]


def test_equal_sips_on_the_same_day_are_one_row_counted_twice():
    db = _session()
    f = sip_folio(db, [date(2026, m, 5) for m in (10, 11, 12) for _ in range(2)], date(2026, 12, 20))
    [row] = sip.compute_active_sips(db, [f.household_member_id], today=date(2026, 12, 23))
    assert row.series_count == 2
    assert row.missed == 0


def test_debits_on_2_and_31_march_are_one_sip():
    [stream] = streams(payments([date(2026, 1, 31), date(2026, 3, 2), date(2026, 3, 31)]))
    assert len(stream.paid) == 3
    assert stream.due(1) == date(2026, 4, 30)


def test_step_up_every_april_leaves_no_stopped_row():
    rows = payments([date(2025, m, 5) for m in range(1, 13)])
    rows += payments([date(2026, m, 5) for m in range(1, 4)])
    rows += payments([date(2026, m, 5) for m in range(4, 13)], "7500")
    [stream] = streams(rows)
    assert stream.amount == Decimal("7500") and len(stream.paid) == 24


def test_day_moved_from_5_to_20_is_one_sip():
    [stream] = streams(payments([date(2026, m, 5) for m in range(1, 5)] +
                              [date(2026, m, 20) for m in range(5, 13)]))
    assert len(stream.paid) == 12 and stream.last_date == date(2026, 12, 20)


def test_bounced_payments_do_not_count():
    rows = payments([date(2026, 8, 5), date(2026, 9, 5)])
    rows += [Transaction(date=date(2026, 9, 6), type=TransactionType.REVERSAL,
                         amount=Decimal("5000"), units=Decimal("-10"))]
    [stream] = streams(rows)
    assert stream.last_date == date(2026, 8, 5)
    assert stream.missed(date(2026, 11, 12)) == 3


def test_stamp_duty_paise_do_not_split_a_sip():
    [stream] = streams(payments([date(2026, 1, 5)], "5000") +
                       payments([date(2026, m, 5) for m in (2, 3)], "4999.75"))
    assert len(stream.paid) == 3 and stream.amount == Decimal("4999.75")


def test_month_rows_paid_covered_expected_and_before_the_start():
    db = _session()
    f = sip_folio(db, [date(2026, 8, 5)], date(2026, 10, 20))
    ids = [f.household_member_id]
    assert sip.compute_sips_for_month(db, ids, 2026, 7) == []
    [paid] = sip.compute_sips_for_month(db, ids, 2026, 8)
    assert paid.expected is False
    assert sip.compute_sips_for_month(db, ids, 2026, 9) == []
    [expected] = sip.compute_sips_for_month(db, ids, 2026, 12)
    assert (expected.date, expected.expected) == (date(2026, 12, 5), True)


def test_missed_count_and_date_in_insights():
    from app.services.analytics.investment_withdrawal import compute_investment_withdrawal

    db = _session()
    f = sip_folio(db, [date(2026, 5, 5), date(2026, 8, 5), date(2026, 11, 5)], date(2027, 5, 20))
    with patch("app.services.analytics.investment_withdrawal.compute_holdings", new=AsyncMock(return_value=[])):
        summary = asyncio.run(compute_investment_withdrawal(db, [f.household_member_id])).sip_summary
    assert (summary.missed_count, summary.missed_sip_date) == (2, date(2027, 2, 5))


def test_api_rows_do_not_contain_missed():
    row = SipRow(scheme_id="fund", scheme_name="Fund", household_member_id="member",
                 household_member_name="Self", sip_date=date(2026, 8, 5), sip_amount="5000.00",
                 next_due_date=date(2026, 9, 5), missed=2, first_missed=date(2026, 9, 5))
    assert row.missed == 2
    assert "missed" not in row.model_dump() and "first_missed" not in row.model_dump(mode="json")


@pytest.mark.parametrize("gap,stopped", [(30, False), (31, True)])
def test_frequent_sips_stop_after_thirty_days_and_never_project(gap, stopped):
    days = [date(2026, 7, 6) + timedelta(days=7 * n) for n in range(8)]
    [stream] = streams(payments(days, "1000"))
    assert stream.frequent and stream.per_month == 4
    assert sip.is_stopped(stream, Decimal("10"), days[-1] + timedelta(days=gap)) is stopped
    db = _session()
    f = sip_folio(db, days, date(2026, 8, 25), "1000")
    assert sip.compute_sips_for_month(db, [f.household_member_id], 2026, 9) == []
