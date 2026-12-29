from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import delete, event, select

from app.models.mira import MiraBriefing, MiraInvestigation, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
from test_money_map import TODAY, money_family, offline


def prices(db, scheme, first='100', last='97', *, end=TODAY):
    db.add_all([NavHistory(scheme_id=scheme.id, date=end-timedelta(days=1), nav=Decimal(first)),
                NavHistory(scheme_id=scheme.id, date=end, nav=Decimal(last))])


@pytest.fixture
def falling(money_family):
    ctx, funds, folios = money_family
    ctx.db.get(NavHistory, (funds[0].id, TODAY)).nav = Decimal('97')
    for i in range(5):
        scheme = Scheme(name=f'Invented Similar {i} Growth', amc_name='Invented AMC',
                        sebi_category=funds[0].sebi_category, plan_type='direct', option_kind='growth', family_key=f'peer-{i}')
        ctx.db.add(scheme)
        ctx.db.flush()
        prices(ctx.db, scheme, last='96.9')
    for name, last in (('Invented Nifty 50 Index Fund', '99.5'), ('Invented Nifty IT Index Fund', '96')):
        scheme = Scheme(name=name, amc_name='Invented AMC', sebi_category='Other Scheme - Index Funds',
                        plan_type='direct', option_kind='growth')
        ctx.db.add(scheme)
        ctx.db.flush()
        prices(ctx.db, scheme, last=last)
    ctx.db.add(MiraWorldEvent(kind='sector', title='Invented technology report',
        starts_at=datetime(2026, 12, 28, 10, tzinfo=timezone.utc),
        tags=[{'kind': 'sector', 'key': 'it_tech', 'foreign': False, 'main': True}],
        source_urls=[f'https://invented.invalid/{i}' for i in range(9)], moves_json=[]))
    ctx.db.flush()
    return ctx, funds, folios


def run(family, **kwargs):
    from app.services.mira.detective.recipes import Subject, investigate
    ctx, funds, _ = family
    return investigate(ctx, Subject(scheme_id=funds[0].id, **kwargs))


def test_fund_fell_with_its_sector(falling):
    from app.services.mira.skills.why_moved import WhyMovedIn, why_moved
    ctx, funds, _ = falling
    result = run(falling)
    assert [g.verdict for g in result.guesses[:3]] == ['x', 'x', 'ok']
    assert result.guesses[0].evidence['similar'] == Decimal('-3.1')
    assert result.guesses[1].evidence['market'] == Decimal('-0.5')
    assert result.guesses[2].evidence['moved'] == Decimal('-4')
    assert result.guesses[2].evidence['reports'] == 9
    assert result.open_points and result.sure_pct == 90
    answer = why_moved(ctx, WhyMovedIn(scheme_id=funds[0].id))
    assert [(b.type, getattr(b, 'style', getattr(b, 'chart', None))) for b in answer.blocks] == [('rows', 'timeline'), ('chart', 'sure')]
    assert answer.data_dates['nav'] == TODAY
    assert any(f.key == 'moved' and f.value == Decimal('-3') for f in answer.figures)
    assert '90.0%' in answer.blocks[1].plain


def test_fund_fell_alone_names_the_fund(falling):
    ctx, funds, _ = falling
    for scheme in ctx.db.scalars(select(Scheme).where(Scheme.family_key.like('peer-%'))):
        ctx.db.get(NavHistory, (scheme.id, TODAY)).nav = Decimal('100')
    ctx.db.flush()
    result = run(falling)
    assert result.guesses[0].verdict == 'ok'
    assert result.facts['fund'] == funds[0].name


def test_event_after_the_move_is_not_a_cause(falling):
    ctx, _, _ = falling
    row = ctx.db.scalar(select(MiraWorldEvent))
    row.starts_at = datetime(2026, 12, 30, 9, tzinfo=timezone.utc)
    ctx.db.flush()
    result = run(falling)
    assert result.guesses[2].evidence['reports'] == 0
    assert not result.event_before
    assert result.sure_pct == 90  # three ruled out, including own cash flows; still capped


def test_nothing_fits_says_cannot_tell(money_family):
    from app.services.mira.skills.why_moved import WhyMovedIn, why_moved
    ctx, funds, _ = money_family
    ctx.db.execute(delete(NavHistory))
    ctx.db.flush()
    result = run(money_family)
    assert result.noticed == 'sure.none' and not result.facts
    answer = why_moved(ctx, WhyMovedIn(scheme_id=funds[0].id))
    assert answer.figures == ()
    assert 'I cannot tell why this happened.' in answer.missing


def save_investigation(ctx, result):
    briefing = MiraBriefing(user_id=ctx.user.id, since=datetime(2026, 12, 28, tzinfo=timezone.utc),
                            until=datetime.combine(ctx.today, datetime.min.time(), timezone.utc))
    ctx.db.add(briefing)
    ctx.db.flush()
    row = MiraInvestigation(briefing_id=briefing.id, **result.storage())
    ctx.db.add(row)
    ctx.db.flush()
    return row


def test_yesterdays_wrong_guess_is_said_next_time(falling):
    from app.services.mira.detective.recipes import score_yesterday
    ctx, funds, _ = falling
    row = save_investigation(ctx, run(falling))
    tomorrow = TODAY + timedelta(days=1)
    ctx.db.add(NavHistory(scheme_id=funds[0].id, date=tomorrow, nav=Decimal('95')))
    sector = ctx.db.scalar(select(Scheme).where(Scheme.name == 'Invented Nifty IT Index Fund'))
    ctx.db.add(NavHistory(scheme_id=sector.id, date=tomorrow, nav=Decimal('100')))
    ctx.db.flush()
    assert score_yesterday(ctx.db, tomorrow) == 1
    assert row.later_result['supported'] is False
    next_ctx = replace(ctx, today=tomorrow)
    result = run((next_ctx, funds, ()))
    assert result.corrections[0].text == 'guess.was_wrong'
    assert result.corrections[0].old == 'guess.sector'
    save_investigation(next_ctx, result)  # B3, not investigate, owns persistence
    assert run((next_ctx, funds, ())).corrections == ()
    assert score_yesterday(ctx.db, tomorrow) == 0


def test_similar_funds_fewer_than_five_is_an_open_point(falling):
    ctx, _, _ = falling
    peer = ctx.db.scalar(select(Scheme).where(Scheme.family_key == 'peer-4'))
    peer.option_kind = 'idcw_payout'
    ctx.db.flush()
    result = run(falling)
    assert result.guesses[0].verdict == 'q'
    assert 'open.few_similar' in result.open_points


@pytest.mark.parametrize('case', ['duplicate', 'legacy', 'old_price', 'other_plan'])
def test_similar_funds_exclude_ineligible_rows(falling, case):
    ctx, funds, _ = falling
    peer = ctx.db.scalar(select(Scheme).where(Scheme.family_key == 'peer-4'))
    if case == 'duplicate':
        peer.family_key = 'peer-3'
    elif case == 'legacy':
        peer.name = 'Invented Institutional Growth'
    elif case == 'other_plan':
        peer.plan_type = 'regular'
    else:
        ctx.db.delete(ctx.db.get(NavHistory, (peer.id, TODAY)))
    ctx.db.flush()
    assert run(falling).guesses[0].verdict == 'q'


def test_money_is_checked_from_dated_personal_transactions_first(falling):
    from app.models.enums import TransactionType
    from app.models.transaction import Transaction
    ctx, _, folios = falling
    folio, imported = folios[0]
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.PURCHASE,
                           date=TODAY, amount=Decimal('194'), units=Decimal('2'), nav=Decimal('97')))
    ctx.db.flush()
    result = run(falling, member_id=ctx.member_ids[0])
    assert result.guesses[-1].text == 'guess.money'
    assert result.guesses[-1].verdict == 'ok'
    assert result.guesses[-1].evidence['new_money'] == Decimal('194')
    from app.services.mira.detective.recipes import Subject, investigate
    assert investigate(ctx, Subject(scheme_id=falling[1][1].id, member_id=ctx.member_ids[1])).guesses[-1].evidence['new_money'] == 0


def test_investigate_is_read_only(falling):
    ctx, _, _ = falling
    writes = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split()[0].upper() in {'INSERT', 'UPDATE', 'DELETE'}:
            writes.append(statement)
    event.listen(ctx.db.bind, 'before_cursor_execute', capture)
    try:
        run(falling)
    finally:
        event.remove(ctx.db.bind, 'before_cursor_execute', capture)
    assert not writes and not ctx.db.dirty and not ctx.db.new


@pytest.mark.parametrize('entry', ['investigate', 'skill'])
def test_foreign_family_and_missing_member_have_same_words(falling, entry):
    from app.services.mira.detective.recipes import Subject, investigate
    from app.services.mira.skills.why_moved import WhyMovedIn, why_moved
    ctx, funds, _ = falling
    user = User(phone_number='+919000000022', created_at=datetime.now(timezone.utc))
    ctx.db.add(user)
    ctx.db.flush()
    hidden = HouseholdMember(user_id=user.id, name='Invented Hidden', created_at=datetime.now(timezone.utc))
    ctx.db.add(hidden)
    ctx.db.flush()
    errors = []
    for mid in (hidden.id, uuid4()):
        with pytest.raises(MiraError) as error:
            if entry == 'skill':
                why_moved(ctx, WhyMovedIn(member_id=mid, scheme_id=funds[0].id))
            else:
                investigate(ctx, Subject(member_id=mid, scheme_id=funds[0].id))
        errors.append(error.value.message)
    assert errors[0] == errors[1]


def test_total_and_sector_recipes_use_the_scope(falling):
    from app.services.mira.detective.recipes import Subject, investigate
    ctx, _, _ = falling
    for subject in (Subject(kind='total'), Subject(kind='sector', sector='it_tech')):
        result = investigate(ctx, subject)
        assert result.facts['moved'] < 0
        assert result.as_of == TODAY
        assert result.guesses


@pytest.mark.parametrize('offset,statement,verdict', [(7, 29, 'x'), (8, 29, 'q'), (0, 19, 'q')])
def test_sip_checks_buy_window_and_statement_age(money_family, offset, statement, verdict):
    from app.services.mira.detective.recipes import Subject, investigate
    from app.models.enums import TransactionType
    from app.models.transaction import Transaction
    ctx, funds, folios = money_family
    folio, _ = folios[0]
    usual = date(2026, 12, 20)
    purchase = ctx.db.scalar(select(Transaction).where(Transaction.folio_id == folio.id))
    purchase.date = usual + timedelta(days=offset)
    purchase.type = TransactionType.PURCHASE_SIP
    folio.last_seen_as_of = date(2026, 12, statement)
    ctx.db.flush()
    result = investigate(ctx, Subject(kind='sip', scheme_id=funds[0].id, usual_date=usual))
    assert result.guesses[0].verdict == verdict


def test_single_fund_does_not_invent_other_funds_return(falling):
    from app.services.mira.skills.why_moved import WhyMovedIn, why_moved
    ctx, funds, _ = falling
    answer = why_moved(ctx, WhyMovedIn(member_id=ctx.member_ids[0], scheme_id=funds[0].id))
    assert not any(f.key == 'others' for f in answer.figures)


def test_opening_balance_money_uses_home_price_not_statement_cost(falling):
    from app.models.enums import TransactionType
    from app.models.transaction import Transaction
    ctx, _, folios = falling
    folio, imported = folios[0]
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.OPENING_BALANCE,
        date=TODAY, amount=Decimal('1'), units=Decimal('2'), nav=Decimal('1')))
    ctx.db.flush()
    assert run(falling).guesses[-1].evidence['new_money'] == Decimal('194')


def test_total_recipe_with_unpriced_fund_does_not_guess_zero(falling):
    from app.services.mira.detective.recipes import Subject, investigate
    ctx, funds, _ = falling
    ctx.db.execute(delete(NavHistory).where(NavHistory.scheme_id == funds[1].id))
    ctx.db.flush()
    answer = investigate(ctx, Subject(kind='sector', sector='it_tech'))
    assert answer.as_of == TODAY and answer.facts['moved'] < 0


def test_foreign_night_before_move_can_supply_reports(falling):
    from app.models.enums import AssetType
    from app.models.reference import SchemeHolding
    ctx, _, _ = falling
    for stock in ctx.db.scalars(select(SchemeHolding).where(SchemeHolding.isin.is_not(None))):
        stock.asset_type = AssetType.EQUITY_INTERNATIONAL
    scheme = Scheme(name='Invented US Nasdaq 100 Index Fund', amc_name='Invented AMC',
                    sebi_category='Other Scheme - Index Funds', option_kind='growth')
    ctx.db.add(scheme)
    ctx.db.flush()
    prices(ctx.db, scheme, last='96')
    row = ctx.db.scalar(select(MiraWorldEvent))
    row.starts_at = datetime(2026, 12, 29, 2, tzinfo=timezone.utc)
    row.tags = [{**row.tags[0], 'foreign': True}]
    ctx.db.flush()
    result = run(falling)
    foreign = next(g for g in result.guesses if g.evidence.get('proxy') == 'US index funds')
    assert foreign.verdict == 'ok' and foreign.evidence['reports'] == 9
    assert result.event_before


def test_fund_figures_name_its_owner_in_family_scope(falling):
    from app.services.mira.skills.why_moved import WhyMovedIn, why_moved
    ctx, funds, _ = falling
    answer = why_moved(ctx, WhyMovedIn(scheme_id=funds[0].id))
    assert all(f.owner == 'Invented Member 0' for f in answer.figures if f.key in {'moved', 'new_money', 'affected'})


def test_sip_dates_are_statement_dates(money_family):
    from app.services.mira.skills.why_moved import WhyMovedIn, why_moved
    ctx, funds, _ = money_family
    answer = why_moved(ctx, WhyMovedIn(kind='sip', scheme_id=funds[0].id, usual_date=date(2026, 12, 20)))
    assert answer.data_dates == {'statement': TODAY}
