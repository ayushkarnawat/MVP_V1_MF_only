from decimal import Decimal

import pytest

from app.services.assets import flag_gate
from tests.api.home_fixture import build_home_fixture


@pytest.mark.parametrize('member_scope', [False, True])
@pytest.mark.parametrize('flags_on', [False, True])
def test_investments_total_equals_home_total(monkeypatch, member_scope, flags_on):
    monkeypatch.setattr(flag_gate, 'flag_enabled', lambda *args, **kwargs: flags_on)
    runtime = build_home_fixture()
    try:
        root = (f'/household-members/{runtime.household.dev_id}' if member_scope else '/household/aggregate')
        home = runtime.client.get(root + '/home/summary')
        investments = runtime.client.get(root + '/portfolio-allocation')
        assert home.status_code == investments.status_code == 200
        body = investments.json()
        assert body['wealth'] == home.json()['wealth']
        if flags_on:
            assert sum(Decimal(b['current_value']) for b in body['buckets'] if b['status'] == 'live') == body['wealth']['total_rupees']
        for label in ('Gold', 'Real Estate'):
            row = next(b for b in body['buckets'] if b['label'] == label)
            # Gold stays live whenever the family holds gold funds, even with the gold-asset flag off
            # (QA review fix); Real Estate has no such holdings and follows the flag.
            expected_live = flags_on or (label == 'Gold' and Decimal(row['current_value']) > 0)
            assert row['status'] == ('live' if expected_live else 'coming_soon')
    finally:
        runtime.close()
