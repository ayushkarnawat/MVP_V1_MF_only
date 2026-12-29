"""Reject claims that cannot be traced back to the supplied service results."""
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from app.services.mira.compose import all_figures, result_sentences
from app.services.mira.money_text import show
from app.services.mira.schemas import Block
from app.services.mira.skills.base import Figure, SkillResult
from app.services.mira.templates.common import TEXTS as COMMON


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
    if any(value == show(f.value, f.unit, lang) for f in by_period for lang in ('en', 'hi')):
        return None
    numeric = _number(value)
    if numeric is not None and any(isinstance(f.value, Decimal) and f.value == numeric for f in by_period):
        return 'unit'
    return 'value'


def verify(blocks: list[Block], results: list[SkillResult]) -> list[Problem]:
    figures = tuple(f for result in results for f in all_figures(result))
    allowed = {text for row in COMMON.values() for versions in row.values() for text in versions if '{' not in text}
    allowed.update(text for result in results for text in result.missing)
    # Enumerate all approved sentence versions; variant choice is not a numerical fact.
    for result in results:
        for lang in ('en', 'hi'):
            for version in ['', *(str(n) for n in range(30))]:
                allowed.update(result_sentences(result, lang, version))
    shown = {show(f.value, f.unit, lang) for f in figures for lang in ('en', 'hi')}
    problems = []
    for index, block in enumerate(blocks):
        code = None
        if block.type == 'figure':
            code = _figure_problem(block.value, block.caption or '', figures)
        elif block.type == 'rows':
            for row in block.rows:
                if row.value is not None:
                    issue = _figure_problem(row.value, row.sub or '', figures)
                    if issue:
                        problems.append(Problem(issue, index))
        elif block.type in ('sentence', 'missing'):
            text = block.text
            if text not in allowed:
                amounts = re.findall(r'[−-]?₹[\d,]+(?:\.\d+)?|[−-]?\d+(?:\.\d+)?%', text)
                if any(amount not in shown for amount in amounts):
                    code = 'value'
                elif figures and not any(f.owner.casefold() in text.casefold() for f in figures):
                    code = 'owner'
                else:
                    code = 'text'
        elif block.type in ('chart', 'action'):
            code = 'unverified'
        if code:
            problems.append(Problem(code, index))
    return problems
