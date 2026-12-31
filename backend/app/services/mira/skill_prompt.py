"""Registry-derived prompts and the checker/model agreement rule."""
import json
import math
import re
import time
from dataclasses import replace

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.mira import MiraModelRelease
from app.services.admin.degraded import record_degraded
from app.services.mira.redact import redact
from app.services.mira.registry import all_skills
from app.services.mira.resolve import Slots
from app.services.mira.schemas import Ask, Option
from app.services.mira.templates import say, sentences
from app.services.mira.understand import Understood
from app.services.settings import flag_enabled


def request(text, page='', *, keys=None, names=()):
    entries = [s for s in all_skills() if keys is None or s.key in keys]
    # Local redaction preserves amounts for the calculators. The outbound boundary
    # is stricter: only registry vocabulary remains, with known people removed first.
    for name in sorted(filter(None, names), key=len, reverse=True):
        for part in [name, *re.findall(r'[^\W\d_]+', name)]:
            text = re.sub(r'(?<!\w)' + re.escape(part) + r'(?!\w)', ' ', text, flags=re.I)
    text = redact(text)  # The sole redactor call at the network boundary.
    text = re.sub(r'\b[0-9a-f]{8}-[0-9a-f-]{27,}\b', ' ', text, flags=re.I)
    text = re.sub(r'\S*\d\S*', ' ', text)
    text = re.sub(r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|lakh|crore|rupees)\b', ' ', text, flags=re.I)
    vocabulary = {word.casefold() for entry in all_skills() for word in re.findall(r'[^\W\d_]+', entry.covers)}
    words = [w.casefold() for w in re.findall(r'[^\W\d_]+', text) if w.casefold() in vocabulary]
    # A page name, never an app URL containing a fund, person, or document id.
    path = page.split('?', 1)[0].strip('/').split('/')
    root = path[0]
    if root == 'portfolio' and len(path) > 1:
        root = path[1]
        if root == 'mutual-funds' and len(path) > 2:
            root = {'funds': 'fund', 'tax-and-gains': 'tax', 'journal': 'journal', 'vault': 'vault'}.get(path[2], root)
    elif path[:2] == ['explore', 'funds']:
        root = 'fund'
    page_name = root if root in {'home', 'portfolio', 'mutual-funds', 'fund', 'explore', 'planning', 'tax', 'journal',
                                 'vault', 'profile', 'gold', 'real-estate', 'goals'} else ''
    return {'text': ' '.join(words), 'page': page_name,
            'skills': [{'key': s.key, 'covers': s.covers, 'examples': list(s.examples)} for s in entries]}


def _option(key, language):
    entry = next(s for s in all_skills() if s.key == key)
    label = next((text for lang, text in entry.examples if lang == language),
                 next((text for lang, text in entry.examples if lang == ('hi-en' if language == 'hi' else 'en')), entry.covers))
    return Option(key=key, label=label)


def candidates(text, page):
    """A one-letter menu has at most 26 choices; every registry entry is eligible."""
    words = set(re.findall(r'\w+', text.casefold()))
    root = page.strip('/').split('/')[0]
    def rank(entry):
        description = entry.covers + ' ' + ' '.join(t for _, t in entry.examples)
        overlap = len(words & set(re.findall(r'\w+', description.casefold())))
        return (-overlap, entry.pack != root, entry.key)
    return [entry.key for entry in sorted(all_skills(), key=rank)[:26]]


def route(top3, pick, *, slots=None, language='en', candidates=None) -> Understood:
    known = {s.key for s in all_skills()}
    choices = []
    for key, score in top3 or []:
        if key in known and isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score) and 0 <= score <= 1 and key not in [k for k, _ in choices]:
            choices.append((key, score))
    choices = sorted(choices, key=lambda p: -p[1])[:3]
    slots = slots or Slots()
    if choices and choices[0][1] >= .95:
        key = choices[0][0]
        return Understood('checker', key, replace(slots, skill_key=key), language=language)
    keys = [k for k, _ in choices] if top3 is not None else list(dict.fromkeys(
        key for key in (candidates if candidates is not None else sorted(known)) if key in known))[:26]
    selected = pick(keys) if callable(pick) and keys else pick if isinstance(pick, str) else None
    # With no checker the model can suggest only, never execute.
    index = ord(selected) - ord('A') if isinstance(selected, str) and len(selected) == 1 and 'A' <= selected <= 'Z' else -1
    key = keys[index] if 0 <= index < len(keys) else None
    if key and top3 is not None:
        return Understood('model', key, replace(slots, skill_key=key), language=language)
    ask_key = 'ask.did_you_mean' if top3 is None and key else 'ask.which'
    if ask_key not in sentences():
        record_degraded('mira', 'template_missing', 'routing', ask_key)
        ask_key = 'ask.which'
    options = ([key] if key else []) if top3 is None else keys[:3]
    return Understood('asked', None, slots, ask=Ask(kind='ask', text=say(ask_key, language)), language=language,
                      options=tuple(_option(k, language) for k in options))


def classify(user_id, text, page, *, slots, language, names=()):
    """The release and flags are read afresh; all connections close before HTTP."""
    from app.services.mira.checker_client import CheckerClient
    from app.services.mira.model_client import ModelClient
    with SessionLocal() as db:
        checker_on = flag_enabled(db, 'mira_checker', account_id=user_id)
        model_on = flag_enabled(db, 'mira_model', account_id=user_id)
        releases = list(db.scalars(select(MiraModelRelease.file_sha256).where(MiraModelRelease.active.is_(True)))) if model_on else []
        approved = releases[0] if len(releases) == 1 else None
    deadline = time.monotonic() + 6
    checker = CheckerClient(enabled=checker_on, page=page, names=names, deadline=deadline)
    model = ModelClient(enabled=model_on, approved_sha=approved, page=page, names=names, deadline=deadline)
    top = checker.top3(text)
    return route(top, lambda keys: model.pick(text, keys), slots=slots, language=language,
                 candidates=candidates(text, page) if top is None else None)
