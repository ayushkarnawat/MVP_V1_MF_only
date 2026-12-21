from inspect import iscoroutinefunction

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.analytics import AnalyticsSection
from app.models.transaction import Transaction
from app.services.auth.session import get_data_user
from tests.services.explore.test_home_portfolio import NOW, golden, portfolio_data


def test_home_portfolio_mount_requires_login(client):
    assert client.get('/explore/home/portfolio').status_code == 401


@pytest.mark.parametrize('state', ['ready', 'no_portfolio', 'not_ready'])
def test_home_portfolio_authenticated_golden(client, portfolio_data, state):
    from app.main import app
    db, user, _ = portfolio_data
    if state == 'no_portfolio':
        db.query(Transaction).delete()
    elif state == 'not_ready':
        db.query(AnalyticsSection).filter_by(section='allocation').delete()
    db.flush()
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_data_user] = lambda: user
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.get('/explore/home/portfolio?scope=family')
        assert response.status_code == 200
        assert response.json() == golden()[state]
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_home_portfolio_route_is_sync(portfolio_data):
    from app.api.explore_home_portfolio import get_home_portfolio
    db, user, _ = portfolio_data
    assert not iscoroutinefunction(get_home_portfolio)
    assert get_home_portfolio(scope='family', user=user, db=db, now=NOW).model_dump(mode='json') == golden()['ready']
