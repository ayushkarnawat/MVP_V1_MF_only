from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import TransactionType
from app.models.transaction import Transaction
from app.services.dashboard.sip import compute_sips_for_month
from test_trial_skills import family


@pytest.fixture
def payments(family, monkeypatch):
    ctx, folios = family
    monkeypatch.setattr('app.services.mira.dates.today_ist', lambda: date(2027, 1, 1))
    for folio, imported in folios:
        folio.last_seen_as_of = date(2026, 12, 31)
        for on in (date(2026, 10, 31), date(2026, 11, 30), date(2026, 12, 31)):
            ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.PURCHASE_SIP,
                date=on, amount=Decimal('1250'), units=Decimal('25'), nav=Decimal('50')))
    ctx.db.flush()
    return ctx, folios


def test_sips_equal_the_sip_page(payments):
    from app.services.mira.outgoings import month
    ctx, _ = payments
    page = compute_sips_for_month(ctx.db, ctx.member_ids, 2027, 2, today=date(2027, 1, 1))
    result = month(ctx.db, ctx.user, '2027-02', None)
    assert [(i.on, i.amount, str(i.member_id)) for i in result.items] == [(r.date, Decimal(r.amount), r.household_member_id) for r in page]
    assert result.total == sum((Decimal(r.amount) for r in page), Decimal('0')) == Decimal('2500')


def test_sip_on_31st_in_february(payments):
    from app.services.mira.outgoings import month
    ctx, _ = payments
    assert {i.on for i in month(ctx.db, ctx.user, '2027-02', None).items} == {date(2027, 2, 28)}


def test_bank_holiday_is_not_moved_but_said(payments):
    from app.services.mira.outgoings import month
    ctx, _ = payments
    result = month(ctx.db, ctx.user, '2027-02', None)
    assert result.items[0].on == date(2027, 2, 28)  # Sunday
    assert 'bank holiday' in result.items[0].note


def test_heavy_day_names_people_and_amount(payments):
    from app.services.mira.outgoings import month, month_sheet
    ctx, _ = payments
    result = month(ctx.db, ctx.user, '2027-02', None)
    assert result.heavy_day.on == date(2027, 2, 28) and result.heavy_day.total == Decimal('2500')
    assert set(result.heavy_day.people) == {'Invented Member 0', 'Invented Member 1'}
    sheet = month_sheet(ctx.db, ctx.user, month='2027-02')
    text = sheet.model_dump_json()
    assert 'Invented Member 0' in text and 'Invented Member 1' in text and '₹2,500' in text


def test_premium_typed_once_comes_back_next_year(family):
    from app.services.mira.outgoings import OutgoingIn, add, month
    ctx, _ = family
    row = add(ctx.db, ctx.user, OutgoingIn(label='Invented premium', amount='4800', frequency='annual',
        next_date=date(2027, 1, 15), member_id=ctx.member_ids[0], confirmed=True))
    assert '4800' not in row.amount_encrypted
    assert month(ctx.db, ctx.user, '2028-01', None).total == Decimal('4800')
    assert month(ctx.db, ctx.user, '2028-02', None).total == 0


def test_not_seen_line_names_cards_rent_and_balance(family):
    from app.services.mira.outgoings import month
    ctx, _ = family
    assert month(ctx.db, ctx.user, '2027-01', None).not_seen == "I can't see cards, rent or your bank balance."


def test_stopped_sip_with_statement_date(payments):
    from app.services.mira.outgoings import month
    ctx, folios = payments
    for folio, _ in folios:
        folio.last_seen_as_of = date(2027, 5, 31)
    ctx.db.flush()
    assert month(ctx.db, ctx.user, '2027-06', None).items == ()


def test_month_without_payments(family):
    from app.services.mira.outgoings import month, month_sheet
    ctx, _ = family
    result = month(ctx.db, ctx.user, '2027-01', None)
    assert result.total == 0 and result.heavy_day is None and result.days == ()
    assert 'I know of no payment' in month_sheet(ctx.db, ctx.user, month='2027-01').model_dump_json()


def test_member_filter(payments):
    from app.services.mira.outgoings import month
    from app.services.mira.errors import MiraError
    from uuid import uuid4
    ctx, _ = payments
    assert month(ctx.db, ctx.user, '2027-02', ctx.member_ids[1]).total == Decimal('1250')
    with pytest.raises(MiraError, match='not_found'):
        month(ctx.db, ctx.user, '2027-02', uuid4())


def test_loans_and_property_costs_use_selected_ownership(family):
    from app.services.mira.outgoings import month
    from app.models.assets import Asset, AssetOwner, AssetLiability, PropertyRecurringItem
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Flat', asset_class='real_estate', subtype='flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset)
    ctx.db.flush()
    ctx.db.add_all([AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('50')),
        AssetLiability(asset_id=asset.id, kind='home_loan', start_date=date(2026, 1, 15), emi=Decimal('20000'), tenure_months=120),
        PropertyRecurringItem(asset_id=asset.id, kind='maintenance', amount=Decimal('1200'),
            frequency='monthly', from_date=date(2026, 1, 15))])
    ctx.db.flush()
    assert month(ctx.db, ctx.user, '2027-01', ctx.member_ids[0]).total == Decimal('10600')


def test_property_costs_name_only_the_people_who_own_it(family):
    from app.services.mira.outgoings import month
    from app.models.assets import Asset, AssetOwner, PropertyRecurringItem
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Flat', asset_class='real_estate', subtype='flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset)
    ctx.db.flush()
    ctx.db.add_all([AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        PropertyRecurringItem(asset_id=asset.id, kind='maintenance', amount=Decimal('1200'),
            frequency='monthly', from_date=date(2026, 1, 15))])
    ctx.db.flush()
    result = month(ctx.db, ctx.user, '2027-01', None)
    assert result.items[0].person == 'Invented Member 0'


def test_write_needs_yes_and_delete_checks_owner(family):
    from app.services.mira.outgoings import OutgoingIn, add, remove
    from app.services.mira.errors import MiraError
    from pydantic import ValidationError
    from uuid import uuid4
    ctx, _ = family
    with pytest.raises(ValidationError):
        OutgoingIn(label='Invented premium', amount='500', frequency='annual', next_date=date(2027, 1, 1))
    with pytest.raises(MiraError, match='not_found'):
        remove(ctx.db, ctx.user, uuid4())


def test_family_month_rechecks_each_member(family, monkeypatch):
    from app.services.mira import outgoings
    from app.services.mira.errors import MiraError
    from fastapi import HTTPException
    ctx, _ = family
    def refused(*args):
        raise HTTPException(404, 'Not found')
    monkeypatch.setattr(outgoings, 'require_member', refused)
    with pytest.raises(MiraError, match='not_found'):
        outgoings.month(ctx.db, ctx.user, '2027-01', None)


def test_incomplete_loan_is_disclosed_and_recorded(family, monkeypatch):
    from app.services.mira import outgoings
    from app.models.assets import Asset, AssetOwner, AssetLiability
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Flat', asset_class='real_estate', subtype='flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset)
    ctx.db.flush()
    ctx.db.add_all([AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        AssetLiability(asset_id=asset.id, kind='home_loan')])
    ctx.db.flush()
    recorded = []
    monkeypatch.setattr('app.services.admin.degraded.record_degraded', lambda *args: recorded.append(args))
    result = outgoings.month(ctx.db, ctx.user, '2027-01', None)
    assert 'couldn\'t check' in result.not_seen
    assert recorded and recorded[0][0] == 'mira'
    assert asset.name not in repr(recorded)


def test_annual_property_payment_keeps_its_exact_amount(family):
    from app.services.mira.outgoings import month
    from app.models.assets import Asset, AssetOwner, PropertyRecurringItem
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Flat', asset_class='real_estate', subtype='flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset)
    ctx.db.flush()
    ctx.db.add_all([AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        PropertyRecurringItem(asset_id=asset.id, kind='insurance', amount=Decimal('10000'),
            frequency='annual', from_date=date(2026, 1, 15))])
    ctx.db.flush()
    assert month(ctx.db, ctx.user, '2027-01', None).total == Decimal('10000')
