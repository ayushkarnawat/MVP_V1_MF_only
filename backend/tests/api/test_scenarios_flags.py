import asyncio
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.models.reference import Scenario


def _flag(db, *, enabled=False, approved=True, environment=None):
    db.add(FeatureFlag(
        key="scenario_hypotheticals", environment=environment or settings.environment,
        on=enabled, allow_list=[], approved_by="reviewer" if approved else None,
        at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    ))
    db.flush()


@pytest.mark.parametrize("enabled", [False, True])
def test_flag_row_wins_over_env(db_session, monkeypatch, enabled):
    from app.services.analytics.scenario_flags import hypotheticals_enabled
    monkeypatch.setattr(settings, "scenario_hypotheticals_enabled", not enabled)
    _flag(db_session, enabled=enabled)
    assert hypotheticals_enabled(db_session) is enabled


@pytest.mark.parametrize("enabled", [False, True])
def test_env_used_when_no_row(db_session, monkeypatch, enabled):
    from app.services.analytics.scenario_flags import hypotheticals_enabled
    monkeypatch.setattr(settings, "scenario_hypotheticals_enabled", enabled)
    _flag(db_session, environment="other-environment")
    assert hypotheticals_enabled(db_session) is enabled


def test_pending_flag_does_not_enable_hypotheticals(db_session, monkeypatch):
    from app.services.analytics.scenario_flags import hypotheticals_enabled
    monkeypatch.setattr(settings, "scenario_hypotheticals_enabled", True)
    _flag(db_session, enabled=True, approved=False)
    assert hypotheticals_enabled(db_session) is False


def test_hidden_hypothetical_returns_404_when_off(db_session, monkeypatch):
    from app.api.scenarios import get_scenario_results, list_scenarios
    monkeypatch.setattr(settings, "scenario_hypotheticals_enabled", True)
    _flag(db_session)
    scenario = Scenario(id=uuid.uuid4(), name="Draft scenario", description="d", scenario_type="HYPOTHETICAL")
    db_session.add(scenario)
    db_session.commit()
    user = SimpleNamespace(id=uuid.uuid4())
    with pytest.raises(HTTPException) as hidden:
        asyncio.run(get_scenario_results(scenario.id, user=user, db=db_session))
    assert hidden.value.status_code == 404
    assert asyncio.run(list_scenarios(curated=False, user=user, db=db_session)) == []
