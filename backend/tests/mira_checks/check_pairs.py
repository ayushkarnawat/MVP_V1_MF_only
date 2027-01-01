"""T6 check: 40 made-up families where one person sells a fund that another one buys, or nearly."""
import importlib.util
import random
from datetime import timedelta
from decimal import Decimal as D
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.app_settings import AppSetting
from app.models.enums import TransactionType as T
from app.services.mira.family_clash import find_clashes
from tests.mira_checks.e_cases import BUY, CHILD, SEED, SELF, SELL, SPOUSE, TODAY, family, fund, holder, indian, report

KINDS = ['clash'] * 14 + ['other plan'] * 4 + ['switch'] * 4 + ['load unknown'] * 4 + ['long ago', 'same person', 'child buys', 'child sells', 'other fund', 'both buy', 'other plan'] * 2


def _tax_rules(db):
    path = Path(__file__).resolve().parents[2] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('checks_tax_seed_pairs', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()


def test_pairs(db_session, monkeypatch):
    db, rng = db_session, random.Random(SEED)
    _tax_rules(db)
    async def no_fetch(*a, **k):
        raise AssertionError('a price was fetched')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached', no_fetch)
    wrong, seen = [], 0
    for n, kind in enumerate(KINDS):
        user, (me, spouse, child) = family(db, (f'Asha{n}', SELF), (f'Bela{n}', SPOUSE), (f'Kabir{n}', CHILD))
        sold_on = TODAY - timedelta(days=rng.randrange(2, 40))
        bought_on = min(TODAY, sold_on + timedelta(days=rng.randrange(-15, 16)))
        if kind == 'long ago':
            sold_on = TODAY - timedelta(days=rng.randrange(62, 90))
        start = sold_on - timedelta(days=rng.randrange(100, 300))          # under a year: short term, and inside the exit load
        days = [start, sold_on, bought_on, TODAY]
        price = D(rng.randrange(110, 180))
        def make(name, key, plan='direct'):
            made = fund(db, name, sector='Banks', plan=plan, family_key=key, prices=[(d, '100' if d == start else price) for d in dict.fromkeys(days)])
            if kind != 'load unknown':
                db.add(AppSetting(key=f'exit_load.{made.id}', value={'pct': '1', 'days': 365}, effective_from=start, approved_by='made-up-admin'))
            return made
        first = make(f'Invented Fund {n} Direct Growth', f'pair-{n}')
        second = make(f'Invented Fund {n} Regular Growth', f'pair-{n}', 'regular') if kind == 'other plan' else make(f'Invented Other {n} Growth', f'else-{n}') if kind == 'other fund' else first
        seller, buyer = (me, spouse) if n % 2 else (spouse, me)
        if kind == 'same person':
            buyer = seller
        if kind == 'child buys':
            buyer = child
        if kind == 'child sells':
            seller = child
        units, back = D(rng.randrange(20, 300)), D(rng.randrange(5, 400))
        sells = holder(db, seller, first)
        sells(BUY, start, units * 2, 100)
        sells(BUY if kind == 'both buy' else T.SWITCH_OUT if kind == 'switch' else SELL, sold_on, units, price)
        holder(db, buyer, second)(T.SWITCH_IN if kind == 'switch' else BUY, bought_on, back, price)
        db.flush()
        found = find_clashes(db, user, TODAY)
        expected = kind in ('clash', 'other plan', 'switch', 'load unknown')
        if len(found) != int(expected):
            wrong.append(f'{n} {kind}: expected {int(expected)}, got {len(found)}')
            continue
        if not expected:
            continue
        seen += 1
        clash = found[0]
        got = (clash.seller, clash.buyer, clash.sold, clash.bought, clash.sold_on, clash.bought_on)
        want = (seller.name, buyer.name, units * price, back * price, sold_on, bought_on)
        if got != want:
            wrong.append(f'{n} {kind}: expected {want}, got {got}')
        # 20% on the gain and 4% cess, 1% exit load; only the part that was bought back counts.
        part = min(D('1'), back / units)
        load = units * price / 100 * part
        # The exit load lowers the gain: Section 48 takes the cost of the sale off first.
        gains = (units * (price - 100), units * (price - 100) - units * price / 100)
        taxes = [(gain * D('0.2') * D('1.04')).quantize(D('1')) * part for gain in gains]
        words = ' '.join(b.plain for b in clash.blocks('hi' if n % 3 else 'en'))
        if kind == 'load unknown':
            if clash.cost is not None or not clash.missing or indian(units * price) not in words:
                wrong.append(f'{n} {kind}: the cost must be said to be missing, got {clash.cost}')
        elif clash.cost is None or abs(clash.exit_load - load) > 1 or min(abs(clash.tax - tax) for tax in taxes) > 1 or indian(clash.cost) not in words:
            wrong.append(f'{n} {kind}: expected load {load:.2f} and tax {[f"{t:.2f}" for t in taxes]}, got {clash.exit_load} and {clash.tax}')
    assert seen == 28
    report('pairs', wrong, len(KINDS))


def test_first_purchase_after_sale_then_latest_before_and_no_reversed_trades(db_session, monkeypatch):
    import importlib
    from datetime import date
    module = importlib.import_module('app.services.mira.family_clash')
    monkeypatch.setattr(module, '_cost', lambda *a: (D('100'), D('0')))
    user, (seller, buyer) = family(db_session, ('Invented Seller', SELF), ('Invented Buyer', SPOUSE))
    scheme = fund(db_session, 'Invented Pair Growth', family_key='7b-pair')
    sells, buys = holder(db_session, seller, scheme), holder(db_session, buyer, scheme)
    sells(BUY, date(2026,11,1), 2000, 100)
    sale = sells(SELL, date(2026,12,20), 1000, 100)
    buys(BUY, date(2026,11,5), 50, 100)
    prior = buys(BUY, date(2026,12,19), 60, 100)
    later = buys(T.PURCHASE_SIP, date(2026,12,24), 1000, 100)
    assert find_clashes(db_session, user, TODAY)[0].bought_on == later.date
    buys(T.REVERSAL, date(2026,12,25), -1000, 100)
    assert find_clashes(db_session, user, TODAY)[0].bought_on == prior.date
    same_day = buys(BUY, sale.date, 80, 100)
    assert find_clashes(db_session, user, TODAY)[0].bought_on == same_day.date
    sells(T.REVERSAL, date(2026,12,21), -1000, 100)
    assert find_clashes(db_session, user, TODAY) == []
