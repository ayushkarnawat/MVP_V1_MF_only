"""Mira's exam on the server: does she find the right answer type, with the files that lie there now?

    python -m app.scripts.mira_exam [--checker SHA256] [--model SHA256] < exam.jsonl

The app's own reader runs, first its rules, then the checker, then the language model. A file is named here by its
fingerprint, so it can be measured before anybody approves it. Only totals are printed, never a question. No
account is read and nothing is saved, except a line in Admin's list of quiet failures when a file does not answer: a made-up family stands in, so questions that need a real fund name are judged by type only.
"""
import argparse
import json
import sys
import time
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from app.models.enums import Relationship
from app.services.mira import advise
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.model_client import MODEL_FILE, start_fingerprint, _digest
from app.services.mira.resolve import Slots
from app.services.mira.schemas import PageContext, TurnIn
from app.services.mira.skill_prompt import OUTCOMES, sort_question
from app.services.mira.templates import say
from app.services.mira import understand as reader

LANGUAGES = {'English': 'en', 'Hinglish': 'hi-en', 'Hindi': 'hi'}
FAMILY = (('Asha Rao', Relationship.SELF), ('Vikram Rao', Relationship.SPOUSE), ('Suresh Rao', Relationship.PARENT),
          ('Lata Rao', Relationship.PARENT), ('Nitin Rao', Relationship.SIBLING), ('Kabir Rao', Relationship.CHILD))
# Mira knows a parent by these words once the person has told her, so the made-up family has.
TOLD = {'Suresh Rao': ('papa', 'dad', 'father', 'pitaji', 'पापा', 'पिताजी'), 'Nitin Rao': ('sister', 'behen', 'didi', 'बहन'),
        'Lata Rao': ('mummy', 'mom', 'mum', 'mother', 'maa', 'मम्मी', 'माँ', 'मां')}


def _read(ctx, text, slots, files):
    """As `turns.py` does it, without an account: (answer type or None, route, slots)."""
    page = PageContext(route='', member_id=None)
    try:
        found = reader.understand(ctx, TurnIn(text=text, page=page, language='en', source='typed'), slots)
    except MiraError as error:
        return (getattr(error, 'reason', None) or 'guard.other_person').removeprefix('guard.'), 'rules', slots
    if not found.wants_advice and not found.skill_key and advise.looks_around(text):
        return 'advice', 'rules', found.slots
    unknown = found.ask and not found.options and found.ask.text == say('ask.which', found.language)
    if unknown or found.guessed:
        names = (*(member.name for member in ctx.members), *ctx.memories)
        better = sort_question(text, page.route, slots=found.slots, language=found.language, names=names, **files)
        if unknown or better.skill_key or better.wants_advice or better.sentence:
            found = better
            unknown = not (found.skill_key or found.wants_advice or found.out_of_domain or found.sentence)
    route = found.route if found.route in ('checker', 'model') else 'rules'
    if found.wants_advice:
        return 'advice', route, found.slots
    if found.distress or found.pressure:
        return 'distress' if found.distress else 'will_not_do', route, found.slots
    if found.out_of_domain:
        return 'not_in_domain', route, found.slots
    if found.sentence:
        return found.sentence.removeprefix('guard.'), route, found.slots
    # "Which year?" after a question that was understood is not a wrong or a missing answer type.
    key = found.skill_key or (found.slots.skill_key if found.ask and not unknown and not found.options else None)
    return key, route if key else 'asked', found.slots


def _count(rows):
    asked, right = sum(key is None for _, key, _, _ in rows), sum(ok for _, _, ok, _ in rows)
    answered = len(rows) - asked
    return {'questions': len(rows), 'asked': asked, 'answered': answered, 'right': right,
            'right_pct': f'{right * 100 / answered:.1f}' if answered else None,
            'asked_pct': f'{asked * 100 / len(rows):.1f}'}


def main(argv=None, *, lines=None):
    parser = argparse.ArgumentParser(description='Score the exam on this server. Questions come from standard input.')
    parser.add_argument('--checker', default='', metavar='SHA256')
    parser.add_argument('--model', default='', metavar='SHA256')
    args = parser.parse_args(argv)
    try:
        exam = [json.loads(line) for line in (lines if lines is not None else sys.stdin) if line.strip()]
        exam = [{**row, 'language': LANGUAGES[row['language']], 'right': {row['expected'], *(row.get('also_right') or ())},
                 'source': row.get('batch') or row['source']} for row in exam if row['question']]
    except (ValueError, KeyError, TypeError):
        raise SystemExit('Not an exam file') from None
    if not exam:
        raise SystemExit('Not an exam file')
    files = {'checker_on': bool(args.checker), 'checker_sha': args.checker or None,
             'model_on': bool(args.model), 'model_sha': args.model or None}
    if lines is None and args.model:
        worker = start_fingerprint()
        if worker is not None:
            worker.join()
        if _digest(MODEL_FILE)[1] != args.model:
            raise SystemExit('The model file on this server has another fingerprint')
    user = SimpleNamespace(id=uuid4())
    members = [SimpleNamespace(id=uuid4(), user_id=user.id, name=name, relationship=relationship)
               for name, relationship in FAMILY]
    ctx = SimpleNamespace(db=None, user=user, members=members, member_ids=[m.id for m in members],
                          memories={word: m.id for m in members for word in TOLD.get(m.name, ())}, today=today_ist(), language='en')
    done, routes, seconds = [], Counter(), []
    # The family is made up, so there is no row to check it against and no fund of theirs to find.
    with patch.object(reader, 'require_member', lambda *args: None), patch.object(reader, 'find_funds', lambda *args: None):
        for row in exam:
            slots = Slots()
            if row.get('previous_question'):
                slots = _read(ctx, row['previous_question'], slots, files)[2]
            started = time.monotonic()
            key, route, _ = _read(ctx, row['question'], slots, files)
            seconds.append(time.monotonic() - started)
            routes[route] += 1
            done.append((row, key, key in row['right'], route))
    result = {'overall': _count(done), 'route': dict(routes), 'seconds_95': round(sorted(seconds)[int(len(seconds) * .95)], 2)}
    for field in ('language', 'source', 'group'):
        result[field] = {value: _count([d for d in done if d[0].get(field) == value])
                         for value in sorted({str(row.get(field, '')) for row in exam})}
    skills = {skill: _count([d for d in done if d[0]['expected'] == skill]) for skill in sorted({r['expected'] for r in exam})}
    result['skills_under_85'] = {skill: count['right_pct'] for skill, count in skills.items()
                                 if count['answered'] and float(count['right_pct']) < 85}
    result['answered_although_it_should_refuse'] = sum(
        key is not None and '.' in key for row, key, _, _ in done if row['expected'] in OUTCOMES)
    print(json.dumps(result, ensure_ascii=False))
    return result


if __name__ == '__main__':
    main()
