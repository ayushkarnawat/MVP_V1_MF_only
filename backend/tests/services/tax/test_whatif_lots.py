import importlib.util
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.app_settings import AppSetting
from app.models.enums import ImportStatus, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.import_.facts import write_fact
from app.services.settings import clear_settings_cache
from app.services.tax.whatif_lots import (
    SellInput, WhatIfInputError, select_lots, nav_on_or_before, value_on_grandfather_date,
)
from app.services.tax.whatif_exit_load import ExitLoadRule, exit_load_for, lot_exit_load, exit_load_ends_in
from app.services.tax.whatif_copy import BLOCKED_TEXT, PLEDGES_NOT_CHECKED, FACT_OLDEST_LOTS, FACT_SIP

ON = date(2026, 11, 20)


@pytest.fixture
def whatif_book(db_session):
    db = db_session
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('whatif_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()
    user = User(phone_number='+919000001303', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Rahul Example', created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    imports = [Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      source_tab=s, uploaded_at=datetime.now(timezone.utc)) for s in ('cas', 'mfcentral')]
    db.add_all(imports)
    db.flush()

    def fund(name='Beacon Large Cap Fund', category='Equity Scheme - Large Cap', owner=None):
        scheme = Scheme(name=name, amc_name='Invented AMC', base_name=name, sebi_category=category)
        db.add(scheme)
        db.flush()
        folio = Folio(household_member_id=(owner or member).id, scheme_id=scheme.id, folio_number=str(uuid4()))
        db.add(folio)
        db.flush()
        db.add(NavHistory(scheme_id=scheme.id, date=ON, nav=D(100)))
        db.flush()
        return scheme, folio

    def add(folio, on, units, cost, kind=T.PURCHASE, links=(0,)):
        txn = Transaction(id=uuid4(), folio_id=folio.id, import_id=imports[links[0]].id,
                          date=date.fromisoformat(on), type=kind, units=D(units), amount=D(cost),
                          nav=D(cost) / D(units))
        db.add(txn)
        db.flush()
        for i in links:
            db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=imports[i].id))
        db.flush()
        return txn

    def setting(scheme, value, on=date(2026, 4, 1)):
        db.add(AppSetting(key=f'exit_load.{scheme.id}', value=value, effective_from=on, approved_by='test-approver'))
        db.flush()
        clear_settings_cache()

    def fact(folio, key, value):
        from app.models.folio_fact import FolioFact
        previous = db.get(FolioFact, (folio.id, key))
        as_of = previous.as_of + timedelta(days=1) if previous else ON - timedelta(days=1)
        write_fact(db, folio_id=folio.id, fact=key, value=value, state='known', reason=None,
                   source='mfcentral_detailed', as_of=as_of, import_id=imports[1].id)

    beacon, f1 = fund()
    f2 = Folio(household_member_id=member.id, scheme_id=beacon.id, folio_number='SYN-BEACON-2')
    db.add(f2)
    db.flush()
    add(f1, '2017-01-12', '4100', '195000')
    add(f1, '2023-03-15', '4600', '320000')
    add(f2, '2026-06-10', '1300', '100000')
    add(f2, '2026-09-01', '4826', '482600')
    db.add(NavHistory(scheme_id=beacon.id, date=date(2018, 1, 31), nav=D(260000) / 4100))
    db.flush()
    setting(beacon, {'pct': '1', 'days': 365})
    return SimpleNamespace(db=db, user=user, member=member, beacon=beacon, f1=f1, f2=f2,
                           imports=imports, fund=fund, add=add, setting=setting, fact=fact)


def selected(book, scheme=None, *, by='amount', value='1000000', folio_id=None, on=ON):
    return select_lots(book.db, member_id=book.member.id,
                       sell=SellInput((scheme or book.beacon).id, folio_id, by, D(value)), sale_date=on)


def test_amount_sale_takes_oldest_lots_first(whatif_book):
    b = whatif_book
    s = selected(b)
    assert [l.purchase_date for l in s.lots] == [date(2017, 1, 12), date(2023, 3, 15), date(2026, 6, 10)]
    assert sum(l.value for l in s.lots) == D(1000000)
    assert s.holding_value == s.usable_value == D(1482600)
    assert s.folios == 2 and FACT_OLDEST_LOTS.format(n=2) in s.facts
    assert selected(b, folio_id=b.f1.id, value='500000').folios == 1


def test_units_and_pct_modes_agree_with_amount(whatif_book):
    b = whatif_book
    assert selected(b, by='units', value='10000').lots == selected(b).lots
    pct = selected(b, by='pct', value=D(1000000) / D(1482600) * 100)
    assert abs(sum(l.value for l in pct.lots) - D(1000000)) < 1
    half = selected(b, value='205000').lots[0]
    assert (half.units, half.cost) == (D(2050), D('97500.05'))


def test_elss_instalment_lock_in_per_lot(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Echo ELSS', 'Equity Scheme - ELSS')
    b.add(folio, '2024-03-14', '100', '10000', T.PURCHASE_SIP)
    b.add(folio, '2024-05-14', '100', '10000', T.PURCHASE_SIP)
    for on in (date(2027, 4, 1), date(2027, 5, 14)):
        b.db.add(NavHistory(scheme_id=scheme.id, date=on, nav=D('100')))
    b.db.flush()
    s = selected(b, scheme, by='pct', value='100', on=date(2027, 4, 1))
    assert [x.reason for x in s.blocked] == ['elss_lock_in']
    assert s.blocked[0].until == date(2027, 5, 14)
    assert s.usable_value == D(10000) and len(s.lots) == 1
    assert selected(b, scheme, by='pct', value='100', on=date(2027, 5, 14)).blocked == []


def test_unknown_date_lot_is_blocked(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Alpha')
    b.add(folio, '2024-01-01', '100', '5000', T.OPENING_BALANCE)
    s = selected(b, scheme, by='pct', value='100')
    assert s.blocked[0].reason == 'unknown_date'
    assert BLOCKED_TEXT['unknown_date'] == 'Purchase date unknown'
    assert s.usable_value == s.holding_value - s.blocked[0].value == 0


@pytest.mark.parametrize('by,value', [('amount', '99999999'), ('units', '999999'), ('pct', '101')])
def test_sale_over_usable_units_is_refused(whatif_book, by, value):
    with pytest.raises(WhatIfInputError) as e:
        selected(whatif_book, by=by, value=value)
    assert e.value.code == 'sale_over_holding'
    assert e.value.ctx['usable_value'] == D(1482600)


def test_both_ways_in_pledge_handling(whatif_book):
    b = whatif_book
    assert PLEDGES_NOT_CHECKED in selected(b).facts
    b.fact(b.f1, 'lien', {'pledged': True})
    b.fact(b.f2, 'lien', {'pledged': False})
    s = selected(b, by='pct', value='100')
    assert {x.reason for x in s.blocked} == {'pledged'}
    assert PLEDGES_NOT_CHECKED not in s.facts
    assert s.usable_value == D(612600)
    b.fact(b.f1, 'lien', {'pledged': False})
    b.fact(b.f1, 'redeem_allowed', False)
    assert selected(b, by='pct', value='100').blocked[0].reason == 'redemption_blocked'


def test_grandfather_nav_missing_blocks_not_guesses(whatif_book):
    b = whatif_book
    b.db.query(NavHistory).filter(NavHistory.scheme_id == b.beacon.id, NavHistory.date < ON).delete()
    b.db.flush()
    s = selected(b, by='pct', value='100')
    assert s.blocked[0].reason == 'nav_2018_missing'


def test_old_grandfather_price_is_not_used(whatif_book):
    b = whatif_book
    b.db.query(NavHistory).filter(NavHistory.scheme_id == b.beacon.id, NavHistory.date < ON).delete()
    b.db.add(NavHistory(scheme_id=b.beacon.id, date=date(2018, 1, 23), nav=D('60')))
    b.db.flush()
    assert value_on_grandfather_date(b.db, b.beacon.id, D('4100'), on=ON) is None
    assert selected(b, by='pct', value='100').blocked[0].reason == 'nav_2018_missing'


def test_load_period_and_facts(whatif_book):
    lot = selected(whatif_book).lots[2]
    assert (lot.load, lot.load_ends_in, lot.becomes_long_in) == (D(1300), 202, 203)
    rule = ExitLoadRule(D(1), 365)
    assert lot_exit_load(rule, date(2026, 6, 10), date(2027, 6, 10), D(130000)) == 0
    assert exit_load_ends_in(rule, date(2026, 6, 10), date(2027, 6, 10)) is None
    assert lot_exit_load('none', date(2026, 6, 10), ON, D(130000)) == 0


def test_exit_load_unknown_is_none_never_zero(whatif_book):
    b = whatif_book
    crest, _ = b.fund('Crest')
    assert exit_load_for(b.db, crest.id, ON) is None
    b.setting(crest, {'none': True})
    assert exit_load_for(b.db, crest.id, ON) == 'none'
    b.setting(crest, {'pct': '2', 'days': 90}, on=date(2026, 12, 1))
    assert exit_load_for(b.db, crest.id, ON) == 'none'
    assert exit_load_for(b.db, crest.id, date(2026, 12, 1)) == ExitLoadRule(D(2), 90)


def test_sip_running_on_the_sold_fund_gets_a_fact_line(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Active SIP')
    b.add(folio, '2026-10-15', '100', '10000', T.PURCHASE_SIP)
    s = selected(b, scheme, value='1000')
    assert FACT_SIP.format(amount='10,000', day='15th') in s.facts


def test_real_sale_exact_anniversary_is_short_term(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Anniversary')
    b.add(folio, '2025-11-20', '100', '5000')
    assert selected(b, scheme, value='10000').lots[0].long_term is False
    assert selected(b, scheme, value='10000', on=date(2026, 11, 21)).lots[0].long_term is True


def test_nav_readers_never_use_future_prices(whatif_book):
    b = whatif_book
    b.db.add(NavHistory(scheme_id=b.beacon.id, date=date(2026, 12, 1), nav=D(999)))
    b.db.flush()
    assert nav_on_or_before(b.db, b.beacon.id, ON) == D(100)
    assert value_on_grandfather_date(b.db, b.beacon.id, D(4100)) == D('259999.8600')


def test_other_member_folio_is_never_selected(whatif_book):
    with pytest.raises(WhatIfInputError):
        selected(whatif_book, folio_id=uuid4())


@pytest.mark.parametrize('value', [
    {'pct': 'NaN', 'days': 365}, {'pct': '-1', 'days': 365},
    {'pct': '1', 'days': -1}, {'pct': '1', 'days': True},
    {'pct': 1.1, 'days': 365},
])
def test_invalid_exit_load_setting_stays_unknown(whatif_book, value):
    b = whatif_book
    scheme, _ = b.fund('Invalid load setting')
    b.setting(scheme, value)
    assert exit_load_for(b.db, scheme.id, ON) is None
