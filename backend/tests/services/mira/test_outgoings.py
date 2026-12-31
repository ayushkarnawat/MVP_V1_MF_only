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


def test_national_and_saturday_bank_holidays(family):
    from app.services.mira.outgoings import OutgoingIn, add, month
    ctx, _ = family
    for on, label in (
        (date(2027, 1, 26), 'Republic Day'),
        (date(2027, 8, 15), 'Independence Day'),
        (date(2027, 10, 2), 'Gandhi Jayanti'),
        (date(2027, 1, 9), 'Second Saturday'),
        (date(2027, 1, 23), 'Fourth Saturday'),
        (date(2027, 1, 2), 'First Saturday'),
    ):
        add(ctx.db, ctx.user, OutgoingIn(label=label, amount='100', frequency='once',
            next_date=on, member_id=ctx.member_ids[0], confirmed=True))
    jan = {i.label: i.note for i in month(ctx.db, ctx.user, '2027-01', None).items}
    assert jan['Republic Day'] and 'bank holiday' in jan['Republic Day']
    assert jan['Second Saturday'] and 'bank holiday' in jan['Second Saturday']
    assert jan['Fourth Saturday'] and 'bank holiday' in jan['Fourth Saturday']
    assert jan['First Saturday'] is None
    aug = {i.label: i.note for i in month(ctx.db, ctx.user, '2027-08', None).items}
    assert aug['Independence Day'] and 'bank holiday' in aug['Independence Day']
    oct_ = {i.label: i.note for i in month(ctx.db, ctx.user, '2027-10', None).items}
    assert oct_['Gandhi Jayanti'] and 'bank holiday' in oct_['Gandhi Jayanti']


def test_typed_payment_has_id_and_delete_action_and_dedups_within_minute(family, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.models.mira import MiraOutgoing
    from app.services.mira import outgoings
    ctx, _ = family
    t0 = datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(outgoings, '_now', lambda: t0)
    body = outgoings.OutgoingIn(label='Club fee', amount='750', frequency='monthly',
        next_date=date(2027, 1, 10), member_id=ctx.member_ids[0], confirmed=True)
    first = outgoings.add(ctx.db, ctx.user, body)
    monkeypatch.setattr(outgoings, '_now', lambda: t0 + timedelta(seconds=30))
    second = outgoings.add(ctx.db, ctx.user, body)
    assert second.id == first.id
    assert len(list(ctx.db.scalars(select(MiraOutgoing).where(MiraOutgoing.user_id == ctx.user.id)))) == 1
    sheet = outgoings.month_sheet(ctx.db, ctx.user, month='2027-01')
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    row = rows_block.rows[0]
    assert row.actions and row.actions[0].do.id == str(first.id)
    assert row.actions[0].label == 'Delete Club fee'
    monkeypatch.setattr(outgoings, '_now', lambda: t0 + timedelta(seconds=61))
    third = outgoings.add(ctx.db, ctx.user, body)
    assert third.id != first.id


def test_deleting_typed_payment_removes_it_from_current_month(family, monkeypatch):
    from app.services.mira.outgoings import OutgoingIn, add, month, remove
    ctx, _ = family
    monkeypatch.setattr('app.services.mira.dates.today_ist', lambda: date(2027, 1, 15))
    row = add(ctx.db, ctx.user, OutgoingIn(label='Earlier payment', amount='900', frequency='monthly',
        next_date=date(2027, 1, 5), member_id=ctx.member_ids[0], confirmed=True))
    assert month(ctx.db, ctx.user, '2027-01', None).total == Decimal('900')
    remove(ctx.db, ctx.user, row.id)
    assert month(ctx.db, ctx.user, '2027-01', None).total == Decimal('0')


def test_property_cost_ending_after_due_day_counts_and_zero_or_closed_loan_has_no_instalment(family):
    from app.services.mira.outgoings import month
    from app.models.assets import Asset, AssetLiability, AssetOwner, LiabilityBalance, PropertyRecurringItem
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Flat', asset_class='real_estate', subtype='flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset)
    ctx.db.flush()
    zero_loan = AssetLiability(asset_id=asset.id, kind='home_loan', start_date=date(2026, 1, 5), emi=Decimal('15000'), tenure_months=120)
    closed_loan = AssetLiability(asset_id=asset.id, kind='top_up', start_date=date(2026, 1, 5), emi=Decimal('5000'), tenure_months=60, closed_on=date(2027, 1, 5))
    ctx.db.add_all([
        AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        zero_loan,
        closed_loan,
        PropertyRecurringItem(asset_id=asset.id, kind='maintenance', amount=Decimal('1200'),
            frequency='monthly', from_date=date(2026, 1, 5), to_date=date(2027, 1, 20)),
        PropertyRecurringItem(asset_id=asset.id, kind='repairs', amount=Decimal('500'),
            frequency='monthly', from_date=date(2026, 1, 5), to_date=date(2027, 1, 3)),
    ])
    ctx.db.flush()
    ctx.db.add(LiabilityBalance(liability_id=zero_loan.id, as_on=date(2027, 1, 1), outstanding=Decimal('0'), source='manual'))
    ctx.db.flush()
    assert month(ctx.db, ctx.user, '2027-01', None).total == Decimal('1200')


def test_a_second_delete_never_brings_months_back(family, monkeypatch):
    from app.services.mira.outgoings import OutgoingIn, add, month, month_sheet, remove
    ctx, _ = family
    monkeypatch.setattr('app.services.mira.dates.today_ist', lambda: date(2026, 12, 10))
    row = add(ctx.db, ctx.user, OutgoingIn(label='Old payment', amount='500', frequency='monthly',
        next_date=date(2026, 11, 5), member_id=ctx.member_ids[0], confirmed=True))
    remove(ctx.db, ctx.user, row.id)
    # The past month still shows what left, without a delete button.
    past = month_sheet(ctx.db, ctx.user, month='2026-11')
    past_rows = next(b for b in past.right if b.type == 'rows')
    assert '₹500' in past_rows.rows[0].label and past_rows.rows[0].actions is None
    monkeypatch.setattr('app.services.mira.dates.today_ist', lambda: date(2027, 3, 10))
    remove(ctx.db, ctx.user, row.id)
    assert [month(ctx.db, ctx.user, m, None).total for m in ('2026-11', '2026-12', '2027-01', '2027-02')] == [
        Decimal('500'), Decimal('0'), Decimal('0'), Decimal('0')]


def test_month_sheet_matches_j11_shape_and_groups_by_day(payments):
    from app.services.mira.outgoings import OutgoingIn, add, month_sheet
    ctx, _ = payments
    typed = add(ctx.db, ctx.user, OutgoingIn(
        label='Club fee', amount='500', frequency='once',
        next_date=date(2027, 2, 10), member_id=ctx.member_ids[0], confirmed=True,
    ))
    sheet = month_sheet(ctx.db, ctx.user, month='2027-02')
    assert sheet.subtitle == 'The whole family'
    assert sheet.left[0].type == 'figure' and sheet.left[0].value == '₹3,000'
    assert sheet.left[1].type == 'chart' and sheet.left[1].chart == 'month'
    assert len(sheet.left[1].points) == 28
    # 1 Feb 2027 is a Monday -> 0 leading blanks.
    assert sheet.left[1].points[0].y2 == '0'
    day_10_pt = next(p for p in sheet.left[1].points if p.x == '10')
    day_28_pt = next(p for p in sheet.left[1].points if p.x == '28')
    assert day_10_pt.tone == 'up' and day_10_pt.amount == '500'
    assert day_28_pt.tone == 'warn' and day_28_pt.amount == '2,500'

    assert sheet.right[0].type == 'missing'
    rows_block = sheet.right[1]
    assert rows_block.type == 'rows' and rows_block.style == 'checks'
    # Day 10, Day 28, and Not seen.
    assert len(rows_block.rows) == 3
    assert rows_block.rows[0].mark == 'ok' and rows_block.rows[0].mark_text == '1'
    assert rows_block.rows[0].actions and rows_block.rows[0].actions[0].do.id == str(typed.id)
    assert rows_block.rows[1].mark == 'ok' and rows_block.rows[1].mark_text == '2'
    assert rows_block.rows[1].actions is None  # SIPs have no delete button
    assert rows_block.rows[2].mark == 'nn'

    next_block = sheet.right[2]
    assert next_block.type == 'next' and next_block.style == 'foot'
    assert [item.label for item in next_block.items][-2:] == ['Add a payment', 'See March']
    assert next_block.items[-2].do.kind == 'focus'
    assert next_block.items[-1].do.kind == 'sheet' and next_block.items[-1].do.id == '2027-03'

    member_sheet = month_sheet(ctx.db, ctx.user, month='2027-02', member_id=ctx.member_ids[0])
    assert member_sheet.subtitle == 'Invented Member 0'


def test_a_child_stays_out_and_a_person_without_a_relationship_stays_in(payments):
    from app.models.enums import Relationship
    from app.models.user import HouseholdMember
    from app.services.mira.errors import MiraError
    from app.services.mira.outgoings import OutgoingIn, add, month
    ctx, _ = payments
    everyone = month(ctx.db, ctx.user, '2027-02', None)
    child, other = (ctx.db.get(HouseholdMember, mid) for mid in ctx.member_ids[:2])
    child.relationship, other.relationship = Relationship.CHILD, None
    ctx.db.flush()
    left = month(ctx.db, ctx.user, '2027-02', None)
    assert {i.member_id for i in everyone.items} == {child.id, other.id}
    assert {i.member_id for i in left.items} == {other.id}
    with pytest.raises(MiraError):
        month(ctx.db, ctx.user, '2027-02', child.id)
    with pytest.raises(MiraError):
        add(ctx.db, ctx.user, OutgoingIn(label='School', amount=Decimal('800'), frequency='monthly',
                                         next_date=date(2027, 2, 5), member_id=child.id, confirmed=True))
