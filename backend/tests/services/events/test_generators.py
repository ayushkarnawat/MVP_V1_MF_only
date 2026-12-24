import asyncio
import inspect
import uuid
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.models.enums import AssetType, DisclosureBatchStatus, ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote, JournalNoteLink, PortfolioEvent
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeFundManager, SchemeHolding
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.events import generators as g
from app.services.events.registry import EventContext, PriorWindow

NOW = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)
D = Decimal


@pytest.fixture
def portfolio(db_session):
    user = User(phone_number="+919000009104", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Rahul", created_at=NOW)
    db_session.add(member)
    db_session.flush()
    imp = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                 statement_from_date=date(2025, 1, 1), statement_to_date=date(2026, 12, 1),
                 uploaded_at=NOW, confirmed_at=NOW)
    db_session.add(imp)
    db_session.flush()
    return SimpleNamespace(user=user, member=member, imp=imp,
        ctx=EventContext(user.id, member.id, imp.id, NOW, PriorWindow(date(2025, 1, 1), date(2026, 9, 30))))


def fund(db, p, name="Alpha Flexi Cap"):
    scheme = Scheme(name=name, amc_name="Invented AMC", sebi_category="Equity Scheme - Flexi Cap Fund")
    db.add(scheme)
    db.flush()
    folio = Folio(household_member_id=p.member.id, scheme_id=scheme.id, folio_number=str(uuid.uuid4()))
    db.add(folio)
    db.flush()
    return scheme, folio


def txn(db, p, folio, on, amount="1000", units="10", kind=TransactionType.PURCHASE, occurrence=1):
    row = Transaction(folio_id=folio.id, import_id=p.imp.id, date=on, type=kind,
                      amount=D(amount), units=D(units), nav=D("100"), occurrence=occurrence)
    db.add(row)
    db.flush()
    db.add(TransactionImport(transaction_id=row.id, transaction_date=on, import_id=p.imp.id))
    db.flush()
    return row


def nav(db, scheme, on, value="100"):
    db.add(NavHistory(scheme_id=scheme.id, date=on, nav=D(value)))
    db.flush()


def disclosure(db, scheme, on, stocks, status=DisclosureBatchStatus.WRITTEN):
    batch = DisclosureBatch(scheme_id=scheme.id, amc_name="Invented AMC", as_of_date=on, status=status)
    db.add(batch)
    db.flush()
    for isin, name, weight in stocks:
        db.add(SchemeHolding(batch_id=batch.id, isin=isin, instrument_name=name,
                            asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=D(weight), market_value=D("100")))
    db.flush()
    return batch


def events(db, p, kind, *, nightly=False):
    ctx = replace(p.ctx, import_id=None) if nightly else p.ctx
    result = g.GENERATORS[kind](db, ctx)
    return asyncio.run(result) if inspect.isawaitable(result) else result


def test_new_fund_known_answer_and_import_only(db_session, portfolio):
    p = portfolio
    scheme, folio = fund(db_session, p, "Iota Balanced Advantage")
    txn(db_session, p, folio, date(2026, 11, 12))
    e, = events(db_session, p, "new_fund")
    assert (e.subject, e.occurred_on) == (str(scheme.id), date(2026, 11, 12))
    assert g.facts_text(e, {}) == "Iota Balanced Advantage appeared in Rahul's 12 Nov statement."
    assert events(db_session, p, "new_fund", nightly=True) == []


def test_fund_sold_out_requires_all_folios_empty(db_session, portfolio):
    p = portfolio
    scheme, a = fund(db_session, p)
    b = Folio(household_member_id=p.member.id, scheme_id=scheme.id, folio_number="invented-two")
    db_session.add(b)
    db_session.flush()
    for f in (a, b):
        txn(db_session, p, f, date(2026, 1, 1))
    txn(db_session, p, a, date(2026, 10, 1), units="10", kind=TransactionType.REDEMPTION)
    assert events(db_session, p, "fund_sold_out") == []
    txn(db_session, p, b, date(2026, 11, 1), units="10", kind=TransactionType.REDEMPTION)
    e, = events(db_session, p, "fund_sold_out")
    assert e.occurred_on == date(2026, 11, 1)
    assert g.facts_text(e, {}) == "Alpha Flexi Cap was fully sold on 1 Nov 2026."


def move_clock(db, p, now, statement_to):
    p.ctx = replace(p.ctx, now=datetime(now.year, now.month, now.day, 6, tzinfo=timezone.utc))
    p.imp.statement_to_date = statement_to
    p.imp.confirmed_at = min(p.imp.confirmed_at.replace(tzinfo=timezone.utc), p.ctx.now)  # an import from the future is not seen
    db.flush()


def third_month_over(db, p):
    """An SIP last paid in September has now missed October, November and December."""
    move_clock(db, p, date(2027, 1, 2), date(2027, 1, 1))


def seed_sips(db, p, *, parallel=False, gap=False):
    _, f = fund(db, p, "Echo ELSS")
    for month in (7, 8, 9):
        txn(db, p, f, date(2026, month, 5), kind=TransactionType.PURCHASE_SIP)
        if parallel:
            txn(db, p, f, date(2026, month, 10), amount="2000", kind=TransactionType.PURCHASE_SIP)
    txn(db, p, f, date(2026, 11 if gap else 10, 5), amount="3000", kind=TransactionType.PURCHASE_SIP)
    return f


def test_sip_started_known_answer(db_session, portfolio):
    _, f = fund(db_session, portfolio, "Echo ELSS")
    txn(db_session, portfolio, f, date(2026, 7, 5), kind=TransactionType.PURCHASE_SIP)
    e, = events(db_session, portfolio, "sip_started")
    assert e.facts["amount"] == "1000.0"
    assert g.facts_text(e, {}) == "Echo ELSS: an SIP of ₹1000.0 started on 5 Jul 2026."


def test_sip_changed_single_replacement(db_session, portfolio):
    seed_sips(db_session, portfolio)
    changed, = events(db_session, portfolio, "sip_changed")
    assert changed.occurred_on == date(2026, 10, 5)
    assert (changed.facts["previous_amount"], changed.facts["amount"]) == ("1000.0", "3000.0")
    assert g.facts_text(changed, {}) == "Echo ELSS: SIP amount changed from ₹1000.0 to ₹3000.0 in October."
    assert len(events(db_session, portfolio, "sip_started")) == 1
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []


def test_sip_parallel_emits_separate_started_and_stopped(db_session, portfolio):
    third_month_over(db_session, portfolio)
    seed_sips(db_session, portfolio, parallel=True)
    assert events(db_session, portfolio, "sip_changed") == []
    assert len(events(db_session, portfolio, "sip_started")) == 3
    assert len(events(db_session, portfolio, "sip_stopped", nightly=True)) == 2


def test_sip_longer_gap_emits_separate_started_and_stopped(db_session, portfolio):
    third_month_over(db_session, portfolio)
    seed_sips(db_session, portfolio, gap=True)
    assert events(db_session, portfolio, "sip_changed") == []
    assert len(events(db_session, portfolio, "sip_started")) == 2
    stopped, = events(db_session, portfolio, "sip_stopped", nightly=True)
    assert g.facts_text(stopped, {}) == "Echo ELSS: no SIP instalment in October or November."


def test_sip_stopped_three_missed_and_not_two(db_session, portfolio):
    _, f = fund(db_session, portfolio, "Echo ELSS")
    txn(db_session, portfolio, f, date(2026, 9, 5), kind=TransactionType.PURCHASE_SIP)
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []
    third_month_over(db_session, portfolio)
    e, = events(db_session, portfolio, "sip_stopped", nightly=True)
    assert e.occurred_on == date(2026, 11, 30)
    assert g.facts_text(e, {}) == "Echo ELSS: no SIP instalment in October or November."


@pytest.mark.parametrize("last, quiet, stopped", [
    (date(2026, 8, 5), date(2026, 11, 30), date(2026, 12, 1)),   # three whole months first
    (date(2026, 8, 28), date(2026, 12, 4), date(2026, 12, 5)),   # never ahead of the SIP card
])
def test_journal_waits_for_three_whole_months_and_the_card(db_session, portfolio, last, quiet, stopped):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, last, kind=TransactionType.PURCHASE_SIP)
    move_clock(db_session, portfolio, quiet, quiet)
    assert len(events(db_session, portfolio, "sip_started")) == 1  # the SIP is seen, it is just not stopped yet
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []
    move_clock(db_session, portfolio, stopped, stopped)
    assert len(events(db_session, portfolio, "sip_stopped", nightly=True)) == 1


def test_quarterly_running_writes_no_card(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    for on in (date(2025, 10, 5), date(2026, 1, 5), date(2026, 4, 5), date(2026, 7, 5), date(2026, 10, 5)):
        txn(db_session, portfolio, f, on, kind=TransactionType.PURCHASE_SIP)
    third_month_over(db_session, portfolio)
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []
    assert len(events(db_session, portfolio, "sip_started")) == 1


def test_months_never_uploaded_write_no_card(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 5, 5), kind=TransactionType.PURCHASE_SIP)
    assert len(events(db_session, portfolio, "sip_stopped", nightly=True)) == 1
    f.units_check = "differs"
    db_session.flush()
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []


def test_newer_statement_without_a_payment_gets_its_card(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 5, 5), kind=TransactionType.PURCHASE_SIP)
    portfolio.imp.statement_to_date = date(2026, 5, 31)
    f.last_seen_as_of = date(2026, 12, 1)
    db_session.flush()
    assert len(events(db_session, portfolio, "sip_stopped", nightly=True)) == 1


def test_statement_date_in_the_future_never_counts(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 10, 5), kind=TransactionType.PURCHASE_SIP)
    f.last_seen_as_of = date(2027, 6, 30)
    db_session.flush()
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []


def test_sip_card_keeps_one_identity_on_every_run(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 5, 5), kind=TransactionType.PURCHASE_SIP)
    first, = events(db_session, portfolio, "sip_stopped", nightly=True)
    third_month_over(db_session, portfolio)
    second, = events(db_session, portfolio, "sip_stopped", nightly=True)
    assert first.dedupe_key == second.dedupe_key


def test_statement_imported_timeline_known_answer(db_session, portfolio):
    e, = events(db_session, portfolio, "statement_imported")
    assert e.subject == str(portfolio.imp.id)
    assert g.facts_text(e, {}) == "Rahul's statement through 1 Dec 2026 was imported."
    assert events(db_session, portfolio, "statement_imported", nightly=True) == []


def pair_data(db, p, old="38", current="52"):
    p.ctx = replace(p.ctx, now=datetime(2026, 11, 15, tzinfo=timezone.utc))
    p.imp.confirmed_at = p.ctx.now
    db.flush()
    for name, isin in (("Alpha Flexi Cap", "INE000A01010"), ("Beacon Large Cap", "INE000B01010")):
        s, f = fund(db, p, name)
        txn(db, p, f, date(2025, 1, 1))
        for on, weight in ((date(2026, 7, 31), old), (date(2026, 10, 31), current)):
            nav(db, s, on)
            disclosure(db, s, on, [("INE000X01010", "Shared Bank", weight), (isin, name, str(100-D(weight)))])


def test_overlap_rising_known_answer(db_session, portfolio):
    pair_data(db_session, portfolio)
    e, = events(db_session, portfolio, "overlap_rising", nightly=True)
    assert (e.facts["previous_pct"], e.facts["pct"]) == ("38.0", "52.0")
    assert g.facts_text(e, {}) == "Alpha Flexi Cap and Beacon Large Cap now share 52% of their holdings, up from 38% in July."


def test_overlap_below_threshold_none(db_session, portfolio):
    pair_data(db_session, portfolio, "45", "49")
    assert events(db_session, portfolio, "overlap_rising", nightly=True) == []


def test_historical_data_missing_emits_no_comparisons(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    nav(db_session, s, date(2026, 11, 30))
    disclosure(db_session, s, date(2026, 11, 30), [("INE000X01010", "Shared Bank", "100")])
    for kind in ("overlap_rising", "stock_exposure", "fund_under_small", "xray_big_change", "manager_changed", "big_market_day"):
        assert events(db_session, portfolio, kind, nightly=True) == [], kind


def test_xray_big_change_known_answer(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for on, stocks in ((date(2026, 10, 31), [("INE000A01010", "Old Stock", "100")]),
                       (date(2026, 11, 30), [("INE000B01010", "New Stock", "100")])):
        nav(db_session, s, on)
        disclosure(db_session, s, on, stocks)
    e, = events(db_session, portfolio, "xray_big_change", nightly=True)
    assert (e.facts["new"], e.facts["exited"]) == ("1", "1")
    assert g.facts_text(e, {}) == "Alpha Flexi Cap added 1 stock and exited 1."


def test_stock_exposure_crosses_line_known_answer(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for on, weight in ((date(2026, 10, 31), "4"), (date(2026, 11, 30), "6.1")):
        nav(db_session, s, on)
        disclosure(db_session, s, on, [("INE000X01010", "Shared Bank", weight),
                                      ("INE000A01010", "Other Stock", str(100-D(weight)))])
    e, = events(db_session, portfolio, "stock_exposure", nightly=True)
    assert g.facts_text(e, {}) == "Shared Bank is now 6.1% of your money across funds."
    assert e.facts["previous_pct"] == "4.0"


def test_fund_under_small_crossing_known_answer(db_session, portfolio):
    a, fa = fund(db_session, portfolio, "Zeta Liquid")
    b, fb = fund(db_session, portfolio, "Beacon Large Cap")
    txn(db_session, portfolio, fa, date(2025, 1, 1), units="3")
    txn(db_session, portfolio, fb, date(2025, 1, 1), units="97")
    for on, price in ((date(2026, 11, 27), "100"), (date(2026, 11, 30), "42.6")):
        nav(db_session, a, on, price)
        nav(db_session, b, on)
    e, = events(db_session, portfolio, "fund_under_small", nightly=True)
    assert g.facts_text(e, {}) == "Zeta Liquid is now 1.3% of your portfolio."


def test_manager_changed_from_reference_periods(db_session, portfolio):
    s, f = fund(db_session, portfolio, "Crest Mid Cap")
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for name, period, since in (("Asha Invented", date(2026, 10, 31), date(2025, 1, 1)),
                                ("Riya Invented", date(2026, 11, 30), date(2026, 11, 1))):
        db_session.add(SchemeFundManager(scheme_id=s.id, manager_name=name, reference_period=period,
                                         managing_since=since, match_method="EXACT"))
    db_session.flush()
    e, = events(db_session, portfolio, "manager_changed", nightly=True)
    assert g.facts_text(e, {}) == "Crest Mid Cap has a new fund manager from 1 Nov 2026."


def test_scheme_changed_seam_known_answer(db_session, portfolio, monkeypatch):
    s, f = fund(db_session, portfolio, "Kappa Index")
    txn(db_session, portfolio, f, date(2025, 1, 1))
    assert g.scheme_changes(db_session, date(2026, 1, 1)) == []
    monkeypatch.setattr(g, "scheme_changes", lambda db, since: [g.SchemeChange(s.id, date(2026, 11, 1), "Kappa Index merged into Lambda Index.")])
    e, = events(db_session, portfolio, "scheme_changed", nightly=True)
    assert g.facts_text(e, {}) == "Kappa Index merged into Lambda Index."


def test_big_market_day_ignores_cash_flows_known_answer(db_session, portfolio):
    from datetime import timedelta
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for i in range(26):
        on = date(2026, 11, 1)+timedelta(days=i)
        if on.weekday() < 5 and on < date(2026, 11, 26):
            nav(db_session, s, on)
    for on, price in ((date(2026, 11, 26), "100"), (date(2026, 11, 27), "101"),
                      (date(2026, 11, 30), "97.768")):
        nav(db_session, s, on, price)
    txn(db_session, portfolio, f, date(2026, 11, 30), units="1000", amount="97768")
    e, = events(db_session, portfolio, "big_market_day", nightly=True)
    assert e.facts["pct"] == "-3.2"
    assert g.facts_text(e, {}) == "Your portfolio moved −3.2% on 30 Nov, the largest move this year."


def test_long_silence_known_answer_then_note_suppresses(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 10, 1))
    e, = events(db_session, portfolio, "long_silence", nightly=True)
    assert g.facts_text(e, {}) == "No notes on Alpha Flexi Cap since you bought it 14 months ago."
    note = JournalNote(user_id=portfolio.user.id, type="fund_note", title="Review", body_json={},
                       body_text="Reviewed", note_date=date(2026, 11, 1), created_at=NOW, updated_at=NOW)
    db_session.add(note)
    db_session.flush()
    db_session.add(JournalNoteLink(note_id=note.id, kind="scheme", target_id=str(s.id)))
    db_session.flush()
    assert events(db_session, portfolio, "long_silence", nightly=True) == []


def test_dedupe_key_stable_across_runs(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 11, 1))
    first, = events(db_session, portfolio, "new_fund")
    second, = events(db_session, portfolio, "new_fund")
    assert first.dedupe_key == second.dedupe_key
    assert first.dedupe_key == f"new_fund:{portfolio.member.id}:{f.scheme_id}:2026-11-01"


def test_registry_installs_fourteen_generators_and_real_import_kinds():
    from app.services.events import registry
    assert len(g.GENERATORS) == 14
    assert all(registry.GENERATORS[k] is fn for k, fn in g.GENERATORS.items())
    assert g.REAL_IMPORT_KINDS == ("new_fund", "sip_stopped", "fund_sold_out")


def test_facts_text_has_no_advice_words(db_session, portfolio):
    pair_data(db_session, portfolio)
    texts = [g.facts_text(e, {}) for kind in g.GENERATORS for e in events(db_session, portfolio, kind, nightly=kind not in {"new_fund", "fund_sold_out", "sip_started", "sip_changed", "statement_imported"})]
    assert texts
    for text in texts:
        assert not ({"should", "consider", "switch", "recommend", "buy"} & set(text.lower().split()))


def test_sip_continuing_parallel_series_prevents_changed(db_session, portfolio):
    third_month_over(db_session, portfolio)
    f = seed_sips(db_session, portfolio)
    for month in (7, 8, 9, 10, 11):
        txn(db_session, portfolio, f, date(2026, month, 10), amount="2000", kind=TransactionType.PURCHASE_SIP)
    assert events(db_session, portfolio, "sip_changed") == []
    assert len(events(db_session, portfolio, "sip_started")) == 3
    assert len(events(db_session, portfolio, "sip_stopped", nightly=True)) == 1


def test_sip_two_starts_prevents_changed(db_session, portfolio):
    third_month_over(db_session, portfolio)
    f = seed_sips(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 10, 10), amount="4000", kind=TransactionType.PURCHASE_SIP)
    assert events(db_session, portfolio, "sip_changed") == []
    assert len(events(db_session, portfolio, "sip_started")) == 3
    assert len(events(db_session, portfolio, "sip_stopped", nightly=True)) == 1


def test_sip_same_amount_twins_prevent_changed(db_session, portfolio):
    third_month_over(db_session, portfolio)
    f = seed_sips(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 9, 10), kind=TransactionType.PURCHASE_SIP)
    assert events(db_session, portfolio, "sip_changed") == []
    stopped, = events(db_session, portfolio, "sip_stopped", nightly=True)
    assert stopped.facts["series_count"] == "2"


def test_sip_different_folios_never_pair(db_session, portfolio):
    s, a = fund(db_session, portfolio)
    b = Folio(household_member_id=portfolio.member.id, scheme_id=s.id, folio_number="invented-other")
    db_session.add(b)
    db_session.flush()
    txn(db_session, portfolio, a, date(2026, 9, 5), kind=TransactionType.PURCHASE_SIP)
    txn(db_session, portfolio, b, date(2026, 10, 5), amount="3000", kind=TransactionType.PURCHASE_SIP)
    assert events(db_session, portfolio, "sip_changed") == []


def test_sip_stamp_duty_does_not_change_event_identity(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2026, 9, 5), kind=TransactionType.PURCHASE_SIP)
    first, = events(db_session, portfolio, "sip_started")
    txn(db_session, portfolio, f, date(2026, 10, 5), amount="999.94", kind=TransactionType.PURCHASE_SIP)
    second, = events(db_session, portfolio, "sip_started")
    assert first.dedupe_key == second.dedupe_key
    assert events(db_session, portfolio, "sip_changed") == []


def test_overlap_without_aligned_current_batches_is_silent(db_session, portfolio):
    # Neither fund has a disclosure at the other's current date, and no old pair exists.
    for name, on in (("Alpha", date(2026, 10, 31)), ("Beacon", date(2026, 11, 30))):
        s, f = fund(db_session, portfolio, name)
        txn(db_session, portfolio, f, date(2025, 1, 1))
        disclosure(db_session, s, on, [("INE000X01010", "Shared Bank", "100")])
    assert events(db_session, portfolio, "overlap_rising", nightly=True) == []


def test_threshold_settings_are_effective_dated(db_session, portfolio):
    from app.models.app_settings import AppSetting
    pair_data(db_session, portfolio, "38", "48")
    db_session.add_all([
        AppSetting(key="journal.overlap_rise_pct", value="11", effective_from=date(2026, 11, 1), approved_by="invented"),
        AppSetting(key="journal.overlap_rise_pct", value="1", effective_from=date(2027, 1, 1), approved_by="invented"),
    ])
    db_session.flush()
    assert events(db_session, portfolio, "overlap_rising", nightly=True) == []


def test_stock_already_above_line_does_not_emit_again(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for on, weight in ((date(2026, 10, 31), "6"), (date(2026, 11, 30), "7")):
        nav(db_session, s, on)
        disclosure(db_session, s, on, [("INE000X01010", "Shared Bank", weight)])
    assert events(db_session, portfolio, "stock_exposure", nightly=True) == []


def test_manager_same_team_reordered_is_silent(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for period, names in ((date(2026, 10, 31), ("Riya", "Asha")), (date(2026, 11, 30), ("Asha", "Riya"))):
        for index, name in enumerate(names):
            db_session.add(SchemeFundManager(scheme_id=s.id, manager_name=name, reference_period=period,
                                             sequence_order=index, match_method="EXACT"))
    db_session.flush()
    assert events(db_session, portfolio, "manager_changed", nightly=True) == []


def test_other_account_cannot_generate_any_events(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    portfolio.ctx = replace(portfolio.ctx, user_id=uuid.uuid4())
    for kind in g.GENERATORS:
        assert events(db_session, portfolio, kind, nightly=kind not in {"new_fund", "fund_sold_out", "sip_started", "sip_changed", "statement_imported"}) == [], kind


def test_notes_for_other_member_do_not_suppress_silence(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 10, 1))
    other = HouseholdMember(user_id=portfolio.user.id, name="Priya", created_at=NOW)
    db_session.add(other)
    db_session.flush()
    note = JournalNote(user_id=portfolio.user.id, type="fund_note", title="Priya review", body_json={},
        body_text="Reviewed", note_date=date(2026, 11, 1), created_at=NOW, updated_at=NOW)
    db_session.add(note)
    db_session.flush()
    db_session.add_all([JournalNoteLink(note_id=note.id, kind="scheme", target_id=str(s.id)),
                        JournalNoteLink(note_id=note.id, kind="member", target_id=str(other.id))])
    db_session.flush()
    assert len(events(db_session, portfolio, "long_silence", nightly=True)) == 1


def test_xray_only_top_three_and_no_future_or_failed_batches(db_session, portfolio):
    for index in range(4):
        s, f = fund(db_session, portfolio, f"Fund {index}")
        txn(db_session, portfolio, f, date(2025, 1, 1), units=str(40-index*10))
        for on, isin in ((date(2026, 10, 31), "INE000A01010"), (date(2026, 11, 30), "INE000B01010")):
            nav(db_session, s, on)
            disclosure(db_session, s, on, [(isin, isin, "100")])
        disclosure(db_session, s, date(2026, 12, 1), [("INE000C01010", "Failed", "100")], DisclosureBatchStatus.FAILED)
        disclosure(db_session, s, date(2026, 12, 31), [("INE000D01010", "Future", "100")])
    result = events(db_session, portfolio, "xray_big_change", nightly=True)
    assert {e.facts["fund"] for e in result} == {"Fund 0", "Fund 1", "Fund 2"}
    assert all(e.occurred_on == date(2026, 11, 30) for e in result)


def test_stock_exposure_can_cross_from_valuation_with_same_disclosure(db_session, portfolio):
    for name, units, stock, prices in (
        ("Alpha", "1", "Shared Bank", ("100", "120")),
        ("Beacon", "19", "Other Stock", ("100", "100")),
    ):
        s, f = fund(db_session, portfolio, name)
        txn(db_session, portfolio, f, date(2025, 1, 1), units=units)
        disclosure(db_session, s, date(2026, 10, 31), [("INE000X01010" if name == "Alpha" else "INE000B01010", stock, "100")])
        for on, price in zip((date(2026, 11, 27), date(2026, 11, 30)), prices):
            nav(db_session, s, on, price)
    # 5.0% is at the line; raise it to 5.5% so the price move crosses it.
    from app.models.app_settings import AppSetting
    db_session.add(AppSetting(key="journal.stock_line_pct", value="5.5", effective_from=date(2026, 1, 1), approved_by="invented"))
    db_session.flush()
    e, = events(db_session, portfolio, "stock_exposure", nightly=True)
    assert (e.facts["previous_pct"], e.facts["pct"]) == ("5.0", "5.9")


def test_sip_stop_uses_coverage_for_its_folio(db_session, portfolio):
    p = portfolio
    _, old_folio = fund(db_session, p)
    txn(db_session, p, old_folio, date(2026, 9, 5), kind=TransactionType.PURCHASE_SIP)
    p.imp.statement_to_date = date(2026, 9, 30)
    db_session.flush()
    newer = Import(household_member_id=p.member.id, status=ImportStatus.CONFIRMED,
        uploaded_at=NOW, confirmed_at=NOW, statement_to_date=date(2026, 12, 1))
    db_session.add(newer)
    db_session.flush()
    assert events(db_session, p, "sip_stopped", nightly=True) == []


def test_xray_demerger_is_not_counted_as_new_or_exited_stock(db_session, portfolio):
    from app.models.app_settings import AppSetting
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for on, isin in ((date(2026, 10, 31), "INE000A01010"), (date(2026, 11, 30), "INE000B01010")):
        nav(db_session, s, on)
        disclosure(db_session, s, on, [(isin, isin, "100")])
    db_session.add(AppSetting(key="xray.corporate_actions", value=[{
        "kind": "demerger", "from_isin": "INE000A01010", "to_isins": ["INE000B01010"], "effective": "2026-11-01",
    }], effective_from=date(2026, 11, 1), approved_by="invented"))
    db_session.flush()
    assert events(db_session, portfolio, "xray_big_change", nightly=True) == []


def test_same_amount_sip_restart_after_gap_is_separate_episode(db_session, portfolio):
    _, f = fund(db_session, portfolio, "Echo ELSS")
    for month in (7, 8, 12):
        txn(db_session, portfolio, f, date(2026, month, 5), kind=TransactionType.PURCHASE_SIP)
    third_month_over(db_session, portfolio)
    assert events(db_session, portfolio, "sip_changed") == []
    started = events(db_session, portfolio, "sip_started")
    assert [e.occurred_on for e in started] == [date(2026, 7, 5), date(2026, 12, 5)]
    stopped, = events(db_session, portfolio, "sip_stopped", nightly=True)
    assert stopped.occurred_on == date(2026, 10, 31)
    assert g.facts_text(stopped, {}) == "Echo ELSS: no SIP instalment in September or October."


def test_two_skipped_months_are_the_same_sip(db_session, portfolio):
    _, f = fund(db_session, portfolio, "Echo ELSS")
    for month in (7, 8, 11):
        txn(db_session, portfolio, f, date(2026, month, 5), kind=TransactionType.PURCHASE_SIP)
    started, = events(db_session, portfolio, "sip_started")
    assert started.occurred_on == date(2026, 7, 5)
    assert events(db_session, portfolio, "sip_stopped", nightly=True) == []


def test_late_disclosure_keeps_crossing_with_newer_nav_dates(db_session, portfolio):
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    for on, weight in ((date(2026, 10, 31), "4"), (date(2026, 11, 30), "6")):
        nav(db_session, s, on)
        disclosure(db_session, s, on, [("INE000X01010", "Shared Bank", weight),
            ("INE000A01010", "Other Stock", str(100-D(weight)))])
    for on in (date(2026, 12, 1), date(2026, 12, 2)):
        nav(db_session, s, on)
    e, = events(db_session, portfolio, "stock_exposure", nightly=True)
    assert (e.occurred_on, e.facts["previous_pct"], e.facts["pct"]) == (date(2026, 11, 30), "4.0", "6.0")
