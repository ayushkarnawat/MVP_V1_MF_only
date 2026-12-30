from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.services.dashboard.sip import compute_active_sips
from test_portfolio import family, sample_family, run, values


AGREEMENT = [('list', 'sip_count'), ('missed', 'missed_count'), ('history', 'installments'),
             ('find_transaction', 'transaction_count'), ('payouts', 'payout_total')]


@pytest.mark.parametrize('key,headline', AGREEMENT)
def test_same_number_as_the_page(sample_family, key, headline):
    ctx = sample_family
    fund = ctx.db.query(Scheme).first()
    if key == 'find_transaction':
        result = run(ctx, 'sips.' + key, fund=fund.id)
        assert values(result)[headline] == Decimal('2')
        assert len(result.rows['transactions']) == 2
    else:
        result = run(ctx, 'sips.' + key, fund=fund.id)
        assert not result.figures and result.missing


def test_stopped_sip_is_not_listed_as_active(sample_family):
    ctx = sample_family
    folio = ctx.db.query(Folio).first()
    original = ctx.db.query(Transaction).filter_by(folio_id=folio.id).first()
    for month in (1, 2, 3):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=original.import_id,
            type=TransactionType.PURCHASE_SIP, date=date(2026, month, 5),
            amount=Decimal('50'), units=Decimal('5'), nav=Decimal('10')))
    ctx.db.flush()
    assert compute_active_sips(ctx.db, [folio.household_member_id], include_stopped=True, today=ctx.today)[0].status == 'stopped'
    result = run(ctx, 'sips.list')
    assert not result.figures and result.missing

    result = run(ctx, 'sips.missed')
    assert values(result)['missed_count'] == Decimal('9')


def test_missing_text_for_each_pack(sample_family):
    result = run(sample_family, 'sips.payouts')
    assert not result.figures and result.missing


@pytest.mark.parametrize('key,headline,want', [('list', 'sip_count', '1'), ('history', 'installments', '2'), ('missed', 'missed_count', '1')])
def test_running_sip_matches_detector(sample_family, key, headline, want):
    ctx = sample_family
    folio = ctx.db.query(Folio).first()
    original = ctx.db.query(Transaction).filter_by(folio_id=folio.id).first()
    for month in (10, 11):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=original.import_id, type=TransactionType.PURCHASE_SIP,
            date=date(2026, month, 5), amount=Decimal('50'), units=Decimal('5'), nav=Decimal('10')))
    ctx.db.flush()
    result = run(ctx, 'sips.' + key)
    assert values(result)[headline] == Decimal(want)
    if key == 'list':
        assert values(result)['sip_monthly'] == Decimal('50')


def test_cash_payout_matches_recorded_amount(sample_family):
    ctx = sample_family
    original = ctx.db.query(Transaction).first()
    ctx.db.add(Transaction(folio_id=original.folio_id, import_id=original.import_id,
        type=TransactionType.DIVIDEND_PAYOUT, date=ctx.today, amount=Decimal('17.25'), units=Decimal('0'), nav=Decimal('0')))
    ctx.db.flush()
    assert values(run(ctx, 'sips.payouts'))['payout_total'] == Decimal('17.25')


def test_transaction_rows_have_the_actual_owner(sample_family):
    result = run(sample_family, 'sips.find_transaction')
    assert {r['amount'].owner for r in result.rows['transactions']} == {'Invented Member 0', 'Invented Member 1'}
