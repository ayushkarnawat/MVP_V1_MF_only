from app.models.real_estate_ref import PinDirectory
from app.services.real_estate.stamp_duty import load_seed
from tests.api.test_head_change_consent import _signed_up_and_consented, _withdraw
from tests.api.test_head_change_routes import _db


import pytest

from app.services.auth.session import get_asset_user, get_data_user


@pytest.fixture(autouse=True)
def _asset_consent_given(client):
    # These tests cover the routes' payloads; the asset-consent gate itself is tested in test_gre_plumbing.py.
    client.app.dependency_overrides[get_asset_user] = get_data_user
    yield
    client.app.dependency_overrides.pop(get_asset_user, None)


PARAMS = dict(state_code="MH", property_kind="residential", area_kind="metro_cess", buyer_kind="male", price="7500000", on="2026-12-10")


def test_places_pin_route(client):
    assert client.get("/places/pin/411001").status_code == 401
    headers, user_id = _signed_up_and_consented(client, "+919300009101")
    db = _db(client)
    db.add(PinDirectory(pin="411001", office_name="Synthetic locality", office_type="S.O", district="Pune", state_code="MH", index_geo_code="Pune"))
    db.commit()
    db.close()
    response = client.get("/places/pin/411001", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["offices"] == [{"office_name": "Synthetic locality", "office_type": "S.O"}]
    assert body["district"] == "Pune" and body["state_code"] == "MH"
    assert body["index_geo_code"] == "Pune"
    assert "GODL-India" in body["sources"][0]["attribution"]
    assert client.get("/places/pin/999999", headers=headers).json() is None
    assert client.get("/places/pin/invalid", headers=headers).status_code == 422
    _withdraw(client, user_id, "head_change")
    assert client.get("/places/pin/411001", headers=headers).status_code == 403


def test_stamp_duty_route(client):
    assert client.get("/real-estate/stamp-duty", params=PARAMS).status_code == 401
    headers, user_id = _signed_up_and_consented(client, "+919300009102")
    db = _db(client)
    load_seed(db)
    db.commit()
    db.close()
    response = client.get("/real-estate/stamp-duty", params=PARAMS, headers=headers)
    assert response.status_code == 200
    body = response.json()
    for key in ("base_value", "duty_pct", "cess_pct", "stamp_duty", "registration_pct", "registration_cap", "registration", "total"):
        assert isinstance(body[key], str)
    from decimal import Decimal
    assert Decimal(body["total"]) == Decimal("480000")  # 5% duty + 1% cess on 75 lakh = 450000, plus 30000 registration
    assert body["source_notification_url"].startswith("https://")
    # Pune (urban) rows are switched off until the second 1% is confirmed.
    assert client.get("/real-estate/stamp-duty", params=PARAMS | {"area_kind": "urban"}, headers=headers).json() is None
    assert client.get("/real-estate/stamp-duty", params=PARAMS | {"state_code": "DL"}, headers=headers).json() is None
    for field, value in (("price", "-1"), ("price", "NaN"), ("rr_value", "-1"), ("property_kind", "invalid"), ("buyer_kind", "invalid")):
        assert client.get("/real-estate/stamp-duty", params=PARAMS | {field: value}, headers=headers).status_code == 422
    _withdraw(client, user_id, "head_change")
    assert client.get("/real-estate/stamp-duty", params=PARAMS, headers=headers).status_code == 403
