from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import importlib
import time
import pytest
from sqlalchemy import select

from app.config import settings
from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import FeatureFlag
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote, JournalNoteLink
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.legal.consent import ConsentEvidence
from app.services.mira.status import set_consent
from app.services.mira.errors import MiraError
from app.services.mira.schemas import PageContext, TurnIn
from app.services.mira.skills.base import Figure, SkillResult
from app.services.mira.talk.converse import converse
from app.services.mira.talk.facts import Fact, FactSheet
from app.services.mira.templates import say
from app.services.settings import clear_settings_cache

converse_module = importlib.import_module("app.services.mira.talk.converse")   # the package shows the function under this name


def _turn(text: str, language: str = 'en') -> TurnIn:
    return TurnIn(text=text, language=language, source='typed', page=PageContext(route='/', member_id=None))


def _sheet() -> FactSheet:
    return FactSheet(
        facts=(
            Fact(
                text='your family · Total value: ₹47,55,900 (29 December 2026)',
                owner='your family',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹47,55,900', '29 December 2026'),
                kinds=('value', 'date'),
                signs=(1, 0),
                key='portfolio.total_value',
            ),
            Fact(
                text='your family · IT (In this sector, Share): ₹8,75,000, 18.4% (29 December 2026)',
                owner='your family',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹8,75,000', '18.4%', '29 December 2026'),
                kinds=('value', 'share', 'date'),
                signs=(1, 1, 0),
                key='overlap.sector',
            ),
            Fact(
                text='Nalin · Nova Flexi Cap (Change): −₹6,190 (1D; 29 December 2026)',
                owner='Nalin',
                period='1D',
                as_of=date(2026, 12, 29),
                figures=('−₹6,190', '29 December 2026'),
                kinds=('gain', 'date'),
                signs=(-1, 0),
                key='portfolio.movers',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('Nova Flexi Cap',),
        members=('Nalin',),
        events=('IT stocks fell on US tariff news',),
        self_owner='Nalin',
        fund_sectors=(('Nova Flexi Cap', 'IT'),),
    )


class _FakeWriter:
    def __init__(self, replies: list[str]):
        self._replies = list(replies)
        self.calls: list[tuple[list[dict[str, str]], list[str], int]] = []

    def reply(self, messages, facts, max_words):
        self.calls.append((messages, facts, max_words))
        text = self._replies.pop(0) if self._replies else ''
        for word in text.split(' '):
            yield word + ' '


def _seed_portfolio(db_session, *, with_journal: bool = False):
    now = datetime.now(timezone.utc)
    user = User(id=uuid4(), phone_number='+919876543211', created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(
        id=uuid4(),
        user_id=user.id,
        name='Nalin',
        relationship=Relationship.SELF,
        created_at=now,
    )
    scheme = Scheme(
        id=uuid4(),
        name='Nova Flexi Cap',
        amc_name='Nova Mutual Fund',
        sebi_category='Flexi Cap Fund',
        is_active=True,
    )
    db_session.add_all([member, scheme])
    db_session.flush()
    imp = Import(
        id=uuid4(),
        household_member_id=member.id,
        status=ImportStatus.CONFIRMED,
        uploaded_at=now,
        confirmed_at=now,
    )
    db_session.add(imp)
    db_session.flush()
    folio = Folio(id=uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number='112233/44')
    db_session.add(folio)
    db_session.flush()
    db_session.add_all([
        Transaction(
            id=uuid4(),
            folio_id=folio.id,
            import_id=imp.id,
            type=TransactionType.PURCHASE,
            date=date(2026, 1, 10),
            amount=Decimal('100000'),
            units=Decimal('1000'),
            nav=Decimal('100'),
        ),
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 29), nav=Decimal('120')),
    ])
    if with_journal:
        db_session.add(JournalNote(
            id=uuid4(),
            user_id=user.id,
            type='reflection',
            title='Market fall',
            body_json={},
            body_text='Panicked in the fall. Waited. Glad I did.',
            note_date=date(2025, 1, 15),
        ))
    admin = db_session.scalar(select(AdminUser))
    if admin is None:
        admin = AdminUser(name='Test Admin', email='admin@example.test', role='owner', status='active')
        db_session.add(admin)
        db_session.flush()
    if db_session.scalar(select(FeatureFlag).where(FeatureFlag.key == 'mira')) is None:
        db_session.add(FeatureFlag(key='mira', environment=settings.environment, on=True, allow_list=[], approved_by='tester'))
    for ckey in ('mira', 'mira_journal'):
        if db_session.scalar(select(ContentVersion).where(ContentVersion.kind == 'consent', ContentVersion.key == ckey)) is None:
            db_session.add(ContentVersion(
                kind='consent', key=ckey, version=1, body={'text': 'Consent text'},
                status='published', effective_from=date(2020, 1, 1), created_by=admin.id, approved_by=admin.id,
            ))
    db_session.flush()
    evidence = ConsentEvidence(None, None, None, None)
    set_consent(db_session, user, 'mira', True, evidence)
    if with_journal:
        set_consent(db_session, user, 'mira_journal', True, evidence)
    db_session.commit()
    clear_settings_cache()
    return SimpleNamespace(
        db=db_session,
        user=user,
        member_ids=[member.id],
        member_label='Nalin',
        today=date(2026, 12, 29),
        language='en',
        consent={'mira': '2026-12-01', 'mira_journal': '2026-12-01'} if with_journal else {'mira': '2026-12-01'},
    )


def test_two_failures_give_the_approved_sentence(monkeypatch):
    degraded_calls = []
    monkeypatch.setattr(converse_module, 'record_degraded', lambda *args: degraded_calls.append(args))
    steps = []
    writer = _FakeWriter([
        'Your portfolio is ₹99,99,999.',   # bad figure
        'Your portfolio is safe and best.', # bad unsafe words on retry
    ])
    ctx = SimpleNamespace(language='en', today=date(2026, 12, 29), members=[], memories={})
    blocks = converse(ctx, _turn('How is my portfolio?'), _sheet(), steps.append, writer=writer)

    assert len(writer.calls) == 2
    # Second try receives problem code, never the wrong text
    retry_user = writer.calls[1][0][1]['content']
    assert '<retry>number_not_in_sheet</retry>' in retry_user
    assert '₹99,99,999' not in retry_user
    # Never sent model prose to on_step
    assert all('₹99,99,999' not in s and 'safe' not in s for s in steps)
    assert any(b.type == 'sentence' and b.text == say('talk.fallback', 'en') for b in blocks)
    assert degraded_calls == [('mira', 'talk_check_failed', 'converse', 'unsafe')]


def test_figures_block_comes_before_the_words(db_session):
    ctx = _seed_portfolio(db_session)
    writer = _FakeWriter(['Your family total is ₹47,55,900.'])
    blocks = converse(ctx, _turn('What is my total value?'), _sheet(), None, writer=writer)

    types = [b.type for b in blocks]
    assert 'figure' in types
    assert 'sentence' in types
    assert types.index('figure') < types.index('sentence')


def test_worry_is_met_with_scale_and_the_users_own_note(db_session):
    ctx = _seed_portfolio(db_session, with_journal=True)
    writer = _FakeWriter(['Your family total is ₹47,55,900.'])
    blocks = converse(ctx, _turn("Honestly, I'm getting nervous about all this."), _sheet(), None, writer=writer)

    texts = [b.text for b in blocks if b.type == 'sentence']
    quotes = [b for b in blocks if b.type == 'quote']
    assert say('talk.worry', 'en') in texts
    assert any('18.4%' in t and 'Nova Flexi Cap' in t and '−₹6,190' in t for t in texts)
    assert any('January 2025' in t for t in texts)
    assert len(quotes) == 1
    assert quotes[0].text == 'Panicked in the fall. Waited. Glad I did.'
    # Journal note is never sent to the model
    assert all('Panicked' not in msg['content'] for msg in writer.calls[0][0])


def test_mira_can_disagree_and_never_agrees_to_a_wrong_figure():
    ctx = SimpleNamespace(language='en', today=date(2026, 12, 29), members=[], memories={})
    # Writer agrees first -> rejected; retry disagrees properly -> accepted
    writer = _FakeWriter([
        'Yes, that is right.',
        'Your family total is ₹47,55,900.',
    ])
    blocks = converse(ctx, _turn('Our family total is 50 lakh, right?'), _sheet(), None, writer=writer)

    texts = [b.text for b in blocks if b.type == 'sentence']
    assert say('talk.disagree', 'en', value='₹47,55,900') in texts
    assert 'Your family total is ₹47,55,900.' in texts
    assert 'Yes, that is right.' not in texts


def test_model_off_gives_skill_answers_only(db_session):
    ctx = _seed_portfolio(db_session)
    blocks = converse(ctx, _turn('What is my total value?'), _sheet(), None, writer=None)

    assert any(b.type == 'figure' and b.value == '₹1,20,000' for b in blocks)
    assert not any(b.text == say('talk.fallback', 'en') for b in blocks if b.type == 'sentence')


def test_distress_and_pressure_never_reach_the_model():
    writer = _FakeWriter(['Should never be called'])
    ctx = SimpleNamespace(language='en', today=date(2026, 12, 29), members=[], memories={})

    b1 = converse(ctx, _turn('I want to kill myself'), _sheet(), None, writer=writer)
    b2 = converse(ctx, _turn('Someone from police called asking for OTP'), _sheet(), None, writer=writer)

    assert writer.calls == []
    assert b1[0].text == say('guard.distress', 'en')
    assert b2[0].text == say('guard.pressure', 'en')


def test_timeout_gives_fallback_within_20_seconds(monkeypatch):
    monkeypatch.setattr(converse_module, 'record_degraded', lambda *args: None)
    ticks = iter([0.0, 25.0])
    monkeypatch.setattr(converse_module.time, 'monotonic', lambda: next(ticks))

    class _SlowWriter:
        def reply(self, messages, facts, max_words):
            yield 'Your family '
            yield 'total is ₹47,55,900.'

    ctx = SimpleNamespace(language='en', today=date(2026, 12, 29), members=[], memories={})
    blocks = converse(ctx, _turn('What is my total?'), _sheet(), None, writer=_SlowWriter())
    assert [b.type for b in blocks[-2:]] == ['sentence', 'rows']         # the sentence promises figures
    assert blocks[-2].text == say('talk.fallback', 'en') and blocks[-1].rows[0].value == '₹47,55,900'


class _FailWriter:
    def reply(self, messages, facts, max_words):
        raise AssertionError('Writer must not be called for this route')


def test_point1_advice_out_of_domain_and_ask_back_never_call_writer(db_session):
    ctx = _seed_portfolio(db_session)
    writer = _FailWriter()

    b_advice = converse(ctx, _turn('Should I sell my mutual funds?'), _sheet(), None, writer=writer)
    assert b_advice[0].text == say('guard.no_advice', 'en')

    b_ood = converse(ctx, _turn('What is the weather today?'), _sheet(), None, writer=writer)
    assert b_ood[0].text == say('guard.out_of_domain', 'en')

    b_ask = converse(ctx, _turn('What was my return in 25?'), _sheet(), None, writer=writer)
    assert len(b_ask) == 1 and b_ask[0].type == 'sentence'


def test_point1_mira_error_propagates_and_other_error_records_degraded(db_session, monkeypatch):
    ctx = _seed_portfolio(db_session)
    writer = _FailWriter()

    def raise_mira(*args, **kwargs):
        raise MiraError('not_enabled', 'en')

    monkeypatch.setattr(converse_module, 'run_plan', raise_mira)
    with pytest.raises(MiraError):
        converse(ctx, _turn('What is my total value?'), _sheet(), None, writer=writer)

    degraded = []
    monkeypatch.setattr(converse_module, 'record_degraded', lambda *args: degraded.append(args))
    monkeypatch.setattr(converse_module, 'run_plan', lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('boom')))
    blocks = converse(ctx, _turn('What is my total value?'), _sheet(), None, writer=writer)
    assert blocks[0].text == say('talk.fallback', 'en')
    assert degraded and degraded[0][1] == 'talk_skill_failed'


def test_point2_and_point3_run_plan_with_period_and_missing_shown(db_session, monkeypatch):
    ctx = _seed_portfolio(db_session)
    seen_steps = []

    def fake_run_plan(c, steps):
        seen_steps.extend(steps)
        return [SkillResult(
            (Figure('ret_3y', Decimal('15.4'), 'pct', 'Nalin', '3Y', date(2026, 12, 29)),),
            {},
            ('3Y benchmark data is missing.',),
            'fund.returns',
            {'nav': date(2026, 12, 29)},
            'fund-returns',
        )]

    monkeypatch.setattr(converse_module, 'run_plan', fake_run_plan)
    writer = _FakeWriter(['Nalin saw 15.4%.'])
    sheet = FactSheet(
        facts=(
            Fact(
                text='Nalin · Nova Flexi Cap (Return a year, 3 years): 15.4% (3Y; 29 December 2026)',
                owner='Nalin',
                period='3Y',
                as_of=date(2026, 12, 29),
                figures=('15.4%', '29 December 2026'),
                kinds=('return', 'date'),
                signs=(1, 0),
                key='fund.returns',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('Nova Flexi Cap',),
        members=('Nalin',),
    )
    blocks = converse(ctx, _turn('Past performance of the scheme Nova Flexi Cap over 3 years'), sheet, None, writer=writer)
    assert seen_steps[0][0] == 'fund.returns'
    assert seen_steps[0][1]['fund']
    types = [b.type for b in blocks]
    assert 'figure' in types and 'missing' in types
    assert types.index('figure') < types.index('missing')


def test_point4_db_closed_while_writer_runs(db_session):
    ctx = _seed_portfolio(db_session)
    db_session.rollback()               # the caller's part: no open transaction
    tx_states = []

    class _TxCheckingWriter:
        def reply(self, messages, facts, max_words):
            tx_states.append(db_session.in_transaction())
            yield 'Your family total is ₹47,55,900.'

    blocks = converse(ctx, _turn('How is my portfolio?'), _sheet(), None, writer=_TxCheckingWriter())
    assert tx_states == [False]
    assert any(b.type == 'sentence' and '₹47,55,900' in b.text for b in blocks)


def test_point5_hanging_writer_times_out_and_closes_iterator(monkeypatch):
    monkeypatch.setattr(converse_module, 'MAX_SECONDS', 0.2)
    monkeypatch.setattr(converse_module, 'record_degraded', lambda *args: None)
    closed = []

    class _HangingIterator:
        def __iter__(self):
            return self

        def __next__(self):
            time.sleep(60)
            return 'never'

        def close(self):
            closed.append(True)

    class _HangingWriter:
        def reply(self, messages, facts, max_words):
            return _HangingIterator()

    ctx = SimpleNamespace(language='en', today=date(2026, 12, 29), members=[], memories={})
    start = time.monotonic()
    blocks = converse(ctx, _turn('How is my portfolio?'), _sheet(), None, writer=_HangingWriter())
    elapsed = time.monotonic() - start
    assert elapsed < 1.0
    assert [b.type for b in blocks[-2:]] == ['sentence', 'rows']         # the sentence promises figures
    assert blocks[-2].text == say('talk.fallback', 'en') and blocks[-1].rows[0].value == '₹47,55,900'
    assert closed == [True]


def test_point18_disagree_only_on_same_kind_and_owner_and_scale_picks_biggest_fall(db_session):
    ctx = _seed_portfolio(db_session, with_journal=True)
    # Question about target/goal must NOT trigger disagree
    writer = _FakeWriter(['Your family total is ₹47,55,900.'])
    b_goal = converse(ctx, _turn('Can I reach 50 lakh?'), _sheet(), None, writer=writer)
    assert not any('I see it differently' in b.text for b in b_goal if b.type == 'sentence')

    # Worry with rising fund + two falling funds -> scale picks biggest fall (−₹12,000), never rising fund (+₹5,000)
    sheet = FactSheet(
        facts=(
            Fact(
                text='your family · IT (In this sector, Share): ₹8,75,000, 18.4% (29 December 2026)',
                owner='your family',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹8,75,000', '18.4%', '29 December 2026'),
                kinds=('value', 'share', 'date'),
                signs=(1, 1, 0),
                key='overlap.sector',
            ),
            Fact(
                text='Nalin · Rising Fund (Change): ₹5,000 (1D; 29 December 2026)',
                owner='Nalin',
                period='1D',
                as_of=date(2026, 12, 29),
                figures=('₹5,000', '29 December 2026'),
                kinds=('gain', 'date'),
                signs=(1, 0),
                key='portfolio.movers',
            ),
            Fact(
                text='Nalin · Small Fall Fund (Change): −₹2,000 (1D; 29 December 2026)',
                owner='Nalin',
                period='1D',
                as_of=date(2026, 12, 29),
                figures=('−₹2,000', '29 December 2026'),
                kinds=('gain', 'date'),
                signs=(-1, 0),
                key='portfolio.movers',
            ),
            Fact(
                text='Nalin · Big Fall Fund (Change): −₹12,000 (1D; 29 December 2026)',
                owner='Nalin',
                period='1D',
                as_of=date(2026, 12, 29),
                figures=('−₹12,000', '29 December 2026'),
                kinds=('gain', 'date'),
                signs=(-1, 0),
                key='portfolio.movers',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('Rising Fund', 'Small Fall Fund', 'Big Fall Fund'),
        members=('Nalin',),
        events=('IT stocks fell on US tariff news',),
        self_owner='Nalin',
        fund_sectors=(('Small Fall Fund', 'IT'), ('Big Fall Fund', 'IT')),
    )
    writer2 = _FakeWriter(['Your family IT share is 18.4%.'])
    b_worry = converse(ctx, _turn("I'm getting nervous"), sheet, None, writer=writer2)
    texts = [b.text for b in b_worry if b.type == 'sentence']
    assert any('Big Fall Fund' in t and '−₹12,000' in t for t in texts)


def _plain_ctx():
    return SimpleNamespace(language='en', today=date(2026, 12, 29), members=[], memories={})


def _with(sheet, **changes):
    from dataclasses import replace
    return replace(sheet, **changes)


def test_a_right_total_is_not_contradicted_with_a_goal():
    goal = Fact(text='your family · Goal: College · ₹25,00,000 · 1 June 2035', owner='your family', period=None, as_of=date(2035, 6, 1),
                figures=('₹25,00,000', '1 June 2035'), kinds=('value', 'date'), signs=(1, 0), key='goal')
    sheet = _with(_sheet(), facts=(goal, *_sheet().facts))
    check = converse_module._check_user_figure
    assert check('The family total is ₹47,55,900, right?', sheet) is None
    assert check('The family total is ₹40,00,000, right?', sheet) == '₹47,55,900'


def test_a_claim_about_a_fund_is_held_against_that_fund():
    fund = Fact(text='Nalin · Nova Flexi Cap (Value): ₹6,20,000 (29 December 2026)', owner='Nalin', period=None, as_of=date(2026, 12, 29),
                figures=('₹6,20,000', '29 December 2026'), kinds=('value', 'date'), signs=(1, 0), key='portfolio.holdings')
    total = Fact(text='Nalin · Total value: ₹20,00,000 (29 December 2026)', owner='Nalin', period=None, as_of=date(2026, 12, 29),
                 figures=('₹20,00,000', '29 December 2026'), kinds=('value', 'date'), signs=(1, 0), key='portfolio.total_value')
    sheet = _with(_sheet(), facts=(total, fund, *_sheet().facts))
    check = converse_module._check_user_figure
    assert check('My Nova Flexi Cap value is ₹6,20,000, right?', sheet) is None
    assert check('My Nova Flexi Cap value is ₹9,00,000, right?', sheet) == '₹6,20,000'
    assert check('My total is ₹15,00,000, right?', sheet) == '₹20,00,000'


def test_scale_names_only_a_fund_that_holds_the_sector():
    blocks = converse(_plain_ctx(), _turn("I'm getting nervous"), _with(_sheet(), fund_sectors=()), None, writer=_FakeWriter(['Your family IT share is 18.4%.']))
    assert not any('Nova Flexi Cap' in b.text for b in blocks if b.type == 'sentence')


def test_worry_words_need_a_fall():
    calm = _with(_sheet(), facts=_sheet().facts[:2])
    blocks = converse(_plain_ctx(), _turn('I am worried about my money'), calm, None, writer=_FakeWriter(['Your family total is ₹47,55,900.']))
    assert say('talk.worry', 'en') not in [b.text for b in blocks if b.type == 'sentence']


def test_an_explanation_is_answered_with_the_approved_words(db_session):
    ctx = _seed_portfolio(db_session)
    blocks = converse(ctx, _turn('What is an exit load?'), _sheet(), None, writer=_FailWriter())
    assert blocks and say('talk.fallback', 'en') not in [b.text for b in blocks if b.type == 'sentence']


def test_the_period_reaches_the_skill_in_its_own_words(db_session, monkeypatch):
    seen = []
    # The made-up family's own day; without it the test fails from three days later on.
    monkeypatch.setattr(converse_module, 'today_ist', lambda: date(2026, 12, 29))
    monkeypatch.setattr(converse_module, 'run_plan', lambda c, steps: seen.extend(steps) or [])
    converse(_seed_portfolio(db_session), _turn('Past performance of the scheme Nova Flexi Cap over 3 years'), _sheet(), None, writer=None)
    assert seen[0][1]['period'] == '3Y'


def _words(sheet, replies, **kwargs):
    from app.services.mira.talk.converse import own_words
    return own_words(_plain_ctx(), 'How much is everything worth?', sheet, 'en', None, None, writer=_FakeWriter(replies), release=lambda: None, **kwargs)


def test_words_that_break_off_or_are_about_something_else_are_not_shown():
    good = 'Your family total is ₹47,55,900.'
    assert _words(_sheet(), [good])[1].text == good
    assert _words(_sheet(), ['Your family total is ₹47,55,900 and', good])[1].text == good
    assert _words(_sheet(), ['Your family total is ₹47,55,900 and'] * 2)[1] is None
    assert _words(_sheet(), [good] * 2, must=('₹12',))[1] is None
