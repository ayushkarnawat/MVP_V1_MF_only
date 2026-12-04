from decimal import Decimal

from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AdminUser
from app.models.app_settings import AppSetting
from app.services.admin import session
from tests.api.admin.test_settings_flags_routes import login
from tests.api.debt_fixture import (
    FIXED_NOW, SCENARIO_IDS, FixedDatetime, build_debt_fixture, uid,
)


def test_scenario_settings_post_approval_reaches_result_route(monkeypatch):
    monkeypatch.setattr(settings, 'admin_origin', 'https://admin.unifolio.in')
    monkeypatch.setattr(settings, 'admin_ip_allowlist', '')
    monkeypatch.setattr('app.api.admin.deps.datetime', FixedDatetime)
    runtime = build_debt_fixture()
    try:
        client = runtime.client
        client.base_url = 'https://admin.unifolio.in'
        client.headers['Origin'] = 'https://admin.unifolio.in'
        tokens = {}
        with Session(runtime.base.engine) as db:
            for name, key in (('ops', 'proposer'), ('owner', 'owner')):
                actor = db.get(AdminUser, uid(f'debt-wire-{key}'))
                pending, _ = session.start_pending(db, actor, ip=None, user_agent=None, now=FIXED_NOW)
                tokens[name] = session.promote(db, pending, 'active', now=FIXED_NOW)
            db.commit()

        path = f"/scenarios/{SCENARIO_IDS['rate']}/results"
        response = client.get(path)
        assert response.status_code == 200
        baseline = response.json()
        assert Decimal(baseline['rate_change_pp']) == Decimal('1')
        assert Decimal(next(row for row in baseline['credit_rows'] if row['label'] == 'AA')['spread_pp']) == Decimal('0.4')

        for suffix, value in (('rate_change_pp', '2'), ('spread_pp.aa', '0.9')):
            login(client, tokens, 'ops')
            proposal = client.post('/admin/api/settings', json={
                'key': f"scenario.{SCENARIO_IDS['rate']}.{suffix}", 'value': value,
                'effective_from': '2026-12-01', 'reason': 'Invented route proof',
            })
            assert proposal.status_code == 201
            row_id = proposal.json()['id']
            with Session(runtime.base.engine) as db:
                row = db.get(AppSetting, row_id)
                assert row.set_by == str(uid('debt-wire-proposer'))
                assert row.approved_by is None
            unchanged = client.get(path)
            assert unchanged.status_code == 200
            assert unchanged.json() == baseline
            assert client.post(f'/admin/api/settings/{row_id}/approve', json={
                'reason': 'Invented maker approval',
            }).status_code == 403
            login(client, tokens, 'owner')
            assert client.post(f'/admin/api/settings/{row_id}/approve', json={
                'reason': 'Invented checker approval',
            }).status_code == 204
            with Session(runtime.base.engine) as db:
                assert db.get(AppSetting, row_id).approved_by == str(uid('debt-wire-owner'))
            response = client.get(path)
            assert response.status_code == 200
            result = response.json()
            if suffix == 'rate_change_pp':
                assert Decimal(result['rate_change_pp']) == Decimal(value)
                assert result['debt_total']['move_rupees'] != baseline['debt_total']['move_rupees']
            else:
                aa = next(row for row in result['credit_rows'] if row['label'] == 'AA')
                assert Decimal(aa['spread_pp']) == Decimal(value)
                # The rate table stays rate-only; the credit line carries the spread's own rupee move.
                before = next(row for row in baseline['credit_rows'] if row['label'] == 'AA')
                assert aa['available'] and aa['move_rupees'] != before['move_rupees']
            baseline = result
    finally:
        runtime.close()
