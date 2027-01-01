"""Question orchestration. Each worker owns its sessions; no model owns a connection."""
import asyncio
import calendar
import json
import re
import threading
import time
from contextvars import ContextVar
from dataclasses import asdict, replace
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import or_, select

from app.db.session import SessionLocal
from app.models.assets import Asset
from app.models.enums import ImportStatus
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraFeedback, MiraThread, MiraTurn
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.import_.crypto import encrypt_bytes
from app.services.mira import guards, memory, threads, where, whose
from app.services.mira import advise as advice_answers
from app.services.mira.advice_rules import is_advice
from app.services.mira.asked_inputs import completes, read_inputs
from app.services.mira.compose import compose
from app.services.mira.errors import MiraError
from app.services.mira.dates import today_ist
from app.services.mira.followups import period_for
from app.services.mira.jobs import engine as jobs
from app.services.mira.jobs.recipe import Source
from app.services.mira.jobs.say import read_request
from app.services.mira.limits import check_length, end_turn, take_turn
from app.services.mira.patterns import match_pattern
from app.services.mira.receipts import save_receipt
from app.services.mira.registry import all_skills
from app.services.mira.numbers import field_number, words_to_digits
from app.services.mira.resolve import Period, Slots, name_spans, read_amounts, read_periods
from app.services.mira.run import run_plan
from app.services.mira.schemas import (ActionBlock, Ask, FigureBlock, Next, NextBlock, Open,
                                      ReceiptAction, SentenceBlock, Turn, TurnIn)
from app.services.mira.skills.base import SkillContext
from app.services.mira.skills.shared import period_words
from app.services.mira.model_client import ModelClient
from app.services.mira.skill_prompt import approved_model, classify
from app.services.mira.status import load_status
from app.services.settings import flag_enabled
from app.services.mira.talk.converse import QUICK_SECONDS, needs_words, own_words, without_words
from app.services.mira.talk.facts import answer_sheet, sheet_for
from app.services.mira.templates import say, sentences
from app.services.mira.understand import Understood, _language, understand
from app.services.mira.verify import verify

_request_started = ContextVar('mira_request_started', default=None)
_cleanups: set[asyncio.Task] = set()


def _sentence(key, language):
    text = say(key, language)
    return SentenceBlock(type='sentence', text=text, plain=text.replace('**', ''))


def _buttons(items):
    return NextBlock(type='next', style='pills', plain=' '.join(i.label for i in items), items=items)


def _examples(page, language):
    record_degraded('mira', 'fallback', 'turns', 'unrecognised')
    path = page.route.split('?', 1)[0].strip('/').split('/')
    section = path[0]
    if path[:2] == ['portfolio', 'mutual-funds'] and len(path) > 2:
        section = path[2]
    elif path[0] == 'portfolio' and len(path) > 1:
        section = path[1]
    elif path[:2] == ['explore', 'funds']:
        section = 'funds'
    pack = {'fund': 'fund', 'funds': 'fund', 'explore': 'explore', 'tax': 'tax', 'tax-and-gains': 'tax',
            'overlap': 'overlap', 'journal': 'journal', 'vault': 'vault', 'profile': 'records'}.get(section, 'portfolio')
    entries = all_skills()
    asset = {'gold': 'assets.gold', 'real-estate': 'assets.property'}.get(section)
    if asset:
        entries = tuple(entry for entry in entries if entry.key == asset)
    entries = sorted(entries, key=lambda s: (s.card != page.card if page.card else False, s.pack != pack, s.key))
    examples, more = [], []
    for entry in entries:
        texts = [text for lang, text in entry.examples if lang == language]
        if not texts and language == 'hi':
            texts = [text for lang, text in entry.examples if lang == 'hi-en']
        more.extend(texts)
        text = texts[0] if texts else None
        if text and text not in examples:
            examples.append(text)
        if len(examples) == 3:
            break
    for text in more:
        if len(examples) == 3:
            break
        if text not in examples:
            examples.append(text)
    return [_sentence('talk.fallback', language), _buttons([Next(label=t, do=Ask(kind='ask', text=t)) for t in examples])]


def _owned_thread(db, user, body):
    family = any(c.kind == 'person' and c.key == 'family' for c in body.chips or [])
    page = body.page.model_dump()
    if family:
        page['member_id'] = None
    if body.thread_id is None:
        return threads.create_thread(db, user, member_scope=page['member_id'], page_context=page)
    try:
        key = UUID(body.thread_id)
    except ValueError:
        raise MiraError('not_found', body.language) from None
    thread = db.scalar(select(MiraThread).where(MiraThread.id == key, MiraThread.user_id == user.id,
        or_(MiraThread.expires_at.is_(None), MiraThread.expires_at > datetime.now(timezone.utc))))
    if thread is None:
        raise MiraError('not_found', body.language)
    if family:
        thread.member_scope, thread.page_context = None, page
    return thread


def _slots(raw):
    raw = dict(raw or {})
    raw.pop('ask', None)
    if raw.get('member_id'):
        raw['member_id'] = UUID(raw['member_id'])
    if raw.get('amount'):
        raw['amount'] = Decimal(raw['amount'])
    if raw.get('period'):
        from datetime import date
        p = raw['period']
        raw['period'] = Period(date.fromisoformat(p['start']), date.fromisoformat(p['end']), p['label'])
    return Slots(**raw)


def _stored_slots(slots):
    raw = asdict(slots)
    for key in ('member_id', 'amount'):
        if raw[key] is not None:
            raw[key] = str(raw[key])
    if raw['period']:
        raw['period']['start'] = raw['period']['start'].isoformat()
        raw['period']['end'] = raw['period']['end'].isoformat()
    return raw


def _context(db, user, language):
    members = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)))
    label = members[0].name if len(members) == 1 else ('your family' if language == 'en' else 'आपका परिवार')
    ctx = SimpleNamespace(db=db, user=user, member_ids=[m.id for m in members], members=members,
                          member_label=label, language=language, today=today_ist())
    try:
        from app.services.mira.memory import person_aliases
    except ImportError:
        ctx.memories = {}
        record_degraded('mira', 'memory_aliases_missing', 'turns', 'missing')
    else:
        ctx.memories = person_aliases(db, user)
    return ctx


def _validate_page(ctx, body):
    try:
        family = any(c.kind == 'person' and c.key == 'family' for c in body.chips or [])
        ids = [] if family else [body.page.member_id, *(c.key for c in body.chips or [] if c.kind == 'person')]
        for value in filter(None, ids):
            require_member(ctx.db, ctx.user.id, UUID(value))
        funds = [body.page.scheme_id, *(c.key for c in body.chips or [] if c.kind == 'fund')]
        for value in filter(None, funds):
            if ctx.db.get(Scheme, UUID(value)) is None:
                raise MiraError('not_found', body.language)
    except (ValueError, HTTPException):
        raise MiraError('not_found', body.language) from None


def _params(entry, slots, sliders, today=None, inputs=None):
    values = {'member_id': slots.member_id, 'scheme_id': slots.fund_id, 'fund_id': slots.fund_id, 'fund': slots.fund_id,
              'amount': slots.amount}
    if slots.period:
        period = period_for(entry, slots.period, today or today_ist())
        values.update(period=period, start=slots.period.start, end=slots.period.end)
    # Sliders change calculator inputs, never the person, fund or period already chosen.
    selected = {'member_id', 'scheme_id', 'fund_id', 'fund', 'period', 'start', 'end'}
    values.update({key: value for key, value in (sliders or {}).items() if key not in selected})
    values.update(inputs or {})
    return {k: v for k, v in values.items() if k in entry.inputs.model_fields and v is not None}


def _choices(understood, body):
    key = understood.skill_key or match_pattern(body.text) or understood.slots.skill_key
    if not key:
        return understood
    slots = replace(understood.slots, skill_key=key)      # a person named in the question stays, also on the family view
    chosen = {chip.kind: chip.key for chip in body.chips or []}
    if body.source != 'button' or not chosen:
        return replace(understood, slots=slots)
    if chosen.get('person') and chosen['person'] != 'family':
        slots = replace(slots, member_id=UUID(chosen['person']))
    if chosen.get('fund'):
        slots = replace(slots, fund_id=chosen['fund'])
    if chosen.get('period'):
        value = chosen['period']
        if re.fullmatch(r'\d{4}-\d{2}', value):
            try:
                start = date.fromisoformat(value + '-01')
            except ValueError:
                raise MiraError('not_found', body.language) from None
            periods = [Period(start, start.replace(day=calendar.monthrange(start.year, start.month)[1]), value)]
        else:
            periods = read_periods(value, today_ist())
        if len(periods) == 1:
            slots = replace(slots, period=periods[0])
        else:
            chosen.pop('period')
    matching = {'person': 'ask.which_person', 'fund': 'ask.which_fund', 'period': 'ask.year'}
    resolved = understood.ask and any(kind in chosen and understood.ask.text == say(ask_key, understood.language)
                                      for kind, ask_key in matching.items())
    if resolved:
        return replace(understood, route='button', skill_key=key, slots=slots, ask=None, options=())
    return replace(understood, slots=slots)


def _checked(ctx, understood, results):
    blocks = compose(ctx, understood, results)
    problems = verify(blocks, results, ask=understood.ask)
    bad = {p.block for p in problems}
    for problem in problems:
        record_degraded('mira', 'figure_check', 'turns', problem.code)
    blocks = [block for i, block in enumerate(blocks) if i not in bad]
    if problems:
        blocks.append(_sentence('error.figure_check', understood.language))
    if not guards.guard_blocks(blocks):
        record_degraded('mira', 'guard', 'turns', 'guard')
        blocks = [block for block in blocks if guards.guard_blocks([block])]
    return blocks


def _period_note(entry, period, results, text, today, language):
    """Say it when the figures below are not for the period the person asked about."""
    if period is None:
        return None
    fields = entry.inputs.model_fields
    if 'period' not in fields:
        numbers = any(f.unit not in ('text', 'date') for r in results for f in r.figures)
        asked = numbers and not {'start', 'end'} & fields.keys() and read_periods(text, today)
        return say('period.not_here', language) if asked else None
    if period_for(entry, period, today) is not None:
        return None
    shown = next((f.period for r in results for f in r.figures if f.period), None) or fields['period'].default
    if not isinstance(shown, str):
        return say('period.not_here', language)
    try:
        shown = period_words(shown, language)
    except (ValueError, IndexError):
        pass                              # "2025-26" is already how people write a tax year
    return say('period.other', language, period=shown)


def _plain(value):
    return value if value is None or isinstance(value, (str, list)) else str(value)


def _pending(understood):
    if not understood.ask:
        return None
    keys = ('ask.which_fund', 'ask.which_person', 'ask.year', 'ask.amount_unit', 'ask.how_much', 'ask.did_you_mean', 'ask.which')
    key = next((key for key in keys if understood.ask.text.startswith(
        sentences()[key][understood.language][0].split('{', 1)[0])), 'ask.which')
    kind = {'ask.which_fund': 'fund', 'ask.which_person': 'person', 'ask.year': 'period'}.get(key, 'skill')
    return {'key': key, 'options': [{'key': o.key, 'label': o.label, 'kind': kind} for o in understood.options]}


def _amount_reply(said):
    """One amount and nothing else: "50000", "about 2 lakh", "दो लाख", "50000 ka". A new question is no reply."""
    words = re.sub(r'^(?:about|around|approx\w*|roughly|nearly|lagbhag|karee?b|only|sirf|लगभग|करीब|क़रीब|सिर्फ)\s+|'
                   r'\s+(?:ka|ke|ki|का|के|की|only|hi|ही|worth|rs\.?|rupees?|rupa[iy][ae]?|rupaye|रुपये|रुपए|रुपया)$', '', said, flags=re.I).strip()
    words = re.sub(r'(?<=\d)\s+(?=\d{3}(?!\d))', '', words)                        # "75 000"
    if field_number(words) is None or len(re.findall(r'\d[\d,.]*', words_to_digits(words + ' '))) > 1:
        return None                       # "1 lakh 42 thousand": never half of it
    found = read_amounts(words) or read_amounts('₹' + words.lstrip('₹ '))      # "10,000" answers "how much?"
    return found[0].value if len(found) == 1 else None


def _reply_to_ask(ctx, body, slots, pending):
    if not pending:
        return None
    text = body.text.strip()
    language = _language(text, body.language)
    said = text.rstrip(' .?!।')
    year = re.sub(r'^in\s+|\s+(?:mein|me|में)$', '', said, flags=re.I)
    choice = next((o for o in pending.get('options', []) if o['label'] in (text, said)), None)
    if choice is None and pending['key'] == 'ask.which_person':
        def member_of(option):
            value = json.loads(option['key']) if option['kind'] == 'input' else option['key']
            return str(value.get('member_id') if isinstance(value, dict) else value)
        def means(name):                  # the whole reply is the name, in either script
            return (0, len(said)) in name_spans(said, name)
        matches = [o for o in pending.get('options', []) if o['kind'] in ('person', 'input') and (
            any(means(part) for part in (o['label'], *o['label'].split())) or
            any(means(alias) and str(member) == member_of(o) for alias, member in ctx.memories.items()))]
        if len(matches) == 1:
            choice = matches[0]
    if choice:
        kind, value = choice['kind'], choice['key']
        if kind == 'skill':
            if value not in {s.key for s in all_skills()}:
                return Understood('asked', None, slots, ask=Ask(kind='ask', text=say('ask.which', language)), language=language)
            slots = replace(slots, skill_key=value)
        elif kind == 'person':
            if value == 'family':
                slots = replace(slots, member_id=None)
            else:
                try:
                    require_member(ctx.db, ctx.user.id, UUID(value))
                except (ValueError, HTTPException):
                    raise MiraError('not_found', language) from None
                slots = replace(slots, member_id=UUID(value))
        elif kind == 'sort':
            return Understood('button', advice_answers.SORT, slots, language=language, question=text, inputs={'sort': value})
        elif kind == 'said':
            return Understood('button', advice_answers.SAID, slots, language=language, question=text, inputs={'rows': value})
        elif kind == 'input':             # the thread is ours: what the button stands for was written by read_inputs
            return Understood('button', slots.skill_key, slots, language=language, question=text, inputs=json.loads(value) if isinstance(value, str) else value)
        elif kind == 'fund':
            if ctx.db.get(Scheme, UUID(value)) is None:
                raise MiraError('not_found', language)
            slots = replace(slots, fund_id=value)
        elif kind == 'period':
            periods = read_periods(value, ctx.today)
            if len(periods) != 1:
                return None
            slots = replace(slots, period=periods[0])
    elif pending['key'] in ('ask.amount_unit', 'ask.how_much') and (amounts := _amount_reply(said)):
        slots = replace(slots, amount=amounts)
    elif pending['key'] == 'ask.year' and re.fullmatch(
            r'(?:\d{4}|(?:FY\s*)?\d{4}-\d{2}|(?:last|this) year|pichhle? saal|पिछले साल)', year, re.I):
        value = f'FY {year}-{str(int(year) + 1)[2:]}' if re.fullmatch(r'\d{4}', year) else year
        periods = read_periods(value, ctx.today)
        if len(periods) != 1:
            return None
        slots = replace(slots, period=periods[0])
    elif pending['key'] in ('ask.which_fund', 'ask.which_funds', 'ask.which_company', 'ask.which_category', 'ask.which_term',
                            'ask.which_paper') and slots.skill_key and completes(said) and (
                                slots.skill_key in advice_answers.KEYS or not is_advice(said)):
        slots = replace(slots, fund_id=None)      # read_inputs looks the words up and asks again when it finds nothing
    else:
        return None
    return Understood('button', slots.skill_key, slots, language=language, question=text)


def _has_data(db, user_id, member_ids):
    return bool(db.scalar(select(Folio.id).where(Folio.household_member_id.in_(member_ids)).limit(1)) or
                db.scalar(select(Asset.id).where(Asset.user_id == user_id, Asset.status == 'active').limit(1)))


def _needs_person(understood, asks_advice, suggests):
    """Is "my" in this question about somebody's money? Not when the answer is the same for everybody."""
    if asks_advice or understood.wants_advice:
        return suggests                       # without suggestions there is one sentence for all
    if understood.slots.member_id or understood.sentence or understood.out_of_domain:
        return False
    if understood.ask and understood.ask.text == say('ask.which_person', understood.language):
        return False
    keys = [understood.skill_key] if not understood.ask else [understood.slots.skill_key, *(o.key for o in understood.options)]
    known = {s.key for s in all_skills()}
    return any(key in known and whose.personal(key) for key in keys)


def save_turn(db, user, body, turn, skill_results=(), slots=None, *, offer_memory=True, pending=None):
    started = _request_started.get() or time.monotonic()
    row = db.get(MiraTurn, UUID(turn.id))
    if row is None:
        row = MiraTurn(id=UUID(turn.id), user_id=user.id, thread_id=UUID(turn.thread_id))
        db.add(row)
    row.question_encrypted = encrypt_bytes(turn.question.encode())
    row.language, row.route_step = turn.language, turn.route
    texts = {getattr(block, 'text', None) for block in turn.blocks}
    refused = {say(key, turn.language) for key in sentences() if key.startswith('guard.')}
    row.outcome = ('failed' if say('error.figure_check', turn.language) in texts else
                   'refused' if texts & refused else 'asked' if pending or turn.route == 'asked' else 'answered')
    row.skill_keys = [key for key, _ in skill_results]
    db.flush()
    # A receipt belongs to exactly one execution, including a result with no figures.
    for key, result in skill_results:
        receipt_id = save_receipt(db, row, key, result)
        from app.services.mira.money_text import show
        for block in turn.blocks:
            if isinstance(block, FigureBlock) and block.receipt_id is None and any(
                    block.value == show(f.value, f.unit, turn.language) and
                    (block.caption or '').split('\n')[-1] == f.owner + (' · ' + f.period if f.period else '')
                    for f in result.figures):
                block.receipt_id = receipt_id
        label = say('button.working', turn.language)
        turn.blocks.append(_buttons([Next(label=label, do=ReceiptAction(kind='receipt', id=receipt_id))]))
    pref = load_status(db, user)
    if offer_memory and pref.remember_facts:
        offer = memory.offer_memory(turn.question, turn.language, db=db, user=user, turn_id=row.id, remember_facts=True)
        if offer:
            turn.blocks.append(_buttons([offer]))
    row.blocks = [block.model_dump(mode='json') for block in turn.blocks]
    thread = db.get(MiraThread, row.thread_id)
    thread.last_turn_at = datetime.now(timezone.utc)
    if slots is not None:
        thread.slots = _stored_slots(slots)
    else:
        thread.slots = {k: v for k, v in (thread.slots or {}).items() if k != 'ask'}
    if pending:
        thread.slots = {**thread.slots, 'ask': pending}
    row.duration_ms = max(0, int((time.monotonic() - started) * 1000))
    db.flush()


# Packs whose approved sentence may give way to Mira's own words. Tax, reasons and lists keep theirs: they carry a caution.
_SPOKEN_PACKS = {'portfolio', 'fund', 'sips', 'overlap', 'costs', 'assets'}


def _writer(db, user_id, page):
    on, approved = approved_model(db, user_id)
    return ModelClient(enabled=True, approved_sha=approved, page=page.route) if on and approved else None


def _own_words(db, user, ctx, body, understood, results, blocks, on_step):
    """The answer with Mira's own checked words, or None: then the approved sentences stand."""
    if body.source == 'button':
        return None
    entry = next((s for s in all_skills() if s.key == understood.skill_key), None)
    shown = [b for b in blocks if b.type in ('figure', 'rows', 'chart')]
    unsure = say('error.figure_check', understood.language)
    if entry and (entry.pack not in _SPOKEN_PACKS or entry.key == 'portfolio.second_you' or not shown
                  or any(getattr(b, 'text', None) == unsure for b in blocks)):
        return None
    writer = _writer(db, user.id, body.page)
    if writer is None:
        return None
    member_id, language = understood.slots.member_id, understood.language
    try:
        sheet = sheet_for(db, user)
        if not entry and not needs_words(body.text, sheet):
            return None
        sheet, figures = answer_sheet(db, user, sheet, results, member_id, language)
        if entry and not figures:
            return None
        lead, words = own_words(ctx, body.text, sheet, language, member_id, on_step, writer=writer, release=db.rollback,
                                must=figures, seconds=QUICK_SECONDS)
    except Exception as error:      # talk is an extra: the checked answer is there without it
        db.rollback()
        record_degraded('mira', 'talk_failed', 'turns', type(error).__name__)
        return None
    if words is not None and not guards.guard_blocks([words]):
        record_degraded('mira', 'guard', 'turns', 'guard')
        words = None
    if words is None:
        return [*lead, *blocks] if entry else without_words(lead, sheet, body.text, language)
    facts = sorted((b for b in blocks if b.type not in ('sentence', 'next')), key=lambda b: b.type == 'missing')
    return [*facts, *lead, words, *(b for b in blocks if b.type == 'next')]


def _claim(user_id, body):
    body = body.model_copy(update={'language': _language(body.text, body.language)})
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is None:
            raise MiraError('not_found', body.language)
        status = load_status(db, user)
        if not status.enabled:
            raise MiraError('not_enabled', body.language)
        if not status.consent['mira']:
            raise MiraError('consent_needed', body.language)
        # A cry for help is answered however long it is, and never counted.
        until = None
        if not guards.distress(body.text) and not guards.pressure(body.text):
            check_length(body.text, body.language, db)
            until = take_turn(db, user, datetime.now(timezone.utc), body.language)
        thread_id = str(_owned_thread(db, user, body).id)
        db.commit()
        return until, thread_id


def _release(user_id, until):
    if until is None:
        return
    with SessionLocal() as db:
        end_turn(db, SimpleNamespace(id=user_id), until)
        db.commit()


def _finish(db, user, until, cancelled, finished):
    if not cancelled.is_set():
        if until is not None:
            end_turn(db, user, until)
        db.commit()
        finished.set()


def _answer(user_id, body, on_step, cancelled, until, finished):
    body = body.model_copy(update={'language': _language(body.text, body.language)})
    chips = [chip.model_copy(update={'label': 'your family' if body.language == 'en' else 'आपका परिवार'})
             if chip.kind == 'person' and chip.key == 'family' else chip for chip in body.chips or []]
    with SessionLocal() as db:
        user = db.get(User, user_id)
        thread = _owned_thread(db, user, body)
        turn = Turn(id=str(uuid4()), thread_id=str(thread.id), language=body.language, question=body.text,
                    route='pattern', chips=chips, blocks=[], highlight=None, test_version=False)
        safe = 'guard.distress' if guards.distress(body.text) else 'guard.pressure' if guards.pressure(body.text) else None
        if safe:
            turn.route, turn.blocks = 'advice_rule', [_sentence(safe, body.language)]
            # A safety answer has no memory offer derived from portfolio-related text.
            save_turn(db, user, body, turn, offer_memory=False)
            _finish(db, user, until, cancelled, finished)
            return turn
        ctx = _context(db, user, body.language)
        _validate_page(ctx, body)
        found = where.where(ctx, body.text, body.page, thread_id=thread.id)
        if found:
            save_turn(db, user, body, found)
            _finish(db, user, until, cancelled, finished)
            return found
        draft = read_request(body.text, ctx)
        if draft:
            if cancelled.is_set():
                return turn
            job = None
            if draft['kind'] == 'open':
                label = say(draft['sentence_key'], body.language)
                turn.blocks = [SentenceBlock(type='sentence', text=label, plain=label),
                               _buttons([Next(label=label, do=Open(kind='open', href=draft['href']))])]
            else:
                job = jobs.start(db, user, Source(kind=draft['kind'], text=body.text))
                turn.blocks = [ActionBlock(type='action', plain=job.title, job=job)]
            try:
                if cancelled.is_set():
                    if job:
                        jobs.cancel(db, user, UUID(job.id))
                    return turn
                save_turn(db, user, body, turn)
                _finish(db, user, until, cancelled, finished)
                if cancelled.is_set() and job:
                    db.rollback()
                    jobs.cancel(db, user, UUID(job.id))
            except Exception:
                if job:
                    db.rollback()
                    jobs.cancel(db, user, UUID(job.id))
                raise
            return turn
        # The claim already saved the thread. These are reads, safe to roll back
        # when understand closes its connection at the classifier boundary.
        slots = _slots(thread.slots)
        user_id, member_ids, member_label = user.id, ctx.member_ids, ctx.member_label
        pending = (thread.slots or {}).get('ask')
        said_whose = whose.picked(ctx, body.text, thread.id, pending)
        if not said_whose and not pending and any(c.kind == 'person' and c.key == 'family' for c in body.chips or []):
            said_whose = whose.again(ctx, body.text, thread.id, slots)
        if said_whose:                        # the first question again, now for one person or for everybody
            body = body.model_copy(update={'text': said_whose.question})
            turn.question = said_whose.said_as
        if pending and pending['key'] == whose.ASK:
            pending = None
        understood = _reply_to_ask(ctx, body, slots, pending)
        replied = understood is not None      # the words of a reply or a button are no new question
        family = any(c.kind == 'person' and c.key == 'family' for c in body.chips or [])
        # A year or an amount completes the question about one person; a newly chosen question starts with everybody.
        if replied and family and understood.slots.skill_key != slots.skill_key and not slots.whose:
            understood = replace(understood, slots=replace(understood.slots, member_id=None))
        if not replied:
            goes_on = re.match(r'\s*(?:and|aur|और)(?![\w\u0900-\u097f])', body.text, re.I)
            person = said_whose.member_id if said_whose else whose.follows(ctx, body.text, slots.member_id) if (
                family and slots.whose and goes_on) else None
            if family:
                slots = replace(slots, member_id=None, whose=False)
            if pending and not re.match(r'\s*(?:and|aur|और)\b', body.text, re.I):
                slots = replace(slots, skill_key=None)
            understood = _choices(understand(ctx, body, slots), body)
            if person and not understood.slots.member_id:
                understood = replace(understood, slots=replace(understood.slots, member_id=person))
            understood = replace(understood, slots=replace(understood.slots, whose=bool(family and understood.slots.member_id),
                                                             asked=said_whose.turn if said_whose else ''))
        asks_advice = understood.wants_advice or understood.skill_key in advice_answers.KEYS
        # Explore's own order is a fact, so "best large cap funds" gets the list and no pick.
        listed = (understood.inputs['sort'] if understood.skill_key == advice_answers.SORT else
                  None if replied else advice_answers.sort_request(ctx, body.text))
        whom = None if replied else advice_answers.asked_person(ctx, body.text) or person
        around = not replied and advice_answers.looks_around(body.text) and not understood.skill_key
        names = (*tuple(m.name for m in ctx.members), *ctx.memories.keys())
        ask_whose = whose.options(ctx.members, turn.language) if (
            family and not replied and not said_whose and not listed and whom is None and whose.says_my(body.text)) else []
        suggests = bool(ask_whose) and flag_enabled(db, 'mira_suggestions', account_id=user_id)
        db.close()
        unknown = understood.ask and not understood.options and understood.ask.text == say('ask.which', understood.language)
        if not replied and not listed and not around and (unknown or understood.guessed):
            better = classify(user_id, body.text, body.page.route, slots=understood.slots,
                              language=understood.language, names=names)
            # A named fund without a known question still gets its facts when the checker is not sure either.
            if unknown or better.skill_key or better.wants_advice or better.sentence:
                understood = replace(better, question=understood.question)
        if cancelled.is_set():
            return turn
        turn.language, turn.route = understood.language, 'button' if body.source == 'button' else understood.route
    # A fresh session belongs only to this thread, never the async request or classifier.
    with SessionLocal() as db:
        user = db.get(User, user_id)
        ctx = SkillContext(db, user, member_ids, member_label, today_ist(), turn.language)
        results, executions = [], []
        if len(ask_whose) > 2 and _needs_person(understood, asks_advice or around, suggests) and _has_data(db, user_id, member_ids):
            turn.route = 'asked'
            turn.blocks = [_sentence(whose.ASK, turn.language),
                           _buttons([Next(label=o['label'], do=Ask(kind='ask', text=o['label'])) for o in ask_whose])]
            save_turn(db, user, body, turn, slots=replace(slots, skill_key=None, asked=''), pending={'key': whose.ASK, 'options': ask_whose, 'turn': turn.id})
            _finish(db, user, until, cancelled, finished)
            return turn
        advice = None
        if listed:
            advice = advice_answers.sorted_answer(ctx, *listed)
        elif around or asks_advice or understood.wants_advice:
            if understood.skill_key == advice_answers.SAID:
                advice = advice_answers.Advice(advice_answers.said_rows(understood.inputs['rows']), test_version=True)
            else:
                scope = next((c.key for c in body.chips or [] if c.kind == 'person' and c.key != 'family'), body.page.member_id)
                if any(c.kind == 'person' and c.key == 'family' for c in body.chips or []):
                    scope = None
                scope = understood.slots.member_id if replied else whom or scope      # a name in the question wins
                if scope and not str(scope).startswith('guard.'):
                    person = db.get(HouseholdMember, UUID(str(scope)))
                    ctx = replace(ctx, member_ids=[person.id], member_label=person.name)
                    understood = replace(understood, slots=replace(understood.slots, member_id=person.id))
                elif not replied:
                    understood = replace(understood, slots=replace(understood.slots, member_id=None))
                keep = understood.skill_key if understood.skill_key in advice_answers.KEYS else None
                advice = advice_answers.advise(ctx, body.text, body.page, understood.slots, keep=keep, inputs=understood.inputs)
                if advice and whom in ('guard.other_person', 'guard.child'):
                    db.rollback()             # a pick that nobody sees is not kept
                    user = db.get(User, user_id)
                    advice = advice_answers.Advice([_sentence(whom, turn.language)])
            if advice is None and (around or not understood.wants_advice):
                understood = replace(understood, wants_advice=True, ask=None, skill_key=None)
        if advice:
            turn.route = 'button' if body.source == 'button' else 'asked' if advice.ask else 'advice_rule' if not listed else 'pattern'
            turn.blocks = advice.blocks
            if not guards.guard_blocks(turn.blocks):
                record_degraded('mira', 'guard', 'turns', 'guard')
                turn.blocks = [block for block in turn.blocks if guards.guard_blocks([block])]
            turn.test_version = advice.test_version
            if advice.ask and advice.options:
                turn.blocks.append(_buttons([Next(label=o['label'], do=Ask(kind='ask', text=o['label'])) for o in advice.options]))
            pending = {'key': advice.ask or 'suggest', 'options': list(advice.options)} if advice.ask or advice.options else None
            save_turn(db, user, body, turn, slots=replace(understood.slots, skill_key=advice.keep, amount=None, fund_id=advice.fund), pending=pending)
            _finish(db, user, until, cancelled, finished)
            return turn
        if (understood.slots.skill_key == 'tax.sale_what_if' and understood.ask
                and understood.ask.text == say('ask.how_much', turn.language)):
            # Resolve a person and fund before asking about an ambiguous sale amount.
            understood = replace(understood, skill_key='tax.sale_what_if', ask=None)
        has_data = understood.out_of_domain or understood.wants_advice or understood.sentence or _has_data(db, user_id, member_ids)
        if not has_data:
            turn.blocks = [_sentence('state.empty', turn.language), _buttons([Next(
                label=say('button.add_statement', turn.language), do=Open(kind='open', href='/import'))])]
        elif understood.ask:
            turn.blocks = _checked(ctx, understood, [])
            if understood.options:
                turn.blocks.append(_buttons([Next(label=o.label, do=Ask(kind='ask', text=o.label)) for o in understood.options]))
            elif understood.ask.text == say('ask.which', turn.language):
                turn.blocks = (None if replied else _own_words(db, user, ctx, body, understood, [], [], on_step)) or _examples(body.page, turn.language)
        elif understood.sentence:         # approved words with their own numbers, such as a helpline
            turn.blocks = [_sentence(understood.sentence, turn.language)]
        elif understood.out_of_domain or understood.wants_advice:
            turn.blocks = _checked(ctx, understood, [])
        elif understood.skill_key:
            if understood.skill_key == 'tax.sale_what_if' and understood.inputs:
                values = understood.inputs
                understood = replace(understood, inputs=None, slots=replace(understood.slots,
                    member_id=UUID(str(values['member_id'])) if values.get('member_id') else understood.slots.member_id,
                    fund_id=values.get('fund', understood.slots.fund_id)))
            scoped = [understood.slots.member_id] if understood.slots.member_id else member_ids
            entry = next((s for s in all_skills() if s.key == understood.skill_key), None)
            asked = read_inputs(ctx, entry, body.text, body.page, understood.slots) if entry and not understood.inputs else None
            kept = (pending or {}).get('keep') if replied else None
            if asked and kept and entry.key == 'explain.why_moved' and asked.values.get('kind') in (None, 'fund'):
                asked = replace(asked, values={**asked.values, **kept, **({'kind': 'sector'} if asked.values.get('kind') else {})},
                                options=tuple(({**values, **kept, 'kind': 'sector'}, label) for values, label in asked.options))
            if asked and asked.ask:
                if entry.key == 'tax.sale_what_if':
                    understood = replace(understood, slots=replace(understood.slots,
                        asked=understood.slots.asked or turn.id,
                        member_id=UUID(str(asked.values['member_id'])) if asked.values.get('member_id') else understood.slots.member_id,
                        fund_id=asked.values.get('fund', understood.slots.fund_id)))
                understood = replace(understood, ask=Ask(kind='ask', text=say(asked.ask, turn.language)))
                turn.route, turn.blocks = 'asked', [_sentence(asked.ask, turn.language)]
                pending = {'key': asked.ask, 'keep': {k: _plain(v) for k, v in asked.values.items() if k == 'sector'}, 'options': [{'key': json.dumps({k: _plain(v) for k, v in values.items()}), 'label': label, 'kind': 'input'}
                                                         for values, label in asked.options]}
                if asked.options:
                    turn.blocks.append(_buttons([Next(label=label, do=Ask(kind='ask', text=label)) for _, label in asked.options]))
                elif asked.ask == 'ask.which':
                    turn.blocks = _examples(body.page, turn.language)
                save_turn(db, user, body, turn, slots=understood.slots, pending=pending)
                _finish(db, user, until, cancelled, finished)
                return turn
            if entry:
                step = 'sips' if entry.pack == 'sips' else 'tax' if entry.pack == 'tax' else 'fund' if entry.pack == 'fund' else 'notes' if entry.pack == 'journal' else 'vault' if entry.pack == 'vault' else 'portfolio'
                on_step(say('step.reading_' + step, turn.language))
                params = _params(entry, understood.slots, body.sliders, ctx.today, understood.inputs or asked.values)
                try:
                    results = run_plan(ctx, [(entry.key, params)])
                except MiraError as error:
                    reason = getattr(error, 'reason', None)
                    if reason not in sentences() or not reason.startswith('guard.'):
                        raise
                    turn.blocks = [_sentence(reason, turn.language)]
                    save_turn(db, user, body, turn, slots=understood.slots)
                    _finish(db, user, until, cancelled, finished)
                    return turn
                executions = [(entry.key, r) for r in results]
                on_step(say('step.checking', turn.language))
                turn.blocks = _checked(ctx, understood, results)
                if not replied:
                    # The words are about the person picked, so they answer the question with that name in it.
                    turn.blocks = _own_words(db, user, ctx, body.model_copy(update={'text': turn.question}), understood, results, turn.blocks, on_step) or turn.blocks
                turn.highlight = next((r.card for r in results if r.card), None)
            if not results or not any(r.figures or r.rows or r.missing for r in results):
                turn.blocks = _examples(body.page, turn.language)
            importing = db.scalar(select(Import.id).where(Import.household_member_id.in_(scoped),
                Import.status.in_([ImportStatus.PROCESSING, ImportStatus.PENDING,
                                   ImportStatus.REQUESTING_CAS, ImportStatus.UPLOAD_STARTED])).limit(1))
            if importing:
                turn.blocks.insert(0, _sentence('state.importing', turn.language))
            note = _period_note(entry, understood.slots.period, results, body.text, ctx.today, turn.language) if entry else None
            if note:
                turn.blocks.insert(0, SentenceBlock(type='sentence', text=note, plain=note))
        else:
            turn.blocks = _examples(body.page, turn.language)
        if not cancelled.is_set():
            save_turn(db, user, body, turn, executions, understood.slots, pending=_pending(understood),
                      offer_memory=understood.sentence != 'guard.distress')
            _finish(db, user, until, cancelled, finished)
        return turn


async def answer(user_id: UUID, turn_in: TurnIn, on_step) -> Turn:
    token = _request_started.set(time.monotonic())
    try:
        return await _answer_request(user_id, turn_in, on_step)
    finally:
        _request_started.reset(token)


async def _answer_request(user_id: UUID, turn_in: TurnIn, on_step) -> Turn:
    cancelled = threading.Event()
    finished = threading.Event()
    # Shield the claim so cancellation cannot strand a committed lease before we receive it.
    claim = asyncio.create_task(asyncio.to_thread(_claim, user_id, turn_in))
    try:
        until, thread_id = await asyncio.shield(claim)
    except asyncio.CancelledError:
        async def free_claim():
            until, _ = await claim
            await asyncio.to_thread(_release, user_id, until)
        cleanup = asyncio.create_task(free_claim())
        _cleanups.add(cleanup)
        cleanup.add_done_callback(_cleanups.discard)
        await asyncio.shield(cleanup)
        raise
    try:
        body = turn_in.model_copy(update={'thread_id': thread_id})
        return await asyncio.to_thread(_answer, user_id, body, on_step, cancelled, until, finished)
    finally:
        cancelled.set()
        if not finished.is_set():
            await asyncio.shield(asyncio.to_thread(_release, user_id, until))


def feedback(db, user, turn_id, helpful, reason=None):
    turn = db.scalar(select(MiraTurn).where(MiraTurn.id == turn_id, MiraTurn.user_id == user.id))
    if turn is None:
        raise MiraError('not_found', load_status(db, user).language)
    db.add(MiraFeedback(turn_id=turn.id, helpful=helpful, reason_code=reason))
    db.commit()
