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
    return sip.sip_streams(rows, max(t.date for t in rows) + timedelta(days=60))  # every due date is over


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


# --- Cases from the first whole-build review, 24 Dec 2026 ---

def monthly(day, months, year=2026):
    return [date(year, m, day) for m in months]


def shown(rows, as_of):
    """(amount, last payment, payments a month, stopped) of every SIP, as of a statement date."""
    found = sip.sip_streams([t for t in rows if t.date <= as_of], as_of)
    return sorted((str(s.amount), s.last_date, s.per_month, sip.is_stopped(s, Decimal("10"), as_of)) for s in found)


def test_a_new_sip_never_hides_the_running_one():
    rows = payments(monthly(5, range(1, 13))) + payments([date(2026, 12, 20)], "2000")
    both = [("2000", date(2026, 12, 20), 1, False), ("5000", date(2026, 12, 5), 1, False)]
    for day in (20, 23, 31):
        assert shown(rows, date(2026, 12, day)) == both
    assert shown(rows, date(2027, 1, 4)) == both


def test_a_new_sip_just_before_the_other_ones_debit_is_a_second_sip():
    rows = payments(monthly(5, range(1, 13))) + payments([date(2027, 1, 3)], "2000")
    assert len(shown(rows, date(2027, 1, 4))) == 2


def test_two_brand_new_sips_are_two():
    rows = payments([date(2026, 12, 5)]) + payments([date(2026, 12, 20)], "3000")
    assert [r[0] for r in shown(rows, date(2026, 12, 23))] == ["3000", "5000"]


def test_step_up_is_one_sip_from_its_first_day():
    rows = payments(monthly(5, range(1, 4))) + payments(monthly(5, range(4, 13)), "7500")
    for as_of in (date(2026, 4, 5), date(2026, 4, 8), date(2026, 12, 20)):
        [(amount, *_)] = shown(rows, as_of)
        assert amount == "7500"


def test_another_amount_started_well_before_the_debit_day_is_a_second_sip():
    """Nobody can tell a replaced SIP from a paused one beside a new one: both stay until three are missed."""
    rows = payments(monthly(5, range(1, 4))) + payments(monthly(20, range(3, 13)), "7500")
    assert [(r[0], r[3]) for r in shown(rows, date(2026, 6, 11))] == [("5000", False), ("7500", False)]
    assert [(r[0], r[3]) for r in shown(rows, date(2026, 6, 12))] == [("5000", True), ("7500", False)]


def test_two_sips_stepped_up_together_each_follow_their_own():
    rows = payments(monthly(5, range(1, 4))) + payments(monthly(10, range(1, 4)), "3000")
    rows += payments(monthly(5, range(4, 13)), "5500") + payments(monthly(10, range(4, 13)), "3300")
    assert shown(rows, date(2026, 12, 20)) == [
        ("3300", date(2026, 12, 10), 1, False), ("5500", date(2026, 12, 5), 1, False)]


def test_first_instalment_at_registration_belongs_to_the_sip():
    rows = payments([date(2026, 1, 15)] + monthly(5, range(3, 13)))
    for as_of in (date(2026, 3, 5), date(2026, 3, 31), date(2026, 6, 20), date(2026, 12, 20)):
        [row] = shown(rows, as_of)
        assert row[3] is False
    rows = payments([date(2026, 1, 15)] + monthly(5, range(2, 13)))
    for as_of in (date(2026, 2, 5), date(2026, 2, 15), date(2026, 12, 20)):
        assert len(shown(rows, as_of)) == 1


def test_debit_day_moved_after_the_march_payment_is_one_sip():
    rows = payments(monthly(5, range(1, 4)) + monthly(20, range(4, 13)))
    for as_of in (date(2026, 4, 20), date(2026, 5, 31), date(2026, 12, 23)):
        assert len(shown(rows, as_of)) == 1


def test_late_payments_belong_to_the_sip_and_are_not_missed():
    rows = payments(monthly(5, range(1, 5)) + [date(2026, 5, 17)] + monthly(5, range(6, 13)))
    for as_of in (date(2026, 5, 20), date(2026, 6, 5), date(2026, 12, 23)):
        assert len(shown(rows, as_of)) == 1
    [stream] = sip.sip_streams(rows, date(2026, 12, 23))
    assert [d for d, _ in stream.paid] == sorted(t.date for t in rows) and stream.missed(date(2026, 12, 23)) == 0
    two_late = payments(monthly(5, range(1, 5)) + [date(2026, 5, 17), date(2026, 6, 17)] + monthly(5, range(7, 13)))
    assert len(shown(two_late, date(2026, 12, 23))) == 1


def test_an_equal_sip_that_ran_beside_the_other_is_not_swallowed():
    rows = payments(monthly(5, range(1, 13)) + monthly(20, range(4, 7)))
    assert [(r[1], r[3]) for r in shown(rows, date(2026, 12, 23))] == [
        (date(2026, 6, 20), True), (date(2026, 12, 5), False)]


def test_quarterly_step_up_is_one_sip():
    rows = payments([date(2025, m, 5) for m in (4, 7, 10)] + [date(2026, 1, 5)])
    rows += payments([date(2026, m, 5) for m in (4, 7, 10)], "5500")
    for as_of in (date(2026, 4, 5), date(2026, 5, 31), date(2026, 12, 23)):
        assert [r[0] for r in shown(rows, as_of)] == ["5500"]


@pytest.mark.parametrize("days", [(5, 8), (1, 7), (1, 8, 15), (3, 4, 5, 6)])
def test_equal_twins_a_few_days_apart_are_not_a_weekly_sip(days):
    rows = payments([date(2026, m, d) for m in range(1, 12) for d in days])
    for as_of in (date(2026, 11, 30), date(2026, 12, 23)):
        assert [(r[1].day, r[2], r[3]) for r in shown(rows, as_of)] == [(d, 1, False) for d in days]


def test_weekly_sip_with_one_skipped_week_stays_weekly():
    days = [date(2026, 7, 6) + timedelta(days=7 * n) for n in range(12) if n != 5]
    [stream] = sip.sip_streams(payments(days, "1000"), days[-1])
    assert stream.frequent


def test_new_weekly_sip_counts_every_payment_so_far():
    rows = payments([date(2026, 12, d) for d in (1, 8, 15, 22)])
    assert len(shown(rows, date(2026, 12, 23))) == 4


# --- Cases from the second review, 24 Dec 2026 ---

def test_a_young_quarterly_sip_is_not_hidden_by_a_new_monthly_one():
    rows = payments([date(2026, 7, 5), date(2026, 10, 5)]) + payments([date(2026, 10, 20), date(2026, 11, 20)], "2000")
    for as_of in (date(2026, 11, 15), date(2026, 12, 15), date(2026, 12, 31)):
        assert [(r[0], r[3]) for r in shown(rows, as_of)] == [("2000", False), ("5000", False)]


def test_a_paused_sip_is_not_hidden_by_one_that_started_before_the_pause():
    rows = payments(monthly(5, (1, 2, 3, 6, 7))) + payments(monthly(20, range(3, 8)), "2000")
    for as_of in (date(2026, 4, 12), date(2026, 5, 25), date(2026, 7, 21)):
        assert [(r[0], r[3]) for r in shown(rows, as_of)] == [("2000", False), ("5000", False)]


@pytest.mark.parametrize("late,day", [((4, 8), 17), ((3, 6, 9), 14)])
def test_late_payments_in_different_months_belong_to_the_sip(late, day):
    rows = payments([date(2026, m, day if m in late else 5) for m in range(1, 13)])
    [stream] = sip.sip_streams(rows, date(2026, 12, 23))
    assert len(stream.paid) == 12
    for m in range(1, 13):
        assert len(shown(rows, date(2026, m, 28))) == 1


def test_a_far_away_month_is_answered_at_once():
    import time
    db = _session()
    f = sip_folio(db, [date(2026, 8, 5)], date(2026, 10, 20))
    start = time.perf_counter()
    [row] = sip.compute_sips_for_month(db, [f.household_member_id], 9999, 12)
    assert (row.date, row.expected) == (date(9999, 12, 5), True)
    assert time.perf_counter() - start < 0.3
