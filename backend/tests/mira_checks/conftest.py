import pytest


@pytest.fixture(autouse=True)
def assets_allowed(monkeypatch):
    """Gold and property are switched on and agreed to. tests/services/mira/test_security_review.py asks the real guard."""
    from app.services.mira.jobs import asset_guard
    monkeypatch.setattr(asset_guard, 'refusal', lambda db, user, kind: None)
