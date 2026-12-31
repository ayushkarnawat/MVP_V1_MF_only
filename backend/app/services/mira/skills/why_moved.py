"""The detective's timeline and confidence, using only approved sentences."""
from dataclasses import dataclass, replace
from decimal import Decimal

from app.services.admin.degraded import record_degraded
from app.services.mira.detective.models import Subject
from app.services.mira.detective.recipes import investigate
from app.services.mira.money_map import build_map
from app.services.mira.money_text import day, percent, rupees
from app.services.mira.registry import skill
from app.services.mira.schemas import ChartBlock, Point, Row, RowsBlock
from app.services.mira.skills.base import Figure, SkillResult, scope_for
from app.services.mira.skills.shared import line, missing_lines, stored_holdings
from app.services.mira.templates.explain import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.news.config import SECTOR_LABELS


class WhyMovedIn(Subject):
    pass


@dataclass(frozen=True)
class WhyMovedResult(SkillResult):
    blocks: tuple[RowsBlock | ChartBlock, ...]
    missing_keys: tuple[str, ...]


@skill(key='explain.why_moved', pack='explain', version=1, inputs=WhyMovedIn,
       consent='mira', card='home-wealth',
       covers='Checks stored prices, similar funds, market, sectors, dated news and personal transactions to explain a move. Likely reasons are not proof; portfolio.change_explained only splits cash and market.',
       examples=(('en', 'Why did this fund fall?'), ('en', 'Why did my portfolio fall yesterday?'),
                 ('en', 'Did technology shares affect my fund?'), ('en', 'Was the fall specific to this fund?'),
                 ('en', 'Did similar funds fall as well?'), ('en', 'Was it the broad market?'),
                 ('en', 'Explain the sector move'), ('en', 'Did adding money change my value?'),
                 ('en', 'Why did this fund rise?'), ('en', 'Did my SIP go through?'),
                 ('hi-en', 'Mera fund kyun gira?'), ('hi-en', 'Kal portfolio kyun gira?'),
                 ('hi-en', 'IT sector ka asar hua kya?'), ('hi-en', 'SIP hui ya nahi?'),
                 ('hi-en', 'Sirf yeh fund gira kya?')))
def why_moved(ctx, q: WhyMovedIn) -> WhyMovedResult:
    scope = scope_for(ctx, q)
    result = investigate(ctx, Subject.model_validate(q.model_dump()))
    comparison_owner = scope.member_name
    if q.kind in {'fund', 'sip'}:
        owners = {row.household_member_name for row in stored_holdings(ctx, scope) if row.scheme_id == str(q.scheme_id)}
        if len(owners) == 1:
            scope = replace(scope, member_name=next(iter(owners)))
    owner = scope.member_name
    rows, figures, missing_keys = [], [], set()

    def text(key, **slots):
        if key == 'ask.which_person':
            return line(ctx, COMMON, key, **slots)
        if key not in TEXTS:
            missing_keys.add(key)
            return ''
        return line(ctx, TEXTS, key, **slots)

    facts = result.facts
    if facts:
        slots = dict(fund=facts['fund'], change=percent(facts['moved']))
        if 'others' in facts:
            slots['others'] = percent(facts['others'])
        noticed = text(result.noticed, **slots)
        if noticed:
            rows.append(Row(label=noticed))
        if facts.get('new_money'):
            key = 'explain.why_moved.money_in' if facts['new_money'] > 0 else 'explain.why_moved.money_out'
            message = text(key, amount=rupees(abs(facts['new_money'])))
            if message:
                rows.append(Row(label=message))
        for key in ('moved', 'others', 'since', 'new_money'):
            if key not in facts:
                continue
            unit = 'date' if key == 'since' else 'inr' if key == 'new_money' else 'pct'
            figures.append(Figure(key, facts[key], unit, comparison_owner if key == 'others' else owner, None, result.as_of))
    for correction in result.corrections:
        slots = dict(correction.evidence)
        slots['sector'] = SECTOR_LABELS.get(slots.get('sector'), slots.get('sector', ''))
        old = text(correction.old, **slots)
        message = text(correction.text, date=day(correction.on, ctx.language), old=old)
        if message:
            rows.append(Row(label=message))
    for guess in result.guesses:
        slots = dict(guess.evidence)
        slots['sector'] = SECTOR_LABELS.get(slots.get('sector'), slots.get('sector', ''))
        label = text(guess.text, **slots)
        for key, value in guess.evidence.items():
            if isinstance(value, (Decimal, int)) or key == 'proxy':
                unit = 'inr' if key == 'new_money' else 'count' if key in {'reports', 'similar_count'} else 'pct'
                unit = 'text' if key == 'proxy' else unit
                figures.append(Figure(key, value if key == 'proxy' else Decimal(value), unit, owner, None, result.as_of))
                slots[key] = rupees(value) if unit == 'inr' else percent(value) if unit == 'pct' else str(value)
        evidence = ''
        if guess.verdict != 'q' and guess.text in {'guess.fund', 'guess.market', 'guess.sector'}:
            suffix = '.no' if guess.verdict == 'x' else '.yes'
            if guess.text == 'guess.sector' and guess.verdict == 'ok' and not guess.evidence.get('reports'):
                suffix = '.prices_only'
            evidence = text(guess.text + suffix, **slots)
        if label:
            rows.append(Row(label=label, sub=evidence or None, mark=guess.verdict))
    if facts:
        for mid in scope.member_ids:
            mapped = build_map(ctx.db, ctx.user, mid, ctx.today)
            exposure = next((e for e in mapped.entities if
                (q.kind == 'fund' and e.kind == 'fund' and e.key == str(q.scheme_id)) or
                (q.kind == 'sector' and e.kind == 'sector' and e.key == q.sector)), None)
            if exposure:
                for part in exposure.parts:
                    figures.append(Figure('affected', part.amount, 'inr', part.owner, None, result.as_of))
                    rows.append(Row(label=part.owner, value=rupees(part.amount)))
    missing = list(missing_lines(ctx, scope))
    for key in result.open_points:
        message = text(key)
        if message:
            missing.append(message)
            rows.append(Row(label=text('guess.open', point=message), mark='q'))
    label = text('sure.fairly' if result.sure_pct >= 70 else 'sure.partly')
    text('explain.why_moved.checked', n=len(figures))
    if missing_keys:
        record_degraded('mira', 'wording_unavailable', 'explain.why_moved', 'Approved detective wording unavailable')
    timeline = RowsBlock(type='rows', style='timeline', rows=rows,
                         plain='\n'.join(' '.join(filter(None, (r.label, r.value, r.sub))) for r in rows))
    sure = ChartBlock(type='chart', chart='sure', points=[Point(x=label, y=str(result.sure_pct))],
                      plain=f'{label} {percent(Decimal(result.sure_pct))}')
    date_key = 'statement' if q.kind == 'sip' else 'nav'
    dates = {key: value for key, value in ((date_key, result.as_of), ('news', result.news_as_of)) if value}
    return WhyMovedResult(tuple(figures), {}, tuple(missing), 'explain.why_moved', dates,
                          'home-wealth', (timeline, sure), tuple(sorted(missing_keys)))
