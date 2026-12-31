from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest


def test_and_last_year_changes_only_period():
    from app.services.mira.resolve import Slots, Facts, Period
    from app.services.mira.followups import carry_over
    old = Slots(skill_key='portfolio.returns', fund_id='fund', member_id=uuid4())
    period = Period(date(2025, 4, 1), date(2026, 3, 31), 'FY 2025-26')
    result = carry_over(old, Facts(periods=(period,)))
    assert result.period == period and result.fund_id == old.fund_id
    assert result.member_id == old.member_id and result.skill_key == old.skill_key and old.period is None


def test_papa_changes_only_person_after_access_check():
    from app.services.mira.resolve import Slots, Facts, read_people
    from app.services.mira.followups import carry_over
    from app.models.enums import Relationship
    papa = SimpleNamespace(id=uuid4(), name='Nalin', relationship=Relationship.PARENT)
    result = carry_over(Slots(skill_key='portfolio.returns', fund_id='fund'),
                        Facts(people=tuple(read_people('papa', [papa], {'papa': papa.id}))))
    assert result.member_id == papa.id and result.skill_key == 'portfolio.returns' and result.fund_id == 'fund'


def test_period_for_every_registered_skill():
    from app.services.mira import followups
    from app.services.mira.registry import all_skills
    from app.services.mira.resolve import read_periods
    today = date(2026, 12, 29)
    for entry in all_skills():
        for text in ('today', 'yesterday', 'this month', 'last month', 'last 6 months',
                     'this year', 'last year', 'in 2025', 'FY 2024-25'):
            period = read_periods(text, today)[0]
            value = followups.period_for(entry, period, today)
            if value is not None:
                from pydantic import TypeAdapter
                TypeAdapter(entry.inputs.model_fields['period'].rebuild_annotation()).validate_python(value)


@pytest.mark.parametrize('key,text,expected', [
    ('fund.returns', 'last 6 months', '6M'), ('portfolio.change_explained', 'this month', '1M'),
    ('sips.list', 'last month', '2026-11'), ('sips.list', 'last year', None),
    ('tax.lots', 'FY 2024-25', '2024-25'), ('fund.returns', 'last month', None),
    ('portfolio.total_value', 'last year', None),
])
def test_period_for_supported_input_forms(key, text, expected):
    from app.services.mira import followups
    from app.services.mira.registry import all_skills
    from app.services.mira.resolve import read_periods
    entry = next(s for s in all_skills() if s.key == key)
    assert followups.period_for(entry, read_periods(text, date(2026, 12, 29))[0], date(2026, 12, 29)) == expected
