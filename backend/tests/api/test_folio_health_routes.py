import asyncio
import httpx
import pytest
from fastapi import FastAPI
from app.api.folio_health import router
from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from tests.services.folio_health.test_view import setup_health
from tests.services.folio_health.test_missing import NOW
from tests.services.import_.source_layer.builders import make_member


def request(app, method, path):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as c:
            return await c.request(method, path)
    return asyncio.run(run())


@pytest.fixture
def runtime(db_session):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_now_ist] = lambda: NOW
    return app


def test_needs_login(runtime):
    assert request(runtime, 'GET', '/folio-health').status_code == 401


def test_other_accounts_folio_is_404(runtime, db_session):
    member, folio, _ = setup_health(db_session)
    other = make_member(db_session)
    runtime.dependency_overrides[get_data_user] = lambda: db_session.get(User, other.user_id)
    for method, path in [('GET', f'/folio-health?member_id={member.id}'),
                         ('POST', f'/folio-health/{folio.id}/nominee_missing/submitted'),
                         ('POST', f'/folio-health/{folio.id}/missing/dismiss')]:
        assert request(runtime, method, path).status_code == 404


def test_api_masks_contacts(runtime, db_session):
    member, folio, _ = setup_health(db_session)
    runtime.dependency_overrides[get_data_user] = lambda: db_session.get(User, member.user_id)
    response = request(runtime, 'GET', '/folio-health')
    assert response.status_code == 200
    assert 'rahul@gmail.com' not in response.text
    assert folio.folio_number not in response.text
    assert request(runtime, 'POST', f'/folio-health/{folio.id}/nominee_missing/submitted').status_code == 204
