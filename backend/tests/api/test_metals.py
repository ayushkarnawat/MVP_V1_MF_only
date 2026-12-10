from datetime import date
from decimal import Decimal

from app.models.metals import MetalRate
from app.services.auth.session import get_asset_user, get_data_user
from tests.api.test_head_change_consent import _signed_up_and_consented, _withdraw
from tests.api.test_head_change_routes import _db


def test_rates_strings_labels_confidence_and_staleness(client):
    url = '/metals/rates?metal=gold&purity=24k&from=2026-12-01&to=2026-12-10'
    assert client.get(url).status_code == 401
    headers, user_id = _signed_up_and_consented(client, '+919300009103')
    assert client.get(url, headers=headers).status_code == 403
    client.app.dependency_overrides[get_asset_user] = get_data_user
    try:
        db = _db(client)
        db.add(MetalRate(rate_date=date(2026,12,9), metal='gold', purity_code='24k',
            method='etf_nav_derived', price_per_g=Decimal('10000'), inputs_count=2, spread_pct=Decimal('0')))
        db.commit()
        db.close()
        response = client.get(url, headers=headers)
        assert response.status_code == 200
        row = response.json()['rates'][0]
        assert row['price_per_g'] == '10000.0000'
        assert row['label'] == 'Indicative gold price'
        assert row['low_confidence'] is True and row['stale_business_days'] == 1
        assert client.get(url.replace('2026-12-01', '2026-12-11'), headers=headers).status_code == 422
        assert client.get(url.replace('gold', 'silver'), headers=headers).status_code == 422
        _withdraw(client, user_id, 'head_change')
        assert client.get(url, headers=headers).status_code == 403
    finally:
        client.app.dependency_overrides.pop(get_asset_user, None)


def test_rates_range_over_400_days_returns_422(client):
    from datetime import timedelta
    headers, _ = _signed_up_and_consented(client, '+919300009105')
    client.app.dependency_overrides[get_asset_user] = get_data_user
    try:
        start = date(2025, 1, 1)
        params = {'from':start.isoformat(), 'to':(start + timedelta(days=400)).isoformat()}
        assert client.get('/metals/rates', headers=headers, params=params).status_code == 200
        params['to'] = (start + timedelta(days=401)).isoformat()
        response = client.get('/metals/rates', headers=headers, params=params)
        assert response.status_code == 422
        assert response.json()['detail'] == 'Choose a range of at most 400 days'
    finally:
        client.app.dependency_overrides.pop(get_asset_user, None)
