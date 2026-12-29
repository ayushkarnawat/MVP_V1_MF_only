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
