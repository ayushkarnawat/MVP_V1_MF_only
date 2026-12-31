from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import importlib
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.schemas import PageContext, TurnIn
from app.services.mira.talk.converse import converse
from app.services.mira.talk.facts import Fact, FactSheet
from app.services.mira.templates import say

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
                key='portfolio.total_value',
            ),
            Fact(
                text='your family · IT: ₹8,75,000, 18.4% (29 December 2026)',
                owner='your family',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹8,75,000', '18.4%', '29 December 2026'),
                key='overlap.sector',
            ),
            Fact(
                text='Nalin · Nova Flexi Cap: −₹6,190 (29 December 2026)',
                owner='Nalin',
                period='1D',
                as_of=date(2026, 12, 29),
                figures=('−₹6,190', '29 December 2026'),
                key='portfolio.movers',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('Nova Flexi Cap',),
        members=('Nalin',),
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
    db_session.commit()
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
    blocks = converse(ctx, _turn('I have 50 lakh, right?'), _sheet(), None, writer=writer)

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
    assert blocks[-1].text == say('talk.fallback', 'en')
