from test_trial_skills import family
from test_library import actor


def test_missing_approved_explanation_says_so(family):
    from app.services.mira.skills.explain import TermIn, term
    ctx, _ = family
    assert term(ctx, TermIn(topic='nav')).missing == ("I don't have an approved explanation yet.",)


def test_two_returns_that_differ_names_dates_folios_or_flows(family, actor):
    from app.services.mira.skills.explain import CalculationIn, how_calculated
    from app.services.mira.library import load_library_drafts
    from app.services.admin import content
    ctx, _ = family
    row = next(row for row in load_library_drafts(ctx.db, actor) if row.key == 'xirr_differs')
    content.approve(ctx.db, actor, row.id, reason='Synthetic review')
    content.publish(ctx.db, actor, row.id, reason='Synthetic publication')
    result = how_calculated(ctx, CalculationIn(topic='xirr_differs'))
    text = next(f.value for f in result.figures if f.key == 'explanation')
    assert text == row.body['en']['body']
    assert all(part in text for part in ('different days', 'folios', 'switches', 'payouts'))


def test_app_help_uses_only_fixed_app_links(family):
    from app.services.mira.skills.explain import HelpIn, app_help
    from pydantic import ValidationError
    import pytest
    ctx, _ = family
    assert app_help(ctx, HelpIn(page='vault')).rows['links'][0]['href'].value == '/portfolio/mutual-funds/vault'
    with pytest.raises(ValidationError):
        HelpIn(page='https://invalid.test')
