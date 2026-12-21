import json
from pathlib import Path

import pytest

from scripts.dump_wire_samples import REQUESTS, write_fixture_set


ROOT = Path(__file__).resolve().parents[3]


def test_wire_samples_are_current(tmp_path):
    assert write_fixture_set(ROOT, check=True) == len(REQUESTS)
    def sample(feature, name):
        base = 'frontend/src/admin' if feature == 'admin' else f'frontend/src/features/{feature}'
        path = ROOT / f'{base}/fixtures/wire/{name}.json'
        return json.loads(path.read_text(encoding='utf-8'))

    holdings = sample('mutual-funds', 'holdings_debt')
    assert {'held', 'side_pocket', 'wound_up', 'no_price'} <= {row['status'] for row in holdings['holdings']}
    assert holdings['not_counted']
    assert any(row['maturity_date'] for row in holdings['holdings'])
    assert any(row['segregation'] for row in holdings['holdings'])
    assert any(row['closed_reason'] == 'matured' for row in holdings['realized_summary']['funds'])
    allocation = sample('mutual-funds', 'asset_allocation_debt')['sections']['asset_allocation']['payload']
    assert allocation['debt']['by_type'] and allocation['debt']['by_maturity']
    assert allocation['debt']['credit_funds'] and allocation['holdings_as_of']
    assert allocation['debt']['weighted_ytm'] is not None
    for key, count, state in (('corporate', 21, 'ok'), ('liquid', 7, 'small'), ('gilt', 5, 'hidden')):
        peer = sample('individual-fund', f'{key}_performance')['peer_median']
        assert (peer['fund_count'], peer['state']) == (count, state)
    for name in ('rate_half', 'rate_one', 'rate_two', 'rate_minus_one'):
        assert sample('planning', name)['debt_rows']
    assert any(row['basis'] and row['basis_label'] for row in sample('planning', 'crisis')['by_fund'])
    assert sample('admin', 'classes_changed') and sample('admin', 'class_overrides')
    lines = sample('admin', 'today_debt')['needs_a_person']['lines']
    assert {'Debt files', 'Risk-free series', 'Fund classes'} <= {row['kind_label'] for row in lines}
    # Check compares fresh routes, reports missing/stale files, and never repairs them.
    write_fixture_set(tmp_path)
    first = tmp_path / next(iter(REQUESTS))
    first.write_bytes(b'{}\n')
    with pytest.raises(RuntimeError, match='DRIFT'):
        write_fixture_set(tmp_path, check=True)
    assert first.read_bytes() == b'{}\n'
    first.unlink()
    with pytest.raises(RuntimeError, match='missing'):
        write_fixture_set(tmp_path, check=True)
    assert not first.exists()


def test_every_listed_path_is_in_the_route_table():
    from app.main import app
    from starlette.routing import Match

    for spec in REQUESTS.values():
        path = spec.path.split('?', 1)[0]
        scope = {'type': 'http', 'path': path, 'root_path': '', 'method': spec.method}
        assert any(route.matches(scope)[0] == Match.FULL for route in app.routes), (
            spec.method, spec.path,
        )
