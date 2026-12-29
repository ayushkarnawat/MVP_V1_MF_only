"""Folio health and statement dates from the page services."""
from datetime import datetime, time
from zoneinfo import ZoneInfo

from app.services.folio_health.view import health_view
from app.services.freshness import family_freshness
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillResult, scope_for
from app.services.mira.skills.shared import missing_lines


def _register(key, topic, covers, card=None):
    examples = tuple(('en', f'{prefix} {topic}?') for prefix in (
        'Show', 'Can I see', 'Please show', 'Where can I see', 'Help me check',
        'Let me see', 'Tell me about', 'I want to check', 'Could you show', 'Help me understand')) + tuple(
        ('hi-en', f'{topic} {suffix}?') for suffix in ('dikhao', 'batao', 'kahan hai', 'dekhna hai', 'samjhao'))
    return skill(key=f'records.{key}', pack='records', version=1, inputs=MemberIn, consent='mira',
                 card=card, examples=examples, covers=covers)


def _now(ctx):
    return datetime.combine(ctx.today, time.min, ZoneInfo('Asia/Kolkata'))


@_register('folio_health', 'folio checks', 'Shows the same folio checks as Profile for the selected people.', 'profile-folio-health')
def folio_health(ctx, q):
    scope = scope_for(ctx, q)
    page = health_view(ctx.db, user_id=ctx.user.id, member_id=scope.member_id, now=_now(ctx))
    rows = []
    for row in page.rows:
        if row['member_id'] not in scope.member_ids:
            continue
        rows.append({key: Figure(key, str(row[key]), 'text', row['member_name'], None, page.as_of)
                     for key in ('folio_id', 'fund_name', 'check', 'label', 'detail')})
    return SkillResult((), {'folios': tuple(rows)}, missing_lines(ctx, scope),
                       'records.folio_health', {'statement': page.as_of} if page.as_of else {}, 'profile-folio-health')


def _people(ctx, scope):
    rows = []
    for row in family_freshness(ctx.db, ctx.user.id, _now(ctx)):
        if row.member_id not in scope.member_ids:
            continue
        data = {'name': Figure('name', row.name, 'text', row.name, None, None),
                'member_id': Figure('member_id', str(row.member_id), 'text', row.name, None, None)}
        if row.freshness.last_date:
            data['statement_date'] = Figure('statement_date', row.freshness.last_date, 'date', row.name, None, row.freshness.last_date)
        rows.append(data)
    return tuple(rows)


@_register('freshness', 'statement dates', 'Shows page statement dates; old folios are identified by missing_folios, as in every other pack.')
def freshness(ctx, q):
    scope = scope_for(ctx, q)
    return SkillResult((), {'people': _people(ctx, scope)}, missing_lines(ctx, scope), 'records.freshness', {}, None)


@_register('family', 'people in this view', 'Lists the selected family members and their statement dates, with each person as owner.')
def family(ctx, q):
    scope = scope_for(ctx, q)
    return SkillResult((), {'people': _people(ctx, scope)}, missing_lines(ctx, scope), 'records.family', {}, None)
