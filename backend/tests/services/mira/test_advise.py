"""The suggestion answers: who gets them, what is asked first, and what stands on the screen."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

import pytest
from sqlalchemy import select

from app.models.mira import MiraSuggestion
from app.services.mira import advise as mod
from app.services.mira.guards import guard_blocks
from app.services.mira.resolve import Slots
from app.services.mira.skills.base import SkillContext
from app.services.mira.templates import say
from app.services.mira.worth_a_look import Look, SortedFund, SortListResult
from app.services.mira.schemas import Open
from test_suggest_buy import TODAY, _add_fund, _enable_flags, _make_family
from test_suggest_stop import _make_holding, _seed_tax_rule

PAGE = SimpleNamespace(scheme_id=None)


@pytest.fixture(autouse=True)
def small_groups_count(monkeypatch):
    monkeypatch.setattr('app.services.mira.suggest_buy.peer_minimum', lambda db, on=None: 1)


def searchable(db, scheme):
    db.get(mod.ExploreFundMetrics, scheme.id).search_key = scheme.name.casefold()
    db.flush()
    return scheme


def ctx_for(db, user, member, language='en'):
    return SkillContext(db=db, user=user, member_ids=[member.id], member_label=member.name, today=TODAY, language=language)


def ask(ctx, text, **kwargs):
    return mod.advise(ctx, text, PAGE, kwargs.pop('slots', Slots()), **kwargs)


def texts(answer):
    return [b.text for b in answer.blocks if b.type == 'sentence']


def test_without_the_switch_nothing_is_suggested(db_session):
    user, member = _make_family(db_session, '+919000000601')
    _add_fund(db_session, code='600001', name='Fit Fund - Direct - Growth')
    ctx = ctx_for(db_session, user, member)
    assert ask(ctx, 'Where should my next ₹10,000 go?') is None and ask(ctx, 'What should I look at?') is None
    assert mod.sort_request(ctx, 'best flexi cap funds') is None            # a judgement
    assert mod.sort_request(ctx, 'cheapest flexi cap funds')[1] == 'cost'   # a fact
    assert not db_session.scalars(select(MiraSuggestion)).all()


@pytest.mark.parametrize('language,text', [('en', 'Where should my next ₹10,000 go?'), ('hi', '₹10,000 कहाँ लगाऊँ?'),
                                           ('en', 'I want to invest 10000, which fund?')])
def test_an_amount_gives_picks_with_reasons_risks_and_reactions(db_session, language, text):
    _enable_flags(db_session)
    user, member = _make_family(db_session, '+919000000602')
    _add_fund(db_session, code='600002', name='First Fund - Direct - Growth', score=Decimal('90'))
    _add_fund(db_session, code='600003', name='Second Fund - Direct - Growth', score=Decimal('80'))
    answer = ask(ctx_for(db_session, user, member, language), text)
    cards = answer.blocks[0]
    assert cards.style == 'cards' and cards.rows[0].label.startswith('1. First Fund') and cards.rows[0].sub
    assert say('suggest.first', language) in texts(answer) and answer.test_version and guard_blocks(answer.blocks)
    pills = next(b for b in answer.blocks if b.type == 'next' and b.style == 'pills').items
    assert [p.do.kind for p in pills] == ['ask', 'react', 'react']
    row = db_session.get(MiraSuggestion, UUID(pills[1].do.id))
    assert row.user_id == user.id and row.scheme_id == db_session.scalar(select(mod.ExploreFundMetrics.scheme_id).where(
        mod.ExploreFundMetrics.name.startswith('First')))
    (option,) = answer.options
    shown = mod.said_rows(option['key'])[0].rows
    assert option['label'] == pills[0].label and len(shown) == 2 and all(r.sub for r in shown)


def test_the_amount_is_asked_first_and_a_named_fund_is_not_judged(db_session):
    _enable_flags(db_session)
    user, member = _make_family(db_session, '+919000000603')
    fund = searchable(db_session, _add_fund(db_session, code='600004', name='Zebra Flexi Cap - Direct - Growth'))
    ctx = ctx_for(db_session, user, member)
    first = ask(ctx, 'Which fund should I buy?')
    assert (first.ask, first.keep) == ('ask.how_much', mod.BUY) and texts(first) == [say('ask.how_much', 'en')]
    assert ask(ctx, '10000', slots=Slots(amount=Decimal('10000')), keep=mod.BUY).blocks[0].style == 'cards'
    assert fund and ask(ctx, 'Should I buy Zebra Flexi Cap?') is None


def test_stop_names_reasons_costs_and_gentle_steps(db_session):
    _enable_flags(db_session, scores_on=False)
    _seed_tax_rule(db_session)
    user, member, scheme = _make_holding(db_session, '+919000000604', buy_date=date(2023, 12, 22), ter=Decimal('1.30'), ret_3y=Decimal('6'))
    answer = ask(ctx_for(db_session, user, member), 'Should I stop my Nova SIP?')
    assert texts(answer)[0] == say('suggest.elsewhere', 'en')
    styles = [b.style for b in answer.blocks if b.type == 'rows']
    assert styles[0] == 'timeline' and 'steps' in styles and answer.fund == str(scheme.id)
    assert answer.blocks[-1].check == say('suggest.foot.stop', 'en') and guard_blocks(answer.blocks)


def test_one_reason_gives_the_facts_and_no_opinion(db_session):
    _enable_flags(db_session, scores_on=False)
    _seed_tax_rule(db_session)
    user, member, _ = _make_holding(db_session, '+919000000605', buy_date=date(2025, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('16'))
    answer = ask(ctx_for(db_session, user, member), 'Should I sell Nova Flexi Cap?')
    assert texts(answer)[0] == say('guard.no_advice', 'en') and say('suggest.elsewhere', 'en') not in texts(answer)


def test_stop_without_a_fund_asks_and_a_fund_nobody_holds_gets_the_standard_line(db_session):
    _enable_flags(db_session)
    user, member = _make_family(db_session, '+919000000606')
    searchable(db_session, _add_fund(db_session, code='600005', name='Zebra Flexi Cap - Direct - Growth'))
    ctx = ctx_for(db_session, user, member)
    first = ask(ctx, 'Should I stop my SIP?')
    assert (first.ask, first.keep) == ('ask.which_fund', mod.STOP)
    assert ask(ctx, 'Should I stop Zebra Flexi Cap?') is None
    assert ask(ctx, 'Zebra Flexi Cap', keep=mod.STOP) is None


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_what_to_look_at_is_a_ranked_list(db_session, monkeypatch, language):
    _enable_flags(db_session)
    user, member = _make_family(db_session, '+919000000607')
    looks = [Look('look.own_limit', {'sector': 'IT', 'limit': '20%', 'share': '18.4%'}, Decimal(9), Open(kind='open', href='/x')),
             Look('look.behind', {'fund': 'Nova', 'value': '11.8%', 'category_value': '12.9%'}, Decimal(5))]
    monkeypatch.setattr(mod, 'worth_a_look', lambda ctx: looks)
    answer = ask(ctx_for(db_session, user, member, language), 'What should I look at?')
    rows = answer.blocks[1].rows
    assert rows[0].label.startswith('1. IT') and '18.4%' in rows[0].sub and rows[0].actions and rows[1].actions is None
    monkeypatch.setattr(mod, 'worth_a_look', lambda ctx: looks[:1])
    assert texts(ask(ctx_for(db_session, user, member, language), 'What should I look at?')) == [say('look.title_one', language)]


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_a_sorted_list_says_by_what_and_its_buttons_come_back(db_session, monkeypatch, language):
    user, member = _make_family(db_session, '+919000000608')
    _add_fund(db_session, code='600006', name='Cedar Large Cap', category='Equity Scheme - Large Cap Fund', cat_raw='Equity Scheme - Large Cap Fund')
    ctx = ctx_for(db_session, user, member, language)
    fund = lambda name, value, **k: SortedFund(None, name, value, 'pct', TODAY, k.get('overlap'), k.get('held', False))
    monkeypatch.setattr(mod, 'sort_list', lambda ctx, category, by: SortListResult(category, by, TODAY, 31, (
        fund('Cedar', Decimal('16.9'), overlap=Decimal('58')), fund('Orbit', Decimal('16.1'), held=True), fund('Blank', None)),
        f'look.order.{by}', ()))
    category, by = mod.sort_request(ctx, 'top 3 large cap funds?')
    answer = mod.sorted_answer(ctx, category, by)
    assert by is None and '31' in texts(answer)[0] and not answer.test_version
    rows = next(b for b in answer.blocks if b.type == 'rows').rows
    assert [r.label for r in rows] == ['1. Cedar', '2. Orbit'] and '58.0%' in rows[0].sub and rows[1].sub == say('look.sort.held', language)
    pills = next(b for b in answer.blocks if b.type == 'next' and b.style == 'pills').items
    assert [mod.sort_request(ctx, p.do.text) for p in pills] == [(category, 'cost'), (category, 'smaller_falls')]
    assert [(o['label'], o['key']) for o in answer.options] == [(p.do.text, [category, by]) for p, by in zip(pills, ('cost', 'smaller_falls'))]
    default = mod.sorted_answer(ctx, category, 'return_5y')
    assert guard_blocks(default.blocks) and say('look.order.return_5y', language) in texts(default)


@pytest.mark.parametrize('text', ['top funds in my portfolio', 'my cheapest large cap fund', 'large cap funds', 'top sectors',
                                  'Which of our large cap funds has the highest return?', 'What is a large cap fund?',
                                  'What are the 5 year returns of Orbit Large Cap Fund?', 'What are the top holdings of Orbit Large Cap Fund?',
                                  "What are Bela's 5 year returns in large cap funds?", 'Is the expense ratio low for Orbit Large Cap Fund? How cheap is this fund?',
                                  'top large cap funds to buy now', 'top sector in large cap funds'])
def test_questions_about_own_money_are_not_a_sorted_list(db_session, text):
    user, member = _make_family(db_session, '+919000000609')
    _add_fund(db_session, code='600007', name='Cedar Large Cap', category='Equity Scheme - Large Cap Fund', cat_raw='Equity Scheme - Large Cap Fund')
    assert mod.sort_request(ctx_for(db_session, user, member), text) is None


def test_only_open_questions_look_around():
    assert all(mod.looks_around(t) for t in ('What needs my attention?', 'Anything worth a look?', 'What should I look at?', 'kis par dhyan dena chahiye?', 'मुझे किस पर ध्यान देना चाहिए?'))
    assert not any(mod.looks_around(t) for t in ('Look at Nova fund', 'Show my SIPs', 'Look at ₹5,000', 'Look at my nominees',
                   'Which stocks stand out in my holdings?', 'When did I last look at this', 'Mera dhyan SIP date par hai, kab hai'))


@pytest.mark.parametrize('text,value', [('invest 10000 now', 10000), ('1,50,000 for a fund', 150000), ('from 2027 on', None),
                                        ('for 120 months', None), ('₹5 lakh', 500000), ('12.5% more', None),
    ('₹5-10 lakh', None), ('5 to 10 lakh', None), ('invest 1 00 000 where should i', None), ('2 aur aadha lakh', 250000),
    ('I have 2 lakh and 30 thousand', None), ('I earn 50000, where should I invest 10000?', None), ('10 thousand crore', None),
    ('one hundred twenty thousand', None), ('twenty thousand for 5 years', 20000), ('where should I put ₹10,000 in 2027', 10000),
    ('dedh lakh kahan lagau', 150000), ('१०,००० कहाँ लगाऊँ', 10000), ('50 हजार 5 साल के लिए', 50000), ('₹1 lakh 50 thousand', 150000),
    ('invest 10000 in 3 funds', 10000), ('₹0 to invest', None)])
def test_a_bare_number_is_money_but_a_year_is_not(text, value):
    assert mod._amount(text) == value


@pytest.mark.parametrize('text', ['top 3 large cap funds?', 'Show me the cheapest large cap funds', 'which large cap fund has the lowest expense ratio?',
                                  'सबसे सस्ते लार्ज कैप फंड दिखाओ', 'sabse saste large cap fund kaun se hain'])
def test_plain_wishes_for_a_list_are_understood(db_session, text):
    user, member = _make_family(db_session, '+919000000610')
    _add_fund(db_session, code='600008', name='Cedar Large Cap', category='Equity Scheme - Large Cap Fund', cat_raw='Equity Scheme - Large Cap Fund')
    assert mod.sort_request(ctx_for(db_session, user, member), text)
