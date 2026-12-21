"""Capture real debt routes. UUID5 seeds and frozen clocks live in debt_fixture.

No response keys are renamed or removed. Object keys are sorted; route array
ordering is preserved. --list needs neither the app nor a TestClient. --check
compares UTF-8/LF bytes and never writes. Run from backend after Claude's tests.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@dataclass(frozen=True)
class FixtureSpec:
    method: str
    path: str
    variant: str = 'base'


# Same namespace/key as the shared fund-page builder and Home uid helper.
_FUND_NAMESPACE = UUID('5f7b6a3a-1b7a-4b6a-9b1a-2c6a7a2a6a7a')
_HOME_NAMESPACE = UUID('a9e2af5e-e37b-5dc5-bba2-94130b7d7c2e')


def _fund(key: str, section: str) -> str:
    identity = uuid5(_FUND_NAMESPACE, f'scheme-debt-wire-{key}')
    return f'/fund-page/{identity}/{section}'


def _scenario(key: str) -> str:
    identity = uuid5(_HOME_NAMESPACE, f'debt-wire-{key}')
    return f'/scenarios/{identity}/results'


def _file(feature: str, name: str) -> str:
    # Admin lives under src/admin, not src/features (the admin isolation guard forbids the latter).
    base = 'frontend/src/admin' if feature == 'admin' else f'frontend/src/features/{feature}'
    return f'{base}/fixtures/wire/{name}.json'


REQUESTS = {
    _file('mutual-funds', 'holdings_debt'): FixtureSpec('GET', '/household/aggregate/holdings'),
    _file('mutual-funds', 'asset_allocation_debt'): FixtureSpec('GET', '/analytics/combined'),
    **{
        _file('individual-fund', f'{key}_{section}'): FixtureSpec('GET', _fund(key, section))
        for key in ('corporate', 'liquid')
        for section in ('portfolio-composition', 'risk')
    },
    **{
        _file('individual-fund', f'{key}_performance'): FixtureSpec('GET', _fund(key, 'performance') + '?period=1Y')
        for key in ('corporate', 'liquid', 'gilt')
    },
    **{
        _file(feature, f'rate_{label}'): FixtureSpec('GET', _scenario('rate') + f'?rate_pp={rate}')
        for feature in ('planning', 'scenarios')
        for label, rate in (('half', '0.5'), ('one', '1'), ('two', '2'), ('minus_one', '-1'))
    },
    **{
        _file(feature, 'crisis'): FixtureSpec('GET', _scenario('crisis'))
        for feature in ('planning', 'scenarios')
    },
    _file('admin', 'classes_changed'): FixtureSpec('GET', '/admin/api/reference/classes_changed?since=2026-11-01'),
    _file('admin', 'today_debt'): FixtureSpec('GET', '/admin/api/today'),
    _file('admin', 'class_overrides'): FixtureSpec('GET', '/admin/api/reference/class_overrides'),
    # fix/admin-rc6: one real sample per admin page whose shape the front end reads.
    **{
        _file('admin', name): FixtureSpec('GET', path, 'admin')
        for name, path in (
            ('admin_today', '/admin/api/today'),
            ('admin_jobs', '/admin/api/jobs'),
            ('admin_sources_all', '/admin/api/sources?view=all'),
            ('admin_system', '/admin/api/system'),
            ('admin_mf_central', '/admin/api/mf-central'),
            ('admin_settings', '/admin/api/settings'),
            ('admin_reference_escalation', '/admin/api/reference/escalation'),
            ('admin_reference_exit_loads', '/admin/api/reference/exit_loads'),
            ('admin_reference_sebi_registers', '/admin/api/reference/sebi_registers'),
            ('admin_reference_arn_cache', '/admin/api/reference/arn_cache'),
            ('admin_results', '/admin/api/results'),
            ('admin_quality', '/admin/api/quality'),
            ('admin_quality_queue', '/admin/api/quality/queue'),
            ('admin_privacy', '/admin/api/privacy'),
            ('admin_email_tiles', '/admin/api/email/tiles'),
            ('admin_user_account', f"/admin/api/users/{uuid5(_HOME_NAMESPACE, 'user')}"),
            # fix/admin-rc7: the shell (/me), the top search and the pages that had no real sample.
            ('admin_me', '/admin/api/me'),
            ('admin_search_users', '/admin/api/search?q=asha'),
            ('admin_flags', '/admin/api/flags'),
            ('admin_content_consent', '/admin/api/content?kind=consent'),
            ('admin_setting_history_score_visible', '/admin/api/settings/explore.score_visible/history'),
            ('admin_admins', '/admin/api/admins'),
            ('admin_audit', '/admin/api/audit'),
            ('admin_email_log', '/admin/api/email/log'),
            # Tax D3: the Tax rules page over the real seeded rule table (v2026.1). The old
            # /tax-rules?tax_year= list is no longer read by the page.
            ('admin_tax_rules_page', '/admin/api/tax-rules/page'),
        )
    },
}


def write_fixture_set(root: Path, *, check: bool = False) -> int:
    from tests.api.admin_wire_fixture import build_admin_fixture
    from tests.api.debt_fixture import build_debt_fixture

    from contextlib import ExitStack
    from unittest.mock import patch

    from app.config import settings
    from app.services.admin.system import REQUIRED_SECRETS

    errors = []
    for variant in dict.fromkeys(spec.variant for spec in REQUESTS.values()):
        # Today and System name the missing required settings, so pin which ones are set: the
        # samples must not depend on the shell or test conftest that runs this. Two are left empty,
        # as on staging (an empty IP allowlist and no SES feedback topic yet).
        # Only the System snapshot's view is pinned; the app's real settings are untouched.
        class _PinnedSecrets:
            def __getattr__(self, name):
                if name in REQUIRED_SECRETS:
                    return '' if name in {'admin_ip_allowlist', 'ses_feedback_topic_arn'} else 'set'
                return getattr(settings, name)

        pinned = ExitStack()
        pinned.enter_context(patch('app.services.admin.system.settings', _PinnedSecrets()))
        try:
            runtime = build_admin_fixture() if variant == 'admin' else build_debt_fixture(variant=variant)
        except BaseException:
            pinned.close()
            raise
        runtime.patches.push(pinned)
        try:
            for filename, spec in REQUESTS.items():
                if spec.variant != variant:
                    continue
                try:
                    response = runtime.client.request(spec.method, spec.path)
                except Exception as exc:
                    errors.append(f'GAP {spec.method} {spec.path}: {type(exc).__name__}: {exc}')
                    continue
                if response.status_code != 200:
                    errors.append(f'GAP {spec.method} {spec.path}: HTTP {response.status_code}: {response.text}')
                    continue
                payload = response.json()
                if isinstance(payload, dict) and payload.get('status') == 'unavailable':
                    errors.append(f'GAP {spec.method} {spec.path}: {payload}')
                    continue
                rendered = (json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode('utf-8')
                destination = root / filename
                if check:
                    if not destination.exists():
                        errors.append(f'DRIFT missing {filename}')
                    elif destination.read_bytes() != rendered:
                        errors.append(f'DRIFT stale {filename}')
                elif not destination.exists() or destination.read_bytes() != rendered:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(rendered)
        finally:
            runtime.close()
    if errors:
        raise RuntimeError('\n'.join(errors))
    return len(REQUESTS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail on missing or stale wire samples; write nothing')
    parser.add_argument('--list', action='store_true', help='List requests without importing the app')
    args = parser.parse_args()
    if args.list:
        for filename, spec in REQUESTS.items():
            print(f'{filename}\t{spec.method}\t{spec.path}\t{spec.variant}')
        return
    try:
        count = write_fixture_set(Path(__file__).resolve().parents[2], check=args.check)
    except RuntimeError as exc:
        parser.exit(1, f'{exc}\n')
    print(f'{"checked" if args.check else "wrote"} {count} debt wire samples')


if __name__ == '__main__':
    main()
