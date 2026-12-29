from datetime import datetime, timezone

from app.services.folio_health.view import health_view
from app.services.freshness import family_freshness
from test_trial_skills import add_statement, family


def test_folio_health_equals_page(family):
    from app.services.mira.skills.records import folio_health
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    page = health_view(ctx.db, user_id=ctx.user.id, member_id=None, now=datetime.now(timezone.utc))
    result = folio_health(ctx, MemberIn())
    assert [r['folio_id'].value for r in result.rows['folios']] == [str(r['folio_id']) for r in page.rows]


def test_freshness_agrees_with_missing_folios(family):
    from app.services.mira.skills.records import freshness
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.mira.skills.shared import missing_lines
    ctx, folios = family
    add_statement(ctx, folios, ctx.today)
    page = family_freshness(ctx.db, ctx.user.id, datetime.now(timezone.utc))
    result = freshness(ctx, MemberIn())
    assert result.missing == missing_lines(ctx, scope_for(ctx, MemberIn()))
    assert [r['statement_date'].value for r in result.rows['people'] if 'statement_date' in r] == [
        r.freshness.last_date for r in page if r.freshness.last_date]


def test_family_keeps_each_person_as_owner(family):
    from app.services.mira.skills.records import family as people
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    result = people(ctx, MemberIn())
    assert {r['name'].value for r in result.rows['people']} == {'Invented Member 0', 'Invented Member 1'}
    assert all(r['name'].owner == r['name'].value for r in result.rows['people'])
