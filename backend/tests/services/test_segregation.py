from decimal import Decimal as D
from datetime import date, datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

import pytest

from app.models.enums import TransactionType as T, ImportStatus
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme, NavHistory
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.models.transaction import Transaction
from app.models.user import User, HouseholdMember
from app.services.dashboard.holdings import FifoState, _load_folio_transactions
from app.services.tax.lots import build_lots, realised_sales

from app.services.segregation import split_cost, resolve_parent_scheme, segregation_info


@pytest.fixture
def pocket_book(db_session):
    from app.services.import_.parser import parse_cas_pdf_bytes

    root = Path(__file__).resolve().parents[3] / 'Docs/CAS Files/synthetic'
    truth = json.loads((root / 'truth.json').read_text(encoding='utf-8'))['d1_side_pocket_1yr.pdf']
    parsed = parse_cas_pdf_bytes((root / 'pdfs/debt/d1_side_pocket_1yr.pdf').read_bytes(), 'MF@123')
    event = next(t for t in parsed.transactions if t.txn_type == T.SEGREGATION)
    db = db_session
    clock = datetime(2026, 10, 5, tzinfo=timezone.utc)
    user = User(phone_number='+919000000161', created_at=clock)
    db.add(user); db.flush()
    member = HouseholdMember(user_id=user.id, name='Invented Investor', created_at=clock)
    main, pocket = [Scheme(name=f['fund'], isin=f['isin'], amc_name='Unifund Mutual Fund',
                           sebi_category='Debt Scheme - Credit Risk Fund') for f in truth['funds']]
    db.add_all([member, main, pocket]); db.flush()
    folios = [Folio(household_member_id=member.id, scheme_id=s.id, folio_number=n)
              for s, n in ((main, '7101234 / 5'), (pocket, '7101234/5'))]
    imp = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=clock)
    db.add_all([*folios, imp]); db.flush()

    def add(folio, kind, on, units, nav='0', amount='0', stamp=None):
        row = Transaction(id=uuid4(), folio_id=folio.id, import_id=imp.id, type=kind,
                          date=on, units=D(units), nav=D(nav), amount=D(amount),
                          stamp_duty=D(stamp) if stamp else None)
        db.add(row); db.flush()
        return row

    # The one-year PDF starts after purchase; supplement its original history
    # from gen_debt_special.build_d1 rather than inventing an acquisition date.
    buy = add(folios[0], T.PURCHASE, date(2024, 2, 12), truth['funds'][0]['open'],
              '44.85', '249987.50', '12.50')
    row = add(folios[1], T.SEGREGATION, event.txn_date, str(event.units), str(event.nav), str(event.amount))
    expected = {k: D(v) for k, v in truth['expected']['expected_split'].items()}
    for scheme, key in ((main, 'main_nav'), (pocket, 'pocket_nav')):
        db.add(NavHistory(scheme_id=scheme.id, date=row.date, nav=expected[key]))
    db.flush()
    return db, member, main, pocket, folios, row, buy, expected, add


def states(book):
    db, member, *_ = book
    folios, rows = _load_folio_transactions(db, [member.id])
    return FifoState.replay(db, folios, rows)


def test_split_known_answer():
    result = split_cost(D('250000.00'), D('38.12'), D('6.73'))
    assert (result.main_cost, result.pocket_cost) == (D('212486.06'), D('37513.94'))
    assert result.main_cost + result.pocket_cost == D('250000.00')


def test_residue_goes_to_main():
    result = split_cost(D('0.05'), D('1'), D('1'))
    assert (result.main_cost, result.pocket_cost) == (D('0.02'), D('0.03'))


def test_missing_pocket_nav_returns_none():
    assert split_cost(D('10'), D('1'), None) is None
    assert split_cost(D('10'), None, D('1')) is None
    assert split_cost(D('10'), D('0'), D('0')) is None


def test_zero_pocket_nav_returns_all_to_main():
    result = split_cost(D('10'), D('1'), D('0'))
    assert (result.main_cost, result.pocket_cost) == (D('10'), D('0'))


def test_family_total_cost_unchanged_after_segregation(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    books = states(pocket_book)
    assert [books[f.id].cost for f in folios] == [expected['main_cost'], expected['pocket_cost']]
    assert sum(s.cost for s in books.values()) == expected['original_cost']
    lots = build_lots(db, member_id=member.id, as_of=row.date)
    assert {l.scheme_id: l.cost for l in lots} == {main.id: expected['main_cost'], pocket.id: expected['pocket_cost']}
    info = segregation_info(db, folios[1].id)
    assert (info.date, info.original_cost, info.main_cost, info.pocket_cost, info.parent_scheme_id) == (
        row.date, expected['original_cost'], expected['main_cost'], expected['pocket_cost'], main.id)


def test_holding_period_starts_at_original_purchase(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    lots = build_lots(db, member_id=member.id, scheme_id=pocket.id, as_of=row.date)
    assert len(lots) == 1 and lots[0].purchase_date == buy.date
    assert lots[0].source_import_ids == (buy.import_id,)
    assert states(pocket_book)[folios[1].id].lots[0][2] == buy.date


def test_pocket_gain_is_not_100_percent(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, add = pocket_book
    db.add(TaxRuleRow(tax_class='specified', tax_year='2026-27', version_no=1,
        version_label='test', effective_from=date(2026, 4, 1), status=TaxRuleStatus.ACTIVE,
        created_at=datetime(2026, 4, 1, tzinfo=timezone.utc)))
    db.flush()
    sold = add(folios[1], T.REDEMPTION, date(2026, 6, 1), str(row.units), '7', '39000')
    sales = realised_sales(db, member_ids=[member.id], from_date=sold.date, to_date=sold.date)
    assert sum(p.cost for p in sales[0].parts) == expected['pocket_cost']
    assert sum(p.gain for p in sales[0].parts) == D('39000') - expected['pocket_cost']
    books = states(pocket_book)
    assert books[folios[1].id].realized_gain.quantize(D('.01')) == (row.units * D('7') - expected['pocket_cost']).quantize(D('.01'))


def test_unknown_nav_falls_back_to_zero_cost_and_marks_approximate(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    db.query(NavHistory).filter_by(scheme_id=pocket.id).delete(); db.flush()
    books = states(pocket_book)
    assert books[folios[1].id].cost == 0 and books[folios[1].id].approximate
    assert books[folios[0].id].cost == expected['original_cost']
    lot = next(l for l in build_lots(db, member_id=member.id, as_of=row.date) if l.scheme_id == pocket.id)
    assert lot.cost == 0 and 'segregation_approximate' in lot.warnings
    assert lot.purchase_date == buy.date
    assert segregation_info(db, folios[1].id).approximate


def test_parent_matching_rejects_ambiguous_and_wrong_option(pocket_book):
    db, member, main, pocket, folios, *_ = pocket_book
    assert resolve_parent_scheme(db, pocket.id, folios[1].id).id == main.id
    main.name = main.name.replace('Growth', 'IDCW Payout'); db.flush()
    assert resolve_parent_scheme(db, pocket.id, folios[1].id) is None
    main.name = main.name.replace('IDCW Payout', 'Growth')
    duplicate = Scheme(name=main.name.upper(), amc_name=main.amc_name, sebi_category=main.sebi_category)
    db.add(duplicate); db.flush()
    db.add(Folio(household_member_id=member.id, scheme_id=duplicate.id, folio_number='7101234/5')); db.flush()
    assert resolve_parent_scheme(db, pocket.id, folios[1].id) is None


def test_multiple_lots_and_sale_before_split(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, add = pocket_book
    buy.units = D('100'); buy.nav = D('100'); buy.amount = D('10000'); buy.stamp_duty = None
    add(folios[0], T.PURCHASE, date(2025, 1, 1), '100', '200', '20000')
    add(folios[0], T.REDEMPTION, date(2025, 12, 1), '50', '210', '10500')
    row.units = D('150'); db.flush()
    lots = build_lots(db, member_id=member.id, as_of=row.date)
    pocket_lots = [l for l in lots if l.scheme_id == pocket.id]
    assert [(l.purchase_date, l.units) for l in pocket_lots] == [(buy.date, D('50')), (date(2025, 1, 1), D('100'))]
    assert sum(l.cost for l in lots) == D('25000')
    split = split_cost(D('25000'), expected['main_nav'], expected['pocket_nav'])
    first_main = next(l for l in lots if l.scheme_id == main.id and l.purchase_date == buy.date)
    assert first_main.cost == D('5000') * split.main_cost / D('25000')
    assert sum(s.cost for s in states(pocket_book).values()) == D('25000')


def test_scheme_filtered_replay_still_splits_parent(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    selected, rows = _load_folio_transactions(db, [member.id], scheme_ids=frozenset([main.id]))
    books = FifoState.replay(db, selected, rows)
    assert books[folios[0].id].cost == expected['main_cost']
    assert states(pocket_book)[folios[0].id].cost == expected['main_cost']
    assert books[folios[0].id].units == buy.units


def test_zero_nav_is_valid_and_stale_nav_is_not_used(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    nav = db.get(NavHistory, (pocket.id, row.date))
    nav.nav = D('0'); db.flush()
    books = states(pocket_book)
    assert books[folios[1].id].cost == 0 and not books[folios[1].id].approximate
    assert books[folios[0].id].cost == expected['original_cost']
    nav.date = date(2026, 1, 22); db.flush()
    assert states(pocket_book)[folios[1].id].approximate


def test_opening_lot_does_not_invent_purchase_date(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    buy.type = T.OPENING_BALANCE; db.flush()
    lot = next(l for l in build_lots(db, member_id=member.id, as_of=row.date) if l.scheme_id == pocket.id)
    assert lot.purchase_date is None and not lot.cost_known


def test_no_matching_parent_does_not_use_another_folio(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, _ = pocket_book
    folios[0].folio_key = 'different-folio'; db.flush()
    assert resolve_parent_scheme(db, pocket.id, folios[1].id) is None
    books = states(pocket_book)
    assert books[folios[0].id].cost == expected['original_cost']
    assert books[folios[1].id].cost == 0 and books[folios[1].id].approximate


def test_same_day_purchase_is_seen_before_segregation_and_sale(pocket_book):
    db, member, main, pocket, folios, row, buy, expected, add = pocket_book
    buy.date = row.date; buy.id = type(buy.id)(int=(1 << 128) - 1)
    row.id = type(row.id)(int=1)
    add(folios[1], T.REDEMPTION, row.date, str(row.units), '7', '39000')
    db.flush()
    books = states(pocket_book)
    assert books[folios[0].id].cost == expected['main_cost']
    assert books[folios[1].id].units == 0
    sales = realised_sales(db, member_ids=[member.id], from_date=row.date, to_date=row.date)
    assert sum(p.cost for p in sales[0].parts) == expected['pocket_cost']


def test_holdings_replay_hook_and_historical_info(pocket_book, monkeypatch):
    import asyncio
    from app.services.dashboard import holdings

    db, member, main, pocket, folios, row, buy, expected, add = pocket_book

    class Clock(date):
        @classmethod
        def today(cls):
            return cls(2026, 10, 5)

    async def navs(db, pairs, **kwargs):
        return {s.id: (D('40'), date(2026, 10, 5)) for s, _ in pairs}

    monkeypatch.setattr(holdings, 'date', Clock)
    monkeypatch.setattr(holdings, 'get_navs_on_or_before', navs)
    monkeypatch.setattr(holdings, 'get_previous_nav_from_cache', lambda *args: None)
    result = asyncio.run(holdings.compute_holdings(db, [member.id], scheme_ids=frozenset([main.id])))
    assert len(result) == 1 and D(result[0].amount_invested) == expected['main_cost']
    add(folios[0], T.REDEMPTION, date(2026, 2, 1), str(buy.units), '40', '222954.28')
    info = segregation_info(db, folios[1].id)
    assert info.original_cost == expected['original_cost'] and info.main_cost == expected['main_cost']
    summary = holdings.compute_realized_summary(db, [member.id])
    assert D(summary.total) == (buy.units * D('40') - expected['main_cost']).quantize(D('.01'))
    holdings.invalidate_holdings_cache(member.id)
