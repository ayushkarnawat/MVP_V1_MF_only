"""Reject claims that cannot be traced back to the supplied service results."""
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from app.services.mira.compose import all_figures, result_sentences
from app.services.mira.money_text import show
from app.services.mira.schemas import Ask, Block
from app.services.mira.skills.base import Figure, SkillResult
from app.services.mira.templates import say
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.working import TEXTS as LABELS


@dataclass(frozen=True)
class Problem:
    code: str
    block: int


def _number(text: str) -> Decimal | None:
    try:
        return Decimal(text.replace('₹', '').replace('%', '').replace(',', '').replace('−', '-'))
    except InvalidOperation:
        return None


def _figure_problem(value: str, caption: str, figures: tuple[Figure, ...]) -> str | None:
    scope = caption.split('\n')[-1]
    owner, separator, period = scope.partition(' · ')
    by_owner = [f for f in figures if f.owner == owner]
    if not by_owner:
        return 'owner'
    by_period = [f for f in by_owner if (f.period or '') == period]
    if not by_period:
        return 'period'
    matching = [f for f in by_period if any(value == show(f.value, f.unit, lang) for lang in ('en', 'hi'))]
    if matching:
        label, separator, _ = caption.partition('\n')
        if not separator or not any(label in LABELS.get('figure.' + f.key, {}).get(lang, ())
                                    for f in matching for lang in ('en', 'hi')):
            return 'label'
        return None
    numeric = _number(value)
    if numeric is not None and any(isinstance(f.value, Decimal) and f.value == numeric for f in by_period):
        return 'unit'
    return 'value'


def _row_problem(row, results: list[SkillResult], figures: tuple[Figure, ...]) -> str | None:
    """A table row is one row of one result: its name, its value and its cells belong together."""
    if row.value is None:
        return None
    for result in results:
        for source in (item for group in result.rows.values() for item in group):
            texts = {show(f.value, f.unit, lang) for f in source.values() for lang in ('en', 'hi')}
            name = source.get('name') or source.get('fund_name')
            names = {show(name.value, name.unit, lang) for lang in ('en', 'hi')} if name else {f.owner for f in source.values()}
            subs = {f.owner + (' · ' + f.period if f.period else '') for f in source.values()
                    if row.value in (show(f.value, f.unit, 'en'), show(f.value, f.unit, 'hi'))}
            # With several people in one table the name carries its owner; a dash stands for a figure we don't have.
            names |= {text + ' · ' + f.owner for text in tuple(names) for f in source.values()}
            if row.label in names and row.value in texts and (row.sub or '') in subs and set(row.cells or ()) - {'—'} <= texts:
                return None
    return _figure_problem(row.value, row.label + '\n' + (row.sub or ''), figures)


_VISIBLE = {'text', 'plain', 'caption', 'label', 'sub', 'title', 'small', 'mark_text', 'head', 'cells',
            'check', 'value', 'shown', 'x', 'y', 'y2', 'amount', 'subtitle', 'toast', 'note', 'name',
            'person', 'body', 'min', 'max', 'step'}


def _visible(value, field: str = ''):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _visible(item, key)
    elif isinstance(value, list):
        for item in value:
            yield from _visible(item, field)
    elif isinstance(value, str) and field in _VISIBLE:
        yield value


def _numbers(text: str) -> set[Decimal]:
    text = text.translate(str.maketrans('०१२३४५६७८९', '0123456789'))
    return {Decimal(n.replace(',', '').replace('−', '-')) for n in
            re.findall(r'[−-]?\d[\d,]*(?:\.\d+)?', text)}


def verify(blocks: list[Block], results: list[SkillResult], *, ask: Ask | None = None) -> list[Problem]:
    figures = tuple(f for result in results for f in all_figures(result))
    allowed = {text for row in COMMON.values() for versions in row.values() for text in versions if '{' not in text}
    allowed.update(say('talk.fallback', lang) for lang in ('en', 'hi'))
    number_exempt = {say('talk.fallback', lang) for lang in ('en', 'hi')}
    approved = {text for result in results for text in result.missing}
    if ask:
        allowed.add(ask.text)
        number_exempt.add(ask.text)
    for result in results:
        for lang in ('en', 'hi'):
            for version in ['', *(str(n) for n in range(30))]:
                approved.update(result_sentences(result, lang, version))
        for section in result.rows.get('sections', ()):
            for key in ('name', 'explanation'):
                if key in section:
                    text = str(section[key].value)
                    approved.update((text, '**' + text + '**'))
    allowed.update(approved)
    number_exempt.update(approved)
    number_exempt.update(text for key, versions in LABELS.items() if key.startswith('figure.') for texts in versions.values()
                         for text in texts if '{' not in text)
    allowed |= {text.replace('**', '') for text in tuple(allowed)}
    number_exempt |= {text.replace('**', '') for text in tuple(number_exempt)}
    shown = {show(f.value, f.unit, lang) for f in figures for lang in ('en', 'hi')}
    known_numbers = set().union(*(_numbers(text) for text in shown),
                                *(_numbers((f.period or '') + ' ' + f.owner) for f in figures))
    # A person's own note or paper may hold any number. It must be letter for letter what the skill read.
    quotes = {(q.kind, q.text, q.small, q.href) for result in results for q in result.quotes}
    problems = []
    for index, block in enumerate(blocks):
        if block.type == 'quote' and not block.rows:
            if (block.kind, block.text, block.small, block.href) in quotes and block.plain == block.text:
                continue
            problems.append(Problem('text', index))
        # Scan every visible field, including accessibility text and quoted document values.
        if any(text not in number_exempt and not _numbers(text) <= known_numbers
               for text in _visible(block.model_dump())):
            problems.append(Problem('value', index))
        code = None
        if block.type == 'figure':
            if block.plain not in (block.value, (block.caption or '') + ': ' + block.value):
                problems.append(Problem('plain', index))
            code = _figure_problem(block.value, block.caption or '', figures)
        elif block.type == 'rows':
            for row in block.rows:
                issue = _row_problem(row, results, figures)
                if issue:
                    problems.append(Problem(issue, index))
        elif block.type in ('sentence', 'missing'):
            if block.plain != block.text.replace('**', ''):
                problems.append(Problem('plain', index))
            text = block.text
            if text not in allowed:
                if figures and not any(f.owner.casefold() in text.casefold() for f in figures):
                    code = 'owner'
                else:
                    code = 'text'
        elif block.type in ('chart', 'action'):
            code = 'unverified'
        if code:
            problems.append(Problem(code, index))
    return problems
