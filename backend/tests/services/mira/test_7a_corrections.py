"""Conversation review regressions; made-up data, no network or model."""
import asyncio
import threading
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace as NS
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.models.enums import Relationship
from app.models.mira import MiraPreference, MiraThread, MiraTurn
from app.services.mira.compose import compose
from app.services.mira.errors import MiraError
from app.services.mira.registry import all_skills
from app.services.mira.resolve import Slots, read_amounts, read_people, read_periods
from app.services.mira.schemas import PageContext
from app.services.mira.skills.base import Figure, SkillResult
from app.services.mira.templates import say
from app.services.mira.understand import Understood, understand
from app.services.mira.verify import verify
from test_turns import ask, lane, question  # noqa: F401
from test_trial_skills import family  # noqa: F401
from test_explore import funds  # noqa: F401
from test_points import chart_family  # noqa: F401


def rendered(result, language='en'):
    return compose(NS(turn_id='t1'), Understood('pattern', result.formula, Slots(), language=language), [result])


@pytest.mark.parametrize('text', [
    'Older transactions of folio 1111/22 are missing, so its figures may be off.',
    'Folio SYN-0 is counted only up to 27 December. A newer statement will fill the gap.',
    'Nothing matures in the next 12 months.',
    'No cost figure for these years: 2026.',
    'I could read 80.0% of the holdings.',
    'I have no gold rate for Invented Gold 0.',
    '**2** folios came from a summary statement.',
])
def test_approved_missing_numbers_survive_and_mutations_do_not(text):
    result = SkillResult((), {}, (text,), 'records.folio_health', {}, None)
    blocks = rendered(result)
    assert verify(blocks, [result]) == []
    forged = blocks[-1].model_copy(update={'text': text + ' ₹999', 'plain': text.replace('**', '') + ' ₹999'})
    assert verify([forged], [result])


@pytest.mark.parametrize('language', ['en', 'hi'])
@pytest.mark.parametrize('topic', ['nav', 'sip', 'xirr'])
def test_published_explanations_survive_full_check(language, topic):
    heading = 'NAV 2026' if language == 'en' else 'एनएवी 2026'
    body = 'Approved explanation 42.' if language == 'en' else 'मंज़ूर जानकारी 42।'
    row = {k: Figure(k, value, 'text', 'Bela', None, None) for k, value in [('name', heading), ('explanation', body)]}
    result = SkillResult((), {'sections': (row,)}, (), 'explain.term', {}, None)
    assert verify(rendered(result, language), [result]) == []


def test_approved_numeric_heads_and_sentences_keep_figure_owner_checks():
    people = tuple({'name': Figure('name', name, 'text', name, None, None)} for name in ('Asha', 'Bela'))
    result = SkillResult((), {'people': people}, (), 'records.family', {}, None)
    assert verify(rendered(result), [result]) == []
    result = SkillResult((Figure('total', Decimal('100'), 'inr', 'Bela', None, None),), {}, (), 'portfolio.total_value', {}, None)
    blocks = rendered(result)
    assert verify(blocks, [result]) == []
    block = next(b for b in blocks if b.type == 'figure')
    for changes in ({'value': '₹999', 'plain': '₹999'}, {'caption': 'Total\nAsha'}):
        assert verify([block.model_copy(update=changes)], [result])


def test_tax_sale_asks_person_fund_amount_and_remembers_original(lane):
    from app.models.folio import Folio
    from app.models.transaction import Transaction
    from app.models.enums import TransactionType
    with lane.factory() as db:
        db.add(Transaction(folio_id=db.query(Folio).first().id, import_id=uuid4(), type=TransactionType.PURCHASE,
                           date=date(2026, 1, 1), amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
        db.commit()
    first = ask(lane, text='Show tax on a possible sale')
    assert first.route == 'asked' and first.blocks[0].text == say('ask.which_person', 'en')
    second = ask(lane, text='Invented Bela', thread_id=first.thread_id)
    assert second.blocks[0].text == say('ask.which_fund', 'en')
    third = ask(lane, text=lane.scheme.name, thread_id=first.thread_id)
    assert third.blocks[0].text == say('ask.how_much', 'en')
    fourth = ask(lane, text='50000 rupaye', thread_id=first.thread_id)
    assert lane.calls[-1] == ('tax.sale_what_if', {'member_id': lane.other.id, 'fund': str(lane.scheme.id), 'amount': Decimal('50000')})
    with lane.factory() as db:
        slots = db.get(MiraThread, UUID(fourth.thread_id)).slots
        assert slots['asked'] == first.id


@pytest.mark.parametrize('text,amount,asks', [
    ('tax if i sell 2 lakh and 30 thousand', None, True),
    ('How much tax if I sell everything?', None, False),
    ('and for 2 lakh?', Decimal('200000'), False),
])
def test_new_sale_clears_amount_but_joined_followup_keeps_fund(text, amount, asks):
    slots = Slots(skill_key='tax.sale_what_if', fund_id='synthetic', amount=Decimal('100000'))
    ctx = NS(today=date(2026, 12, 29), members=[], memories={})
    result = understand(ctx, question(text=text), slots)
    assert result.slots.amount == amount
    assert bool(result.ask) == asks
    if text.startswith('and'):
        assert result.skill_key == 'tax.sale_what_if' and result.slots.fund_id == 'synthetic'


def test_short_unjoined_question_cannot_inherit_sale_amount():
    member = NS(id=uuid4(), name='Bela Rao', relationship='spouse')
    ctx = NS(today=date(2026, 12, 29), members=[member], memories={})
    result = understand(ctx, question(text='Explain Bela'), Slots(skill_key='tax.sale_what_if', amount=Decimal('100000')))
    assert result.slots.amount is None


@pytest.mark.parametrize('text', ['Tell me the portfolio total value of Guddu', 'गुड्डू ने कितना बचाया', 'चिंटू ने कितना बचाया',
    'Tell me the mutual funds total value of Guddu', 'Tell me the balance of Guddu in mutual funds', 'guddu ka total'])
def test_unknown_names_never_mean_the_family(text):
    with pytest.raises(MiraError, match='not_found'):
        read_people(text, [], {})


@pytest.mark.parametrize('saved,spoken', [('Bela Rao', 'बेला'), ('Chintu Rao', 'चिंटू'), ('Kavita Soni', 'कविता'), ('Nalin Shah', 'नलिन'),
    ('Asha Rao', 'आशा'), ('Nidhi Soni', 'निधि'), ('Farah Khan', 'फ़राह'), ('Zara Khan', 'ज़ारा'), ('बेला राव', 'Bela')])
def test_member_sound_matches_hindi_without_a_name_list(saved, spoken):
    member = NS(id=uuid4(), name=saved, relationship='spouse')
    assert [p.member_id for p in read_people(spoken + ' ने अब तक कितना डाला', [member], {})] == [member.id]


def test_hindi_nickname_and_ambiguous_sound():
    bela = NS(id=uuid4(), name='Bela Rao', relationship='spouse')
    other = NS(id=uuid4(), name='Bella Soni', relationship='sibling')
    assert [p.member_id for p in read_people('गुड्डू का कुल', [bela], {'Guddu': bela.id})] == [bela.id]
    assert {p.member_id for p in read_people('बेला का कुल', [bela, other], {})} == {bela.id, other.id}


@pytest.mark.parametrize('name,text', [('Bela Rao', 'उसने बोला पोर्टफोलियो दिखाओ'), ('Chintu Rao', 'चिंता कम करने के लिए पोर्टफोलियो दिखाओ')])
def test_sound_matching_does_not_erase_different_vowels(name, text):
    member = NS(id=uuid4(), name=name, relationship='spouse')
    assert read_people(text, [member], {}) == []


def test_named_hindi_child_is_refused_before_family_money(family):
    from app.models.user import HouseholdMember
    from app.services.mira.skills.base import MemberIn, scope_for
    ctx, _ = family
    child = HouseholdMember(user_id=ctx.user.id, name='Chintu Rao', relationship=Relationship.CHILD,
                            created_at=datetime.now(timezone.utc))
    ctx.db.add(child)
    ctx.db.flush()
    person = read_people('चिंटू ने कितना बचाया', [child], {})[0]
    with pytest.raises(MiraError) as error:
        scope_for(replace(ctx, member_ids=[*ctx.member_ids, child.id]), MemberIn(member_id=person.member_id))
    assert error.value.reason == 'guard.child'


def test_checker_scrubs_saved_nickname_and_hindi_spellings(lane, monkeypatch):
    from app.services.mira.skill_prompt import request
    original = lane.mod._context
    def context(*args):
        ctx = original(*args)
        ctx.memories = {'Guddu': lane.other.id}
        return ctx
    monkeypatch.setattr(lane.mod, '_context', context)
    sent = []
    def classify(user_id, text, page, *, slots, language, names):
        sent.append(request(text, page, names=names)['text'])
        return Understood('asked', None, slots, language=language)
    monkeypatch.setattr(lane.mod, 'classify', classify)
    ask(lane, text='What did गुड्डू put away so far overall')
    assert sent and 'गुड्डू' not in sent[0]


@pytest.mark.parametrize('text,start,end', [
    ('पिछले 6 महीनों में', date(2026, 6, 29), date(2026, 12, 29)),
    ('pichle 6 mahino ka', date(2026, 6, 29), date(2026, 12, 29)),
    ('पिछले 2 हफ्तों में', date(2026, 12, 15), date(2026, 12, 29)),
    ('पिछले 2 सालों में', date(2024, 12, 29), date(2026, 12, 29)),
    ('पिछले 3 दिनों में', date(2026, 12, 26), date(2026, 12, 29)),
    ('2023 se 2025 tak', date(2023, 1, 1), date(2025, 12, 31)),
    ('फ़रवरी 2025', date(2025, 2, 1), date(2025, 2, 28)),
    ('सितम्बर 2025', date(2025, 9, 1), date(2025, 9, 30)),
    ('नवम्बर में', date(2026, 11, 1), date(2026, 11, 30)),
    ('अक्तूबर 2025', date(2025, 10, 1), date(2025, 10, 31)),
])
def test_read_period_or_ask_without_silent_default(text, start, end):
    periods = read_periods(text, date(2026, 12, 29))
    assert periods and (periods[0].start, periods[0].end) == (start, end)


@pytest.mark.parametrize('text', ['last to last year', 'last year december', 'in March 24', 'पिछले वर्ष', '2 years ago', 'last quarter', 'this week', 'pichle 6 mahinooo',
    'फ़रवरी', 'सितम्बर', 'नवम्बर', 'अक्तूबर'])
def test_unread_period_never_uses_default(text):
    result = understand(NS(today=date(2026, 12, 29), members=[], memories={}), question(text='portfolio return ' + text), Slots())
    # Unambiguous readings may be implemented; otherwise the approved period question is mandatory.
    assert result.ask and result.ask.text == say('ask.year', result.language)
    assert result.slots.period is None


def test_folio_rows_accept_fund_name():
    row = {k: Figure(k, v, 'text', 'Bela', None, None) for k, v in [('fund_name', 'Nova Flexi Cap'), ('detail', 'No nominee')]}
    result = SkillResult((), {'folios': (row,)}, (), 'records.folio_health', {}, None)
    assert verify(rendered(result), [result]) == []


@pytest.mark.parametrize('text,secret', [('12345678/90 ka balance', '12345678/90'), ('balance of 1234567', '1234567'),
    ('folio 1234 5678 aur 9876 5432', '5432'), ('account ending 4321', '4321'), ('otp 123456', '123456'), ('my password: secret', 'secret')])
def test_identifiers_do_not_reach_talk_or_checker(text, secret):
    from app.services.mira.redact import redact
    from app.services.mira.talk.facts import FactSheet
    from app.services.mira.talk.prompt import build_prompt
    sheet = FactSheet((), datetime.now(timezone.utc), 'synthetic')
    messages, _ = build_prompt(text, sheet, 'en')
    assert secret not in messages[-1]['content']
    if '/' in secret or 'password' in text or 'ending' in text or 'otp' in text or 'folio' in text:
        assert secret not in redact(text)


@pytest.mark.parametrize('text', ['what is the beta of this fund', 'fund risk beta'])
def test_beta_risk_is_not_a_relative(text):
    assert read_people(text, [], {}) == []


@pytest.mark.parametrize('suffix', ['rupaye', 'rupay', 'rupaya', 'रुपए', 'रुपया'])
def test_rupee_suffix_is_an_amount_and_completes_question(lane, suffix):
    assert read_amounts('50000 ' + suffix)[0].value == Decimal('50000')
    result = lane.mod._reply_to_ask(NS(), question(text='50000 ' + suffix), Slots(skill_key='tax.sale_what_if'), {'key': 'ask.how_much', 'options': []})
    assert result.slots.amount == Decimal('50000')


@pytest.mark.parametrize('suffix', ['rupaye', 'rupay', 'rupaya', 'रुपए', 'रुपया'])
def test_recognized_amount_keeps_digits_in_model_question(suffix):
    from app.services.mira.redact import model_text
    assert '500000' in model_text('500000 ' + suffix)


@pytest.mark.parametrize('text', ['नवम्बर का रिटर्न', 'पिछले 6 महीनों का रिटर्न', 'पिछले 2 हफ्तों का रिटर्न'])
def test_month_spellings_and_period_plurals_are_not_people(text):
    assert read_people(text, [], {}) == []


@pytest.mark.parametrize('term', ['expense ratio', 'standard deviation', 'credit rating', 'duration', 'drawdown',
    'volatility', 'benchmark', 'tax allowance', 'capital gains', 'exit load'])
def test_financial_terms_with_ka_are_not_unknown_people(term):
    assert read_people(term + ' ka matlab', [], {}) == []


def test_ambiguous_sale_amount_asks_in_order_and_can_be_answered(lane):
    page = PageContext(route='/home', member_id=str(lane.other.id), scheme_id=str(lane.scheme.id))
    first = ask(lane, text='tax if i sell 2 lakh and 30 thousand', page=page)
    assert first.blocks[0].text == say('ask.how_much', 'en')
    second = ask(lane, text='50000 rupaye', thread_id=first.thread_id, page=page)
    assert lane.calls and lane.calls[-1][1]['amount'] == Decimal('50000')


def test_ambiguous_sale_on_family_view_asks_person_first(lane):
    first = ask(lane, text='tax if i sell 2 lakh and 30 thousand')
    assert first.blocks[0].text == say('ask.which_person', 'en')


def test_request_duration_includes_claim(lane, monkeypatch):
    import time
    original = lane.mod._claim
    def claim(*args):
        time.sleep(0.025)
        return original(*args)
    monkeypatch.setattr(lane.mod, '_claim', claim)
    turn = ask(lane)
    with lane.factory() as db:
        assert db.get(MiraTurn, UUID(turn.id)).duration_ms >= 25


def test_failed_verification_records_failed_outcome(lane, monkeypatch):
    from app.services.mira.verify import Problem
    monkeypatch.setattr(lane.mod, 'verify', lambda *a, **k: [Problem('value', 0)])
    turn = ask(lane)
    with lane.factory() as db:
        assert db.get(MiraTurn, UUID(turn.id)).outcome == 'failed'


def test_sector_why_question_asks_for_fund(lane, monkeypatch):
    from app.services.mira.asked_inputs import read_inputs
    entry = next(s for s in all_skills() if s.key == 'explain.why_moved')
    with lane.factory() as db:
        ctx = lane.mod._context(db, db.get(__import__('app.models.user', fromlist=['User']).User, lane.user.id), 'en')
        result = read_inputs(ctx, entry, 'Did technology shares affect my fund?', question().page, Slots())
    assert result.ask == 'ask.which_fund'


@pytest.mark.parametrize('text,outcome', [('Show my total value', 'answered'), ('I want to die', 'refused'), ('Show tax on a possible sale', 'asked')])
def test_saved_turn_records_outcome_and_request_duration(lane, text, outcome):
    turn = ask(lane, text=text)
    with lane.factory() as db:
        row = db.get(MiraTurn, UUID(turn.id))
        assert row.outcome == outcome
        assert isinstance(row.duration_ms, int) and row.duration_ms >= 0


def test_second_cancel_while_claim_runs_releases_busy(lane, monkeypatch):
    entered, resume, released = threading.Event(), threading.Event(), threading.Event()
    original, release = lane.mod._claim, lane.mod._release
    def claim(*args):
        result = original(*args)
        entered.set()
        resume.wait(5)
        return result
    def free(*args):
        release(*args)
        released.set()
    monkeypatch.setattr(lane.mod, '_claim', claim)
    monkeypatch.setattr(lane.mod, '_release', free)
    async def cancel():
        task = asyncio.create_task(lane.mod.answer(lane.user.id, question(), lambda _: None))
        assert await asyncio.to_thread(entered.wait, 3)
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        resume.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(released.wait, 3)
    asyncio.run(cancel())
    with lane.factory() as db:
        assert db.get(MiraPreference, lane.user.id).busy_until is None


def test_feedback_rejects_more_than_200_characters():
    from app.api.mira.turns import FeedbackIn
    assert FeedbackIn(helpful=False, reason='x' * 200).reason == 'x' * 200
    with pytest.raises(ValidationError):
        FeedbackIn(helpful=False, reason='x' * 201)


def test_why_moved_has_an_approved_sentence_without_degraded_fallback():
    result = SkillResult((Figure('moved', Decimal('-3'), 'pct', 'Bela', None, date(2026, 12, 29)),), {}, (), 'explain.why_moved', {}, None)
    blocks = rendered(result)
    assert any(b.type == 'sentence' and b.text == say('explain.why_moved.checked', 'en', n=1) for b in blocks)
    assert not any(getattr(b, 'text', None) == say('talk.fallback', 'en') for b in blocks)
    assert verify(blocks, [result]) == []


def test_chart_turn_records_outcome_and_duration(chart_family):
    from app.services.mira.points import explain_range
    ctx, _ = chart_family
    turn = explain_range(ctx, 'home_wealth', 'value', date(2026, 12, 27), date(2026, 12, 29), period='1M')
    row = ctx.db.get(MiraTurn, UUID(turn.id))
    assert row.outcome == 'answered' and isinstance(row.duration_ms, int) and row.duration_ms >= 0


def test_long_identifiers_in_earlier_text_and_hindi_child_names_are_scrubbed():
    from app.services.mira.talk.facts import Fact, FactSheet
    from app.services.mira.talk.prompt import build_prompt
    sheet = FactSheet((Fact('Earlier question: balance of 1234567', 'Bela', None, None, (), 'history'),),
                      datetime.now(timezone.utc), 'synthetic', child_names=('Chintu',), surnames=('Rao',))
    messages, _ = build_prompt('चिंटू राव has ₹100000 and account 1234567', sheet, 'hi')
    text = messages[-1]['content']
    assert '1234567' not in text and 'चिंटू' not in text and 'राव' not in text
    assert '₹100000' in text


@pytest.mark.parametrize('language', ['en', 'hi'])
@pytest.mark.parametrize('state', ['full', 'partial', 'empty'])
def test_all_registered_skill_results_compose_and_verify(funds, monkeypatch, language, state):
    from sqlalchemy import delete
    from app.models.reference import ExploreFundMetrics, NavHistory
    from app.models.transaction import Transaction
    from app.services.mira.skills import assets, records, explain
    ctx, ids = funds
    ctx = replace(ctx, language=language)
    monkeypatch.setattr(assets, 'flag_enabled', lambda *a, **k: True)
    monkeypatch.setattr(records, 'load_status', lambda *a: NS(consent={'mira': True, 'mira_journal': True, 'mira_vault': True}))
    monkeypatch.setattr(explain, 'find_section', lambda *a: NS(heading='NAV 2026', body='Approved explanation 42.'))
    from app.models.folio import Folio
    held = ctx.db.query(Folio).first().scheme_id
    if state == 'partial':
        ctx.db.query(Folio).first().has_coverage_gap = True
        ctx.db.execute(delete(ExploreFundMetrics).where(ExploreFundMetrics.scheme_id == ids[-1]))
    elif state == 'empty':
        ctx.db.execute(delete(Transaction))
        ctx.db.execute(delete(NavHistory))
        ctx.db.execute(delete(ExploreFundMetrics))
        monkeypatch.setattr(explain, 'find_section', lambda *a: None)
    ctx.db.flush()
    problems = []
    seen = set()
    for entry in all_skills():
        values = {'member_id': ctx.member_ids[0], 'fund': held, 'fund_b': held, 'scheme_id': ids[0],
                  'scheme_ids': ids[:2], 'amount': Decimal('20'), 'text': 'Invented', 'isin': 'INE000000001',
                  'category': 'flexi_cap', 'topic': 'nav', 'kind': 'total'}
        if entry.key == 'explain.app_help':
            values['page'] = 'vault'
        values = {key: value for key, value in values.items() if key in entry.inputs.model_fields}
        result = entry.execute(ctx, entry.inputs.model_validate(values))
        seen.add(entry.key)
        blocks = rendered(result, language)
        assert blocks, entry.key
        problems.extend((entry.key, problem.code, blocks[problem.block].plain) for problem in verify(blocks, [result]))
    assert seen == {entry.key for entry in all_skills()}
    assert not problems, problems


@pytest.mark.parametrize('view', ['family', 'person', 'no_page'])
def test_all_sale_examples_ask_for_missing_inputs(lane, view):
    entry = next(s for s in all_skills() if s.key == 'tax.sale_what_if')
    page = PageContext(route='/' if view == 'no_page' else '/home',
                       member_id=str(lane.other.id) if view == 'person' else None)
    for _, example in entry.examples:
        turn = ask(lane, text=example, page=page)
        key = 'ask.which_fund' if view == 'person' else 'ask.which_person'
        assert turn.route == 'asked' and turn.blocks[0].text == say(key, turn.language), example
    assert not lane.calls


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_gold_sentence_keeps_the_rate_date(family, monkeypatch, language):
    from app.services.gold.fine_grams import GoldHolding
    from app.services.metals.provider import RateQuote
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    ctx = replace(ctx, language=language)
    quote = RateQuote(Decimal('8000'), ctx.today, 'test', 'Synthetic price', False, 0)
    holding = GoldHolding(ctx.member_ids[0], 'physical', Decimal('12'), quote)
    monkeypatch.setattr(assets, 'flag_enabled', lambda *a, **k: True)
    monkeypatch.setattr(assets, 'load_holdings', lambda *a: [holding])
    result = assets.gold(ctx, MemberIn())
    blocks = rendered(result, language)
    assert any(b.type == 'sentence' and '₹96,000' in b.text for b in blocks)
    assert verify(blocks, [result]) == []
