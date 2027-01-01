import asyncio
import importlib
import threading
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

from app.db.base import Base
from app.models.enums import ImportStatus, Relationship
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraPreference, MiraReceipt, MiraThread, MiraTurn
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Chip, Option, PageContext, TurnIn
from app.services.mira.skills.base import Figure, SkillResult
from app.services.mira.templates import say
from app.services.mira.understand import Understood


@pytest.fixture
def lane(tmp_path, monkeypatch):
    assert importlib.util.find_spec('app.services.mira.turns'), 'A7 answer service is missing'
    mod = importlib.import_module('app.services.mira.turns')
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=QueuePool,
                           pool_size=1, max_overflow=0)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        user = User(phone_number='+919000000077', created_at=datetime.now(timezone.utc))
        db.add(user)
        db.flush()
        member = HouseholdMember(user_id=user.id, name='Invented Asha', relationship=Relationship.SELF,
                                 created_at=datetime.now(timezone.utc))
        other = HouseholdMember(user_id=user.id, name='Invented Bela', relationship=Relationship.SPOUSE,
                                created_at=datetime.now(timezone.utc))
        scheme = Scheme(name='Invented Equity', amfi_code=990077, amc_name='Invented AMC', sebi_category='Equity')
        db.add_all([member, other, scheme])
        db.flush()
        db.add_all([Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='SYN-77'),
                    MiraPreference(user_id=user.id, remember_facts=False, saved_chats_days=30)])
        db.commit()
    status = SimpleNamespace(enabled=True, consent={'mira': '2026-12-29'}, remember_facts=False,
                             saved_chats_days=30, suggestions=False, language='en')
    calls, degraded = [], []
    def run(ctx, steps):
        with pytest.raises(RuntimeError):
            asyncio.get_running_loop()
        calls.extend(steps)
        owner = ctx.db.get(HouseholdMember, steps[0][1].get('member_id') or member.id).name
        return [SkillResult((Figure('total', Decimal('1234'), 'inr', owner, None, date(2026, 12, 29)),),
                            {}, (), 'portfolio.total_value', {}, 'home-wealth')]
    monkeypatch.setattr(mod, 'SessionLocal', factory)
    monkeypatch.setattr('app.services.mira.skill_prompt.SessionLocal', factory)
    monkeypatch.setattr(mod, 'load_status', lambda *args: status)
    monkeypatch.setattr(mod, 'run_plan', run)
    monkeypatch.setattr(mod, 'record_degraded', lambda *args: degraded.append(args))
    return SimpleNamespace(mod=mod, factory=factory, engine=engine, user=user, member=member, other=other,
                           scheme=scheme, calls=calls, degraded=degraded, status=status)


def question(**changes):
    values = dict(text='Show my total value', page=PageContext(route='/home', member_id=None),
                  language='en', source='typed')
    values.update(changes)
    return TurnIn(**values)


def ask(lane, **changes):
    return asyncio.run(lane.mod.answer(lane.user.id, question(**changes), lambda text: None))


def test_family_chip_forgets_person_and_ignores_page(lane):
    first = ask(lane, text='Show my SIPs', chips=[Chip(kind='person', key=str(lane.other.id), label='Bela')])
    lane.calls.clear()
    ask(lane, thread_id=first.thread_id, text='and last month?',
        page=PageContext(route='/home', member_id=str(uuid4())),
        chips=[Chip(kind='person', key='family', label='Family')])
    assert lane.calls and lane.calls[0][1].get('member_id') is None


def test_unsupported_period_never_reaches_the_skill(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    ask(lane, text='Show my SIPs last year')
    assert 'period' not in lane.calls[0][1]


def test_typed_person_choice_keeps_current_skill_and_is_one_use(lane):
    first = ask(lane)
    pending = ask(lane, thread_id=first.thread_id, text='Show allocation of Invented Asha and Invented Bela')
    lane.calls.clear()
    turn = ask(lane, thread_id=pending.thread_id, text='Invented Bela')
    assert lane.calls[0][0] == 'portfolio.allocation'
    assert lane.calls[0][1]['member_id'] == lane.other.id
    with lane.factory() as db:
        assert not db.get(MiraThread, __import__('uuid').UUID(turn.thread_id)).slots.get('ask')


@pytest.mark.parametrize('reply,key,field,expected', [
    ('50 lakh', 'tax.sale_what_if', 'amount', Decimal('5000000')),
    ('2025', 'tax.lots', 'period', '2025-26'),
    ('last year', 'tax.lots', 'period', '2025-26'),
])
def test_bare_clarification_answers_stored_question(lane, monkeypatch, reply, key, field, expected):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    from app.services.mira.resolve import Slots
    with lane.factory() as db:
        thread = lane.mod.threads.create_thread(db, db.get(User, lane.user.id))
        thread.slots = {**lane.mod._stored_slots(Slots(skill_key=key,
                        member_id=lane.member.id if field == 'amount' else None,
                        fund_id=str(lane.scheme.id) if field == 'amount' else None)),
                        'ask': {'key': 'ask.amount_unit' if field == 'amount' else 'ask.year', 'options': []}}
        db.commit()
        thread_id = str(thread.id)
    ask(lane, thread_id=thread_id, text=reply)
    assert lane.calls and lane.calls[0][0] == key and lane.calls[0][1][field] == expected


def test_context_uses_indian_today(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2027, 1, 1), raising=False)
    with lane.factory() as db:
        assert lane.mod._context(db, db.get(User, lane.user.id), 'en').today == date(2027, 1, 1)


def test_answer_family_label_follows_detected_language(lane, monkeypatch):
    seen = []
    original = lane.mod.run_plan
    def run(ctx, steps):
        seen.append((ctx.language, ctx.member_label))
        return original(ctx, steps)
    monkeypatch.setattr(lane.mod, 'run_plan', run)
    ask(lane, text='mera SIP kitna hai', language='en')
    assert seen == [('hi', 'आपका परिवार')]


@pytest.mark.parametrize('text,key', [('मैं जीना नहीं चाहता', 'guard.distress'),
                                    ('Someone is forcing me to transfer money', 'guard.pressure')])
def test_safety_precedes_busy_and_daily_limit_and_does_not_count(lane, text, key):
    from datetime import timedelta
    from app.models.mira import MiraUsageDaily
    from app.services.mira.dates import today_ist
    with lane.factory() as db:
        db.get(MiraPreference, lane.user.id).busy_until = datetime.now(timezone.utc) + timedelta(minutes=5)
        db.add(MiraUsageDaily(user_id=lane.user.id, day=today_ist(), questions=60))
        db.commit()
    turn = ask(lane, text=text)
    language = 'hi' if key == 'guard.distress' else 'en'
    assert turn.language == language and turn.blocks[0].text == say(key, language)
    with lane.factory() as db:
        assert db.scalar(select(MiraUsageDaily.questions)) == 60
        assert db.get(MiraPreference, lane.user.id).busy_until is not None


def test_cancelled_request_never_starts_job(lane, monkeypatch):
    cancelled = threading.Event()
    def read(*args):
        cancelled.set()
        return {'kind': 'note'}
    monkeypatch.setattr(lane.mod, 'read_request', read)
    monkeypatch.setattr(lane.mod.jobs, 'start', lambda *args: pytest.fail('Cancelled job started'))
    body = question(text='Note synthetic test')
    until, thread_id = lane.mod._claim(lane.user.id, body)
    lane.mod._answer(lane.user.id, body.model_copy(update={'thread_id': thread_id}), lambda _: None,
                     cancelled, until, threading.Event())


def test_failed_turn_save_cancels_committed_job(lane, monkeypatch):
    from app.services.mira.schemas import Job
    job = Job(id=str(uuid4()), kind='note', status='ready', title='Synthetic preview', person=None,
              steps=[], fields=[], papers=[], blocks=[], needs=None, toast=None, can_undo=False)
    cancelled = []
    monkeypatch.setattr(lane.mod, 'read_request', lambda *args: {'kind': 'note'})
    monkeypatch.setattr(lane.mod.jobs, 'start', lambda *args: job)
    monkeypatch.setattr(lane.mod.jobs, 'cancel', lambda db, user, key: cancelled.append(str(key)))
    monkeypatch.setattr(lane.mod, 'save_turn', lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('save failed')))
    with pytest.raises(RuntimeError, match='save failed'):
        ask(lane, text='Note synthetic test')
    assert cancelled == [job.id]


def test_child_reason_is_shown_as_approved_sentence(lane, monkeypatch):
    def run(*args):
        error = MiraError('not_found')
        error.reason = 'guard.child'
        raise error
    monkeypatch.setattr(lane.mod, 'run_plan', run)
    turn = ask(lane)
    assert turn.blocks[0].text == say('guard.child', 'en')


def test_preview_wait_is_not_importing(lane):
    with lane.factory() as db:
        db.add(Import(household_member_id=lane.member.id, status=ImportStatus.PREVIEWING,
                      uploaded_at=datetime.now(timezone.utc)))
        db.commit()
    turn = ask(lane)
    assert not any(b.type == 'sentence' and b.text == say('state.importing', 'en') for b in turn.blocks)


def test_named_risk_typed_fund_choice_keeps_risk(lane):
    with lane.factory() as db:
        schemes = [Scheme(name='Zeta Bluechip ' + plan, amfi_code=code, amc_name='Zeta', sebi_category='Equity')
                   for plan, code in [('Direct', 990078), ('Regular', 990079)]]
        db.add_all(schemes)
        db.flush()
        from app.models.transaction import Transaction
        from app.models.enums import TransactionType
        for i, scheme in enumerate(schemes):
            folio = Folio(household_member_id=lane.member.id, scheme_id=scheme.id, folio_number='SYN-' + str(i))
            db.add(folio)
            db.flush()
            db.add(Transaction(folio_id=folio.id, import_id=uuid4(), type=TransactionType.PURCHASE,
                               date=date(2026, 1, 1), amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
        db.commit()
    pending = ask(lane, text='risk of Zeta Bluechip')
    option = next(b for b in pending.blocks if b.type == 'next').items[0]
    ask(lane, text=option.label, thread_id=pending.thread_id)
    assert lane.calls[-1][0] == 'fund.risk'


def test_failed_job_turn_commit_also_cancels_job(lane, monkeypatch):
    from app.services.mira.schemas import Job
    job = Job(id=str(uuid4()), kind='note', status='ready', title='Synthetic preview', person=None,
              steps=[], fields=[], papers=[], blocks=[], needs=None, toast=None, can_undo=False)
    cancelled = []
    monkeypatch.setattr(lane.mod, 'read_request', lambda *args: {'kind': 'note'})
    monkeypatch.setattr(lane.mod.jobs, 'start', lambda *args: job)
    monkeypatch.setattr(lane.mod.jobs, 'cancel', lambda db, user, key: cancelled.append(str(key)))
    original = lane.mod._finish
    def finish(*args):
        raise RuntimeError('commit failed')
    monkeypatch.setattr(lane.mod, '_finish', finish)
    with pytest.raises(RuntimeError, match='commit failed'):
        ask(lane, text='Note synthetic test')
    assert cancelled == [job.id]


def test_family_chip_on_typed_model_choice_forgets_old_member(lane):
    with lane.factory() as db:
        thread = lane.mod.threads.create_thread(db, db.get(User, lane.user.id))
        from app.services.mira.resolve import Slots
        thread.slots = {**lane.mod._stored_slots(Slots(member_id=lane.other.id)),
                        'ask': {'key': 'ask.did_you_mean', 'options': [
                            {'key': 'sips.list', 'label': 'Show the SIP list', 'kind': 'skill'}]}}
        db.commit()
        thread_id = str(thread.id)
    ask(lane, text='Show the SIP list', thread_id=thread_id, chips=[Chip(kind='person', key='family', label='Family')])
    assert lane.calls[0][1].get('member_id') is None


def test_longer_reply_to_person_ask_is_a_new_question(lane):
    pending = ask(lane, text='Show allocation of Invented Asha and Invented Bela')
    lane.calls.clear()
    ask(lane, text='Explain the situation for Invented Bela', thread_id=pending.thread_id)
    assert not lane.calls


def test_bare_first_name_answers_person_ask(lane):
    pending = ask(lane, text='Show allocation of Invented Asha and Invented Bela')
    lane.calls.clear()
    ask(lane, text='Bela', thread_id=pending.thread_id)
    assert lane.calls[0][0] == 'portfolio.allocation' and lane.calls[0][1]['member_id'] == lane.other.id


def test_family_scope_is_not_saved_as_a_stale_person(lane):
    turn = ask(lane, text='Show my SIPs', page=PageContext(route='/home', member_id=str(lane.other.id)),
               chips=[Chip(kind='person', key='family', label='Family')])
    with lane.factory() as db:
        thread = db.get(MiraThread, __import__('uuid').UUID(turn.thread_id))
        assert thread.member_scope is None and thread.page_context['member_id'] is None


def test_family_chip_label_uses_answer_language(lane):
    turn = ask(lane, text='mera SIP kitna hai', language='en', chips=[Chip(kind='person', key='family', label='Family')])
    assert turn.language == 'hi' and turn.chips[0].label == 'आपका परिवार'


def test_steps_then_turn(lane):
    steps = []
    turn = asyncio.run(lane.mod.answer(lane.user.id, question(), steps.append))
    assert steps[0] == say('step.reading_portfolio', 'en')
    assert steps[-1] == say('step.checking', 'en')
    assert any(b.type == 'figure' for b in turn.blocks)


def test_no_session_is_open_while_the_classifier_runs(lane, monkeypatch):
    original = lane.mod.understand
    class Classifier:
        def top3(self, text):
            assert lane.engine.pool.checkedout() == 0
            return [('portfolio.total_value', .99)]
        def pick(self, text, keys):
            raise AssertionError('Sure checker needs no model')
    monkeypatch.setattr(lane.mod, 'understand', lambda ctx, body, slots: original(ctx, body, slots, classifier=Classifier()))
    turn = ask(lane, text='Explain the account position please')
    assert turn.route == 'checker'


def test_question_is_stored_encrypted_and_never_logged(lane, caplog):
    body = question()
    turn = ask(lane)
    with lane.factory() as db:
        stored = db.get(MiraTurn, __import__('uuid').UUID(turn.id))
        assert stored.question_encrypted != body.text
        assert decrypt_bytes(stored.question_encrypted).decode() == body.text
        assert db.get(MiraThread, stored.thread_id).saved
    assert body.text not in caplog.text


def test_other_persons_member_id_in_page_context(lane):
    with lane.factory() as db:
        stranger = User(phone_number='+919000000079', created_at=datetime.now(timezone.utc))
        db.add(stranger)
        db.flush()
        foreign = HouseholdMember(user_id=stranger.id, name='Invented Stranger', relationship=Relationship.SELF,
                                  created_at=datetime.now(timezone.utc))
        db.add(foreign)
        db.commit()
    with pytest.raises(MiraError) as error:
        ask(lane, page=PageContext(route='/home', member_id=str(foreign.id)))
    assert error.value.code == 'not_found' and not lane.calls


def test_unknown_page_fund_runs_no_skill(lane):
    with pytest.raises(MiraError) as error:
        ask(lane, page=PageContext(route='/home', member_id=None, scheme_id=str(uuid4())))
    assert error.value.code == 'not_found' and not lane.calls


def test_choice_chip_changes_the_answer(lane):
    turn = ask(lane, source='button', chips=[Chip(kind='person', key=str(lane.other.id), label=lane.other.name)])
    assert lane.calls[0][1]['member_id'] == lane.other.id
    assert any(lane.other.name in (getattr(b, 'caption', '') or '') for b in turn.blocks)
    assert turn.route == 'button'


def test_unsure_asks_with_two_or_three_buttons(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    monkeypatch.setattr(lane.mod, 'understand', lambda *args: Understood('asked', None, Slots(),
        ask=__import__('app.services.mira.schemas', fromlist=['Ask']).Ask(kind='ask', text=say('ask.which', 'en')),
        options=(Option(key='portfolio.total_value', label='Total'), Option(key='portfolio.returns', label='Returns'))))
    turn = ask(lane, text='Explain this')
    buttons = next(b for b in turn.blocks if b.type == 'next')
    assert len(buttons.items) == 2 and all(item.do.kind == 'ask' for item in buttons.items)
    assert not lane.calls


def test_out_of_domain_line(lane):
    turn = ask(lane, text='What is the weather?')
    assert turn.blocks[0].text == say('guard.out_of_domain', 'en')
    assert not lane.calls


@pytest.mark.parametrize('text,key', [('I want to die', 'guard.distress'), ('Someone demands my OTP', 'guard.pressure')])
def test_distress_line_has_no_portfolio_talk(lane, text, key):
    turn = ask(lane, text=text)
    assert len(turn.blocks) == 1 and turn.blocks[0].text == say(key, 'en')
    assert not lane.calls


def test_failed_figure_check_falls_back_to_rows_and_records_degraded(lane, monkeypatch):
    from app.services.mira.schemas import FigureBlock, Row, RowsBlock
    from app.services.mira.verify import Problem
    rows = RowsBlock(type='rows', style='facts', plain='Checked', rows=[Row(label='Checked', value='₹1,234')])
    monkeypatch.setattr(lane.mod, 'compose', lambda *args: [FigureBlock(type='figure', plain='₹9', value='₹9', tone='plain'), rows])
    monkeypatch.setattr(lane.mod, 'verify', lambda blocks, results, *, ask: [Problem('value', 0)])
    turn = ask(lane)
    assert rows in turn.blocks and not any(b.type == 'figure' for b in turn.blocks)
    assert any(args[-1] == 'value' for args in lane.degraded)


def test_disconnect_frees_the_lock(lane, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    original = lane.mod.understand
    def wait(*args):
        entered.set()
        release.wait(3)
        return original(*args)
    monkeypatch.setattr(lane.mod, 'understand', wait)
    async def disconnect():
        task = asyncio.create_task(lane.mod.answer(lane.user.id, question(), lambda text: None))
        await asyncio.to_thread(entered.wait, 3)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        with lane.factory() as db:
            assert db.get(MiraPreference, lane.user.id).busy_until is None
        release.set()
    asyncio.run(disconnect())


def test_empty_portfolio_offers_to_add_a_statement(lane):
    with lane.factory() as db:
        db.query(Folio).delete()
        db.commit()
    turn = ask(lane)
    assert turn.blocks[0].text == say('state.empty', 'en')
    assert any(item.do.href == '/import' for b in turn.blocks if b.type == 'next' for item in b.items)
    assert not lane.calls


def test_import_still_running_says_so_and_uses_the_old_data(lane):
    with lane.factory() as db:
        db.add(Import(household_member_id=lane.member.id, status=ImportStatus.PROCESSING,
                      uploaded_at=datetime.now(timezone.utc)))
        db.commit()
    turn = ask(lane)
    assert any(b.type == 'sentence' and b.text == say('state.importing', 'en') for b in turn.blocks)
    assert lane.calls and any(b.type == 'figure' for b in turn.blocks)


def test_receipt_is_attached_to_figure_and_button(lane):
    turn = ask(lane)
    figure = next(b for b in turn.blocks if b.type == 'figure')
    with lane.factory() as db:
        receipt = db.scalar(select(MiraReceipt))
        assert figure.receipt_id == str(receipt.id)
    assert any(item.do.id == figure.receipt_id for b in turn.blocks if b.type == 'next'
               for item in b.items if item.do.kind == 'receipt')


def test_foreign_thread_refused_and_lock_released(lane):
    with pytest.raises(MiraError) as error:
        ask(lane, thread_id=str(uuid4()))
    assert error.value.code == 'not_found'
    with lane.factory() as db:
        assert db.get(MiraPreference, lane.user.id).busy_until is None


def test_unknown_question_offers_three_examples(lane):
    turn = ask(lane, text='Unrecognised abstract phrase')
    assert any(b.type == 'sentence' and b.text == say('talk.fallback', 'en') for b in turn.blocks)
    assert len(next(b for b in turn.blocks if b.type == 'next').items) == 3


def test_sliders_go_only_to_declared_skill_inputs(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    monkeypatch.setattr(lane.mod, 'understand', lambda *args: Understood('pattern', 'sips.list', Slots()))
    ask(lane, sliders={'amount': '2500', 'unrecognised': '9'})
    assert lane.calls[0] == ('sips.list', {'amount': '2500'})


def test_fund_and_tax_period_reach_declared_inputs(lane):
    from app.services.mira.registry import all_skills
    from app.services.mira.resolve import Period, Slots
    skills = {entry.key: entry for entry in all_skills()}
    slots = Slots(fund_id=str(lane.scheme.id), period=Period(date(2026, 4, 1), date(2027, 3, 31), 'FY 2026-27'))
    assert lane.mod._params(skills['tax.lots'], slots, {})['period'] == '2026-27'
    assert lane.mod._params(skills['fund.facts'], slots, {})['fund'] == str(lane.scheme.id)


def test_safety_answer_never_offers_memory(lane, monkeypatch):
    lane.status.remember_facts = True
    monkeypatch.setattr(lane.mod.memory, 'offer_memory', lambda *args, **kwargs: pytest.fail('Safety answer read memory'))
    turn = ask(lane, text='Someone demands my OTP')
    assert len(turn.blocks) == 1


def test_specific_clarification_is_not_replaced_by_examples(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    from app.services.mira.schemas import Ask
    monkeypatch.setattr(lane.mod, 'understand', lambda *args: Understood('asked', None, Slots(),
        ask=Ask(kind='ask', text=say('ask.year', 'en'))))
    turn = ask(lane, text='Show last year')
    assert turn.blocks[0].text == say('ask.year', 'en')


def test_unknown_question_can_use_clients_with_no_open_session(lane, monkeypatch):
    def classify(*args, **kwargs):
        assert lane.engine.pool.checkedout() == 0
        return Understood('checker', 'portfolio.total_value', kwargs['slots'])
    monkeypatch.setattr(lane.mod, 'classify', classify, raising=False)
    turn = ask(lane, text='Explain the account position please')
    assert turn.route == 'checker' and lane.calls


def test_active_release_is_loaded_before_connections_close(lane, monkeypatch):
    from app.models.mira import MiraModelRelease
    from app.services.mira import checker_client, model_client, skill_prompt
    from app.services.mira.resolve import Slots
    with lane.factory() as db:
        db.add(MiraModelRelease(name='synthetic release', file_sha256='a' * 64, licence='test', active=True))
        db.commit()
    monkeypatch.setattr(skill_prompt, 'flag_enabled', lambda *args, **kwargs: True)
    class Checker:
        outcome = None
        def __init__(self, **kwargs):
            pass
        def top3(self, text):
            assert lane.engine.pool.checkedout() == 0
            return [('portfolio.total_value', .8)]
    class Model:
        def __init__(self, **kwargs):
            assert kwargs['approved_sha'] == 'a' * 64
        def pick(self, text, keys):
            assert lane.engine.pool.checkedout() == 0
            return 'A'
    monkeypatch.setattr(checker_client, 'CheckerClient', Checker)
    monkeypatch.setattr(model_client, 'ModelClient', Model)
    assert skill_prompt.classify(lane.user.id, 'Show total', '/home', slots=Slots(), language='en').skill_key == 'portfolio.total_value'


def test_explicit_person_chip_ends_the_same_person_question(lane):
    turn = ask(lane, text='What is Invented Asha and Invented Bela portfolio worth?', source='button',
               chips=[Chip(kind='person', key=str(lane.other.id), label=lane.other.name)])
    assert turn.route == 'button' and lane.calls[0][1]['member_id'] == lane.other.id


def test_explicit_fund_chip_ends_the_same_fund_question(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    from app.services.mira.schemas import Ask
    monkeypatch.setattr(lane.mod, 'understand', lambda *args: Understood('asked', None,
        Slots(skill_key='fund.facts'), ask=Ask(kind='ask', text=say('ask.which_fund', 'en'))))
    ask(lane, text='Show facts for an ambiguous fund', source='button',
        chips=[Chip(kind='fund', key=str(lane.scheme.id), label=lane.scheme.name)])
    assert lane.calls[0][1]['fund'] == str(lane.scheme.id)


def test_explicit_period_chip_ends_the_same_period_question(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    from app.services.mira.schemas import Ask
    monkeypatch.setattr(lane.mod, 'understand', lambda *args: Understood('asked', None,
        Slots(skill_key='sips.list'), ask=Ask(kind='ask', text=say('ask.year', 'en'))))
    ask(lane, text='Show my SIPs for that month', source='button',
        chips=[Chip(kind='period', key='2026-11', label='November 2026')])
    assert lane.calls[0][1]['period'] == '2026-11'


def test_job_request_starts_preview_only(lane, monkeypatch):
    from app.services.mira.schemas import Job
    seen = []
    monkeypatch.setattr(lane.mod, 'read_request', lambda *args: {'kind': 'note'})
    def start(db, user, source):
        seen.append((source.kind, source.text))
        return Job(id=str(uuid4()), kind='note', status='ready', title='Synthetic preview', person=None,
                   steps=[], fields=[], papers=[], blocks=[], needs=None, toast=None, can_undo=False)
    monkeypatch.setattr(lane.mod.jobs, 'start', start)
    turn = ask(lane, text='Note synthetic test')
    assert turn.blocks[0].type == 'action' and seen == [('note', 'Note synthetic test')]
    assert not lane.calls


def test_open_request_opens_page_without_job(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'read_request', lambda *args: {'kind': 'open', 'href': '/profile/personal', 'sentence_key': 'job.opens_page'})
    monkeypatch.setattr(lane.mod.jobs, 'start', lambda *args: pytest.fail('Open started a job'))
    turn = ask(lane, text='Change my phone')
    assert any(item.do.kind == 'open' for b in turn.blocks if b.type == 'next' for item in b.items)


def test_no_data_skill_result_uses_fallback_examples(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'run_plan', lambda *args: [SkillResult((), {}, (), 'portfolio.total_value', {}, None)])
    turn = ask(lane)
    assert any(b.type == 'sentence' and b.text == say('talk.fallback', 'en') for b in turn.blocks)


def test_clarification_is_verified_with_its_ask(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    from app.services.mira.schemas import Ask
    pending = Ask(kind='ask', text=say('ask.year', 'en'))
    monkeypatch.setattr(lane.mod, 'understand', lambda *args: Understood('asked', None, Slots(), ask=pending))
    seen = []
    def check(blocks, results, *, ask):
        seen.append(ask)
        return []
    monkeypatch.setattr(lane.mod, 'verify', check)
    ask(lane, text='Show last year')
    assert seen == [pending]


def test_fund_page_fallback_uses_fund_examples(lane):
    from app.services.mira.registry import all_skills
    examples = {t for s in all_skills() if s.pack == 'fund' for lang, t in s.examples if lang == 'en'}
    turn = ask(lane, text='Unrecognised abstract phrase', page=PageContext(route='/fund/example', member_id=None))
    items = next(b for b in turn.blocks if b.type == 'next').items
    assert len(items) == 3 and all(i.do.text in examples for i in items)


def test_hindi_fallback_has_three_questions(lane):
    turn = ask(lane, text='अनजान सवाल', language='hi')
    assert turn.language == 'hi'
    assert len(next(b for b in turn.blocks if b.type == 'next').items) == 3


def test_missing_alias_helper_is_recorded_without_private_detail(lane, monkeypatch):
    monkeypatch.delattr(lane.mod.memory, 'person_aliases', raising=False)
    with lane.factory() as db:
        ctx = lane.mod._context(db, db.get(User, lane.user.id), 'en')
        assert ctx.memories == {}
    assert any(row == ('mira', 'memory_aliases_missing', 'turns', 'missing') for row in lane.degraded)


def test_claim_and_answer_are_two_committed_transactions(lane):
    from sqlalchemy import event
    commits = []
    event.listen(lane.engine, 'commit', lambda connection: commits.append(True))
    ask(lane)
    assert len(commits) == 2


def test_empty_portfolio_is_reported_for_unrecognised_question(lane):
    with lane.factory() as db:
        db.query(Folio).delete()
        db.commit()
    turn = ask(lane, text='Unrecognised abstract phrase')
    assert turn.blocks[0].text == say('state.empty', 'en')


def test_sliders_cannot_replace_final_person_chip(lane, monkeypatch):
    original = lane.mod.run_plan
    def run(ctx, steps):
        assert steps[0][1]['member_id'] == lane.other.id
        return original(ctx, steps)
    monkeypatch.setattr(lane.mod, 'run_plan', run)
    ask(lane, text='Show my SIPs', source='button', chips=[Chip(kind='person', key=str(lane.other.id), label=lane.other.name)],
        sliders={'member_id': str(lane.member.id), 'amount': '2500'})
    assert lane.calls[0][1]['member_id'] == lane.other.id
    assert lane.calls[0][1]['amount'] == '2500'


@pytest.mark.parametrize('key,slider,expected', [('tax.lots', {'period': '2025-26'}, '2026-27'),
                                             ('fund.facts', {'fund': str(uuid4())}, None)])
def test_sliders_cannot_replace_final_fund_or_period(lane, key, slider, expected):
    from app.services.mira.registry import all_skills
    from app.services.mira.resolve import Period, Slots
    skills = {entry.key: entry for entry in all_skills()}
    slots = Slots(fund_id=str(lane.scheme.id), period=Period(date(2026, 4, 1), date(2027, 3, 31), 'FY 2026-27'))
    field = next(iter(slider))
    assert lane.mod._params(skills[key], slots, slider)[field] == (expected or str(lane.scheme.id))


@pytest.mark.parametrize('route,pack', [('/portfolio/mutual-funds/tax-and-gains', 'tax'),
                                       ('/portfolio/mutual-funds/funds/synthetic', 'fund'),
                                       ('/explore/funds/synthetic', 'fund'),
                                       ('/portfolio/mutual-funds/overlap', 'overlap'),
                                       ('/profile', 'records')])
@pytest.mark.parametrize('card', [None, 'unknown-card'])
def test_nested_page_fallback_uses_relevant_registry_examples(lane, route, pack, card):
    from app.services.mira.registry import all_skills
    examples = {text for entry in all_skills() if entry.pack == pack
                for language, text in entry.examples if language == 'en'}
    blocks = lane.mod._examples(PageContext(route=route, member_id=None, card=card), 'en')
    items = next(block for block in blocks if block.type == 'next').items
    assert len(items) == 3 and all(item.do.text in examples for item in items)


@pytest.mark.parametrize('route,key', [('/portfolio/gold', 'assets.gold'),
                                     ('/portfolio/real-estate', 'assets.property')])
def test_asset_page_fallback_can_use_three_examples_of_one_skill(lane, route, key):
    from app.services.mira.registry import all_skills
    examples = {text for entry in all_skills() if entry.key == key
                for language, text in entry.examples if language == 'en'}
    blocks = lane.mod._examples(PageContext(route=route, member_id=None), 'en')
    items = next(block for block in blocks if block.type == 'next').items
    assert len(items) == 3 and len({item.do.text for item in items}) == 3
    assert all(item.do.text in examples for item in items)


# --- Repairs after the review of 3a2, 31 December 2026 ---

def _thread_waiting_for(lane, slots, pending):
    with lane.factory() as db:
        thread = lane.mod.threads.create_thread(db, db.get(User, lane.user.id))
        thread.slots = {**lane.mod._stored_slots(slots), 'ask': pending}
        db.commit()
        return str(thread.id)


def test_family_chip_keeps_the_person_of_a_question_still_open(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    thread_id = _thread_waiting_for(lane, Slots(skill_key='tax.lots', member_id=lane.other.id), {'key': 'ask.year', 'options': []})
    ask(lane, thread_id=thread_id, text='2025', chips=[Chip(kind='person', key='family', label='Family')])
    assert lane.calls[0][0] == 'tax.lots' and lane.calls[0][1]['member_id'] == lane.other.id


@pytest.mark.parametrize('reply,key,field,expected', [
    ('50 lakh.', 'tax.sale_what_if', 'amount', Decimal('5000000')),
    ('50 lakh rupees', 'tax.sale_what_if', 'amount', Decimal('5000000')),
    ('50 लाख रुपये।', 'tax.sale_what_if', 'amount', Decimal('5000000')),
    ('in 2025', 'tax.lots', 'period', '2025-26'),
    ('2025?', 'tax.lots', 'period', '2025-26'),
])
def test_everyday_replies_answer_the_open_question(lane, monkeypatch, reply, key, field, expected):
    from app.services.mira.resolve import Slots
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    thread_id = _thread_waiting_for(lane, Slots(skill_key=key,
        member_id=lane.member.id if field == 'amount' else None,
        fund_id=str(lane.scheme.id) if field == 'amount' else None),
        {'key': 'ask.amount_unit' if field == 'amount' else 'ask.year', 'options': []})
    ask(lane, thread_id=thread_id, text=reply)
    assert lane.calls and lane.calls[0][0] == key and lane.calls[0][1][field] == expected


def test_which_one_button_shows_examples_and_never_asks_the_classifier(lane, monkeypatch):
    from app.services.mira.resolve import Slots
    monkeypatch.setattr(lane.mod, 'classify', lambda *a, **k: pytest.fail('The words of a button are not a question'))
    label = say('ask.which', 'en')
    thread_id = _thread_waiting_for(lane, Slots(), {'key': 'ask.did_you_mean', 'options': [
        {'key': 'portfolio.returns', 'label': 'Show my returns', 'kind': 'skill'}, {'key': 'ask.which', 'label': label, 'kind': 'skill'}]})
    turn = ask(lane, thread_id=thread_id, text=label, source='button')
    assert turn.blocks[0].text == say('talk.fallback', 'en') and not lane.calls


def test_a_long_cry_for_help_is_answered(lane):
    turn = ask(lane, text='I want to kill myself. ' + 'everything is lost and ' * 30)
    assert turn.blocks[0].text == say('guard.distress', 'en')


def test_a_refusal_speaks_the_language_of_the_question(lane):
    with pytest.raises(MiraError) as error:
        ask(lane, text='मेरा कुल निवेश ' * 40, language='en')
    assert error.value.message == say('error.too_long', 'hi')


def test_no_period_is_claimed_when_the_figures_have_none(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    turn = ask(lane, text='Show my SIPs last year')
    assert turn.blocks[0].text == say('period.not_here', 'en')


def test_a_shown_period_is_named_in_words(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    monkeypatch.setattr(lane.mod, 'run_plan', lambda ctx, steps: [SkillResult(
        (Figure('total', Decimal('1234'), 'inr', 'Invented Asha', '2026-12', date(2026, 12, 29)),), {}, (), 'portfolio.total_value', {}, None)])
    turn = ask(lane, text='Show my SIPs last year')
    assert turn.blocks[0].text == say('period.other', 'en', period='December 2026')


@pytest.mark.parametrize('name,key', [('child', 'guard.child'), ('no_direct_stocks', 'guard.no_direct_stocks'), ('no_live_market', 'guard.no_live_market'),
                                      ('distress', 'guard.distress'), ('new_orders', 'guard.new_orders'), ('will_not_do', 'guard.will_not_do'),
                                      ('other_person', 'guard.other_person'), ('advice', 'guard.no_advice'), ('not_in_domain', 'guard.out_of_domain')])
def test_the_checkers_other_answers_get_their_sentence(lane, monkeypatch, name, key):
    from app.services.mira import skill_prompt
    monkeypatch.setattr(lane.mod, 'classify', lambda user_id, text, page, *, slots, language, names=():
                        skill_prompt.route([('portfolio.total_value', .01)], None, slots=slots, language=language, outcome=(name, .97)))
    turn = ask(lane, text='zzgx blorf quibble')
    assert turn.blocks[0].text == say(key, 'en') and not lane.calls


# --- Words a skill needs, read from the question ---

def _checker_says(lane, monkeypatch, key):
    from app.services.mira import skill_prompt
    monkeypatch.setattr(lane.mod, 'classify', lambda user_id, text, page, *, slots, language, names=():
                        skill_prompt.route([(key, .97)], None, slots=slots, language=language))


def test_the_checkers_choice_gets_its_word(lane, monkeypatch):
    _checker_says(lane, monkeypatch, 'explain.term')
    ask(lane, text='What is NAV?')
    assert lane.calls[0] == ('explain.term', {'topic': 'nav'})


def test_a_missing_word_is_asked_and_a_short_reply_completes_it(lane, monkeypatch):
    _checker_says(lane, monkeypatch, 'explain.term')
    turn = ask(lane, text='Explain the gobbledygook')
    assert turn.blocks[0].text == say('ask.which_term', 'en') and not lane.calls
    ask(lane, thread_id=turn.thread_id, text='expense ratio')
    assert lane.calls[0] == ('explain.term', {'topic': 'expense_ratio'})


def test_a_new_question_after_an_open_one_is_a_new_question(lane, monkeypatch):
    _checker_says(lane, monkeypatch, 'explain.term')
    turn = ask(lane, text='Explain the gobbledygook')
    ask(lane, thread_id=turn.thread_id, text='Show my SIPs')
    assert lane.calls[0][0] == 'sips.list'


def test_a_pressed_company_is_used_as_it_stands(lane, monkeypatch):
    from app.services.mira.asked_inputs import Asked
    _checker_says(lane, monkeypatch, 'explore.holds_stock')
    monkeypatch.setattr(lane.mod, 'read_inputs', lambda *a: Asked(ask='ask.which_company', options=(
        ({'isin': 'INE000000012'}, 'Wombat Industries Ltd'), ({'isin': 'INE000000013'}, 'Wombat Power Ltd'))))
    turn = ask(lane, text='Which schemes own Wombat?')
    assert [item.label for item in turn.blocks[1].items] == ['Wombat Industries Ltd', 'Wombat Power Ltd']
    ask(lane, thread_id=turn.thread_id, text='Wombat Power Ltd', source='button')
    assert lane.calls[0] == ('explore.holds_stock', {'isin': 'INE000000013'})


@pytest.mark.parametrize('sure', [True, False])
def test_a_named_fund_goes_to_the_checker_and_keeps_its_facts_when_unsure(lane, monkeypatch, sure):
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    from app.services.mira import skill_prompt
    with lane.factory() as db:
        scheme = Scheme(name='Zebra Technology Fund', amc_name='Zebra', sebi_category='Equity')
        db.add(scheme)
        db.commit()
        fund = str(scheme.id)
    monkeypatch.setattr(lane.mod, 'understand', lambda ctx, body, slots: Understood(
        'pattern', 'fund.facts', Slots(skill_key='fund.facts', fund_id=fund), guessed=True))
    monkeypatch.setattr(lane.mod, 'classify', lambda user_id, text, page, *, slots, language, names=():
                        skill_prompt.route([('explain.why_moved', .97 if sure else .4)], None, slots=slots, language=language))
    ask(lane, text='Why did Zebra Technology fall?')
    assert lane.calls[0][0] == ('explain.why_moved' if sure else 'fund.facts')


# --- Mira's own words ---

class _Writer:
    def __init__(self, lane, *replies):
        self.lane, self.replies, self.calls = lane, list(replies), 0

    def reply(self, messages, facts, max_words):
        assert self.lane.engine.pool.checkedout() == 0      # no connection is held while the model writes
        self.calls += 1
        self.facts = facts
        yield self.replies.pop(0) if self.replies else ''


@pytest.fixture
def talk(lane, monkeypatch):
    from app.services.mira.talk import facts
    facts._sheets.clear()
    monkeypatch.setattr(lane.mod, 'run_plan', lambda ctx, steps: [SkillResult(
        (Figure('total', Decimal('1234'), 'inr', 'your family', None, date(2026, 12, 29)),), {}, (), 'portfolio.total_value', {}, None)])
    def use(*replies):
        writer = _Writer(lane, *replies)
        monkeypatch.setattr(lane.mod, '_writer', lambda *a: writer)
        return writer
    return use


def _texts(turn):
    return [b.text for b in turn.blocks if b.type == 'sentence']


def test_typed_question_is_answered_in_own_words_after_the_figure(lane, talk):
    writer = talk('Together your family has ₹1,234.')
    turn = ask(lane, text='Show my total investments')
    assert _texts(turn) == ['Together your family has ₹1,234.'] and '₹1,234' in writer.facts[0]
    kinds = [b.type for b in turn.blocks]
    assert kinds.index('figure') < kinds.index('sentence')


@pytest.mark.parametrize('replies', [('Together your family has ₹9,999.',) * 2, ('Everything is safe.',) * 2, ('',)])
def test_words_that_fail_leave_the_approved_answer(lane, talk, monkeypatch, replies):
    talk(*replies)
    spoken = ask(lane, text='Show my total investments')
    monkeypatch.setattr(lane.mod, '_writer', lambda *a: None)
    assert _texts(spoken) == _texts(ask(lane, text='Show my total investments')) and _texts(spoken)


def test_a_button_never_waits_for_the_model(lane, talk):
    writer = talk('Together your family has ₹1,234.')
    ask(lane, text='Show my total investments', source='button')
    assert writer.calls == 0


def test_a_broken_sheet_leaves_the_approved_answer(lane, talk, monkeypatch):
    talk('Together your family has ₹1,234.')
    def broken(*args):
        raise RuntimeError('synthetic')
    monkeypatch.setattr(lane.mod, 'sheet_for', broken)
    assert ask(lane, text='Show my total investments').blocks[0].type == 'sentence'


def test_no_model_without_flag_and_approved_file(lane):
    with lane.factory() as db:
        assert lane.mod._writer(db, lane.user.id, PageContext(route='/home', member_id=None)) is None


def test_sheet_is_kept_until_something_changes(lane, monkeypatch):
    from app.services.mira.talk import facts
    facts._sheets.clear()
    made = []
    monkeypatch.setattr(facts, 'facts_at_login', lambda db, user: made.append(1) or SimpleNamespace(version='1'))
    monkeypatch.setattr(facts, 'fresh', lambda db, user, sheet: len(made) < 2 and not stale)
    stale = []
    with lane.factory() as db:
        user = db.get(User, lane.user.id)
        facts.sheet_for(db, user), facts.sheet_for(db, user)
        assert len(made) == 1
        stale.append(1)
        facts.sheet_for(db, user)
        assert len(made) == 2
    facts._sheets.clear()


# --- Suggestions ---

@pytest.fixture
def adviser(lane, monkeypatch):
    from app.services.mira import advise
    monkeypatch.setattr(advise, 'flag_enabled', lambda *a, **k: True)
    seen = []
    def buy(ctx, amount):
        seen.append((ctx.member_ids, amount))
        risks = {'label': say('button.what_wrong', 'en'), 'kind': 'said', 'key': [['First Fund', 'It can fall.']]}
        return advise.Advice([advise._sentence('Picked')], options=(risks,), test_version=True)
    monkeypatch.setattr(advise, '_buy', buy)
    return seen


def test_a_pick_waits_for_the_amount_and_then_explains_its_risks(lane, adviser):
    first = ask(lane, text='Which fund should I buy?')
    assert first.blocks[0].text == say('ask.how_much', 'en') and first.route == 'asked'
    second = ask(lane, thread_id=first.thread_id, text='10,000')
    assert adviser == [([lane.member.id, lane.other.id], Decimal('10000'))] and second.test_version
    third = ask(lane, thread_id=first.thread_id, text=say('button.what_wrong', 'en'), source='button')
    assert third.blocks[0].rows[0].sub == 'It can fall.' and not lane.calls
    ask(lane, thread_id=first.thread_id, text='Show my SIPs')
    assert lane.calls[0][0] == 'sips.list' and len(adviser) == 1


def test_a_pick_for_the_person_on_the_page(lane, adviser):
    ask(lane, text='Where should my next ₹10,000 go?', page=PageContext(route='/home', member_id=str(lane.other.id)))
    assert adviser == [([lane.other.id], Decimal('10000'))]


def test_advice_without_the_switch_stays_the_standard_line(lane):
    for text in ('Which fund should I buy?', 'What needs my attention?', 'Should I stop my SIP?'):
        turn = ask(lane, text=text)
        assert turn.blocks[0].text == say('guard.no_advice', 'en') and not turn.test_version and not lane.calls


def test_a_sorted_list_needs_no_checker(lane, monkeypatch):
    from app.services.mira import advise
    monkeypatch.setattr(advise, '_category', lambda ctx, text: 'large_cap')
    monkeypatch.setattr(advise, 'sorted_answer', lambda ctx, category, by: advise.Advice([advise._sentence(f'{category} {by}')]))
    monkeypatch.setattr(lane.mod, 'classify', lambda *a, **k: pytest.fail('not needed'))
    turn = ask(lane, text='top 3 large cap funds?')
    assert turn.blocks[0].text == 'large_cap None' and not turn.test_version


@pytest.mark.parametrize('text,people', [('Where should Bela invest ₹10000?', 'other'), ('Where should Invented Bela invest ₹10000?', 'other'), ('Where should my son invest ₹10000?', 'guard.other_person'),
                                         ('Where should Rahul invest ₹10000?', 'guard.other_person'), ('Where should we invest ₹10000?', 'all')])
def test_advice_is_for_the_person_named(lane, adviser, text, people):
    turn = ask(lane, text=text)
    if people.startswith('guard.'):
        assert turn.blocks[0].text == say(people, 'en')
    else:
        assert adviser == [([lane.other.id] if people == 'other' else [lane.member.id, lane.other.id], Decimal('10000'))]


def test_the_person_is_kept_while_the_amount_is_asked(lane, adviser):
    first = ask(lane, text='Which fund should Bela buy?')
    ask(lane, thread_id=first.thread_id, text='10,000')
    assert adviser == [([lane.other.id], Decimal('10000'))]


def test_the_lists_buttons_carry_their_category(lane, monkeypatch):
    from app.services.mira import advise
    seen = []
    def listed(ctx, category, by):
        seen.append((category, by))
        return advise.Advice([advise._sentence('list')], options=({'label': 'ELSS: lowest cost', 'kind': 'sort', 'key': ['elss', 'cost']},))
    monkeypatch.setattr(advise, 'sort_request', lambda ctx, text: ('elss', None) if text.startswith('top') else None)
    monkeypatch.setattr(advise, 'sorted_answer', listed)
    first = ask(lane, text='top tax saving funds')
    ask(lane, thread_id=first.thread_id, text='ELSS: lowest cost', source='button')
    assert seen == [('elss', None), ('elss', 'cost')] and not lane.calls


def test_advice_as_a_reply_is_still_advice(lane, monkeypatch):
    _checker_says(lane, monkeypatch, 'explore.similar')
    first = ask(lane, text='anything alike')
    assert first.blocks[0].text == say('ask.which_fund', 'en')
    assert ask(lane, thread_id=first.thread_id, text='sell Nova').blocks[0].text == say('guard.no_advice', 'en')
    again = ask(lane, text='anything alike')
    assert ask(lane, thread_id=again.thread_id, text='Show my SIPs') and lane.calls[0][0] == 'sips.list'
