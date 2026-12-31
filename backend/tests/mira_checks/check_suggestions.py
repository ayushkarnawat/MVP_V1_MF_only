"""T6 check (6d): 100 made-up families over 40 funds for buy & stop suggestions."""
from __future__ import annotations

import importlib.util
import random
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select

from app.models.mira import MiraSuggestion
from app.services.mira.errors import MiraError
from app.services.mira.skills.base import SkillContext
from app.services.mira.suggest_buy import pick_three
from app.services.mira.suggest_record import RULE_VERSION
from app.services.mira.suggest_stop import should_stop
from tests.mira_checks.d_cases import (
    SEED,
    TODAY,
    build_universe,
    enable_suggestions_for_users,
    generate_100_families,
    materialize_family,
)

_ZERO = Decimal('0')


def _seed_tax_rule(db) -> None:
    path = Path(__file__).resolve().parents[2] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('checks_tax_seed_6d', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()


def _months_until(target: date, today: date) -> int:
    return (target.year - today.year) * 12 + (target.month - today.month)


def _limit_matches_fund(limit_name: str | None, fund_name: str) -> bool:
    if limit_name is None:
        return True
    wanted = [w for w in re.findall(r'\w+', limit_name.casefold()) if w != 'and']
    return bool(wanted) and set(wanted) <= set(re.findall(r'\w+', fund_name.casefold()))


def test_suggestions(db_session) -> None:
    _seed_tax_rule(db_session)
    universe = build_universe(db_session)
    rng = random.Random(SEED)
    families = generate_100_families(rng, universe)

    materialized = [materialize_family(db_session, spec) for spec in families]
    allowed_ids = [user.id for spec, (user, _, _, _) in zip(families, materialized) if spec.switch_on]
    enable_suggestions_for_users(db_session, allowed_ids)

    failures: list[str] = []
    families_with_pick = 0
    total_picks = 0
    total_stops = 0

    for spec, (user, _adult_ids, all_ids, _child_id) in zip(families, materialized):
        case_errors: list[str] = []

        # Compute expected adult-only holdings and sector amounts from our own inputs
        adult_held: dict = {}
        adult_total = _ZERO
        adult_sectors: dict[str, Decimal] = {}
        for role, sid, amt, _ in spec.holdings:
            if role in ('adult', 'spouse'):
                adult_held[sid] = adult_held.get(sid, _ZERO) + amt
                adult_total += amt
                for sk, w in universe.by_id[sid].sector_weights.items():
                    adult_sectors[sk] = adult_sectors.get(sk, _ZERO) + (amt * w / Decimal('100'))

        has_near_goal = any(
            g_owner in ('account', 'adult') and g_inc and 0 <= _months_until(g_date, TODAY) <= 24
            for g_owner, _, g_date, g_inc, _ in spec.goals
        )
        has_high_loan = any(rate > Decimal('9') for _, rate, _ in spec.loans)

        ctx = SkillContext(
            db=db_session,
            user=user,
            member_ids=all_ids,
            member_label=f'Family_{spec.idx}',
            today=TODAY,
            language=spec.language,
        )

        # --- Check buy suggestions ---
        buy_res = pick_three(ctx, spec.buy_amount)
        real_picks = [p for p in buy_res.picks if p.kind in ('fund', 'repay_loan')]

        if not spec.switch_on:
            if buy_res.picks or buy_res.chosen is not None:
                case_errors.append(f'switch off expected no picks, got {len(buy_res.picks)}')
        else:
            if len(buy_res.picks) > 3:
                case_errors.append(f'expected <=3 picks, got {len(buy_res.picks)}')
            if buy_res.rule_version != RULE_VERSION:
                case_errors.append(f'expected rule_version={RULE_VERSION}, got {buy_res.rule_version}')

            if real_picks:
                families_with_pick += 1
                total_picks += len(real_picks)

            for p in real_picks:
                if not p.reasons:
                    case_errors.append(f'pick {p.name} missing reasons')
                if not isinstance(p.risks, tuple):
                    case_errors.append(f'pick {p.name} missing risks tuple')

                if p.kind == 'fund':
                    if p.scheme_id in universe.unknown_cost_ids:
                        case_errors.append(f'picked unknown-cost fund {p.name}')
                    if p.scheme_id in universe.on_hold_ids:
                        case_errors.append(f'picked on-hold-score fund {p.name}')
                    if p.scheme_id in universe.ineligible_ids:
                        case_errors.append(f'picked ineligible fund {p.name}')
                    if has_near_goal and p.scheme_id in universe.share_fund_ids:
                        case_errors.append(f'picked share fund {p.name} despite near goal')

                    # Own limit check after buying
                    new_total = adult_total + spec.buy_amount
                    f_spec = universe.by_id[p.scheme_id]
                    for _, l_kind, l_name, l_pct in spec.limits:
                        if l_kind == 'fund' and _limit_matches_fund(l_name, p.name):
                            new_share = (adult_held.get(p.scheme_id, _ZERO) + spec.buy_amount) / new_total * Decimal('100')
                            if new_share > l_pct:
                                case_errors.append(f'fund limit {l_pct}% broken by {p.name}: {new_share:.2f}%')
                        elif l_kind == 'sector':
                            for sk, w in f_spec.sector_weights.items():
                                if l_name is None or sk == l_name:
                                    added = spec.buy_amount * w / Decimal('100')
                                    new_share = (adult_sectors.get(sk, _ZERO) + added) / new_total * Decimal('100')
                                    if new_share > l_pct:
                                        case_errors.append(f'sector limit {sk} {l_pct}% broken by {p.name}: {new_share:.2f}%')
                elif p.kind == 'repay_loan' and not has_high_loan:
                    case_errors.append('repay_loan picked without loan > 9%')

            saved_buys = db_session.scalars(
                select(MiraSuggestion).where(MiraSuggestion.user_id == user.id, MiraSuggestion.kind == 'buy')
            ).all()
            if len(saved_buys) != len(real_picks):
                case_errors.append(f'expected {len(real_picks)} saved buy rows, got {len(saved_buys)}')
            elif any(row.rule_version != RULE_VERSION for row in saved_buys):
                case_errors.append('saved buy row has wrong rule_version')

        # --- Check stop suggestions ---
        if spec.stop_target is not None:
            stop_res = should_stop(ctx, spec.stop_target)
            if not spec.switch_on:
                if stop_res.picks or stop_res.chosen is not None:
                    case_errors.append('switch off expected no stop pick')
            else:
                if spec.stop_expected is True and not stop_res.picks:
                    case_errors.append('expected stop pick, got none')
                if spec.stop_expected is False and stop_res.picks:
                    case_errors.append(f'expected no stop pick, got {len(stop_res.picks)}')

                if stop_res.picks:
                    total_stops += 1
                    sp = stop_res.picks[0]
                    if len(sp.reasons) < 2:
                        case_errors.append(f'stop pick had {len(sp.reasons)} reasons (<2)')
                    risk_keys = {r.key for r in sp.risks}
                    if sp.tax is None and 'suggest.risk.tax_unknown' not in risk_keys:
                        case_errors.append('stop pick missing tax and tax_unknown risk')
                    if sp.exit_load is None and 'suggest.risk.exit_load_unknown' not in risk_keys:
                        case_errors.append('stop pick missing exit_load and exit_load_unknown risk')
                    if stop_res.amount != adult_held.get(spec.stop_target, _ZERO):
                        case_errors.append(
                            f'stop amount {stop_res.amount} != adult holding {adult_held.get(spec.stop_target, _ZERO)}'
                        )

                saved_stops = db_session.scalars(
                    select(MiraSuggestion).where(MiraSuggestion.user_id == user.id, MiraSuggestion.kind == 'stop')
                ).all()
                expected_stop_rows = 1 if stop_res.picks else 0
                if len(saved_stops) != expected_stop_rows:
                    case_errors.append(f'expected {expected_stop_rows} saved stop rows, got {len(saved_stops)}')
                elif any(row.rule_version != RULE_VERSION for row in saved_stops):
                    case_errors.append('saved stop row has wrong rule_version')

        # --- Check child-only fund is never visible ---
        if spec.switch_on and spec.child_only_fund is not None and spec.child_only_fund not in adult_held:
            try:
                should_stop(ctx, spec.child_only_fund)
                case_errors.append('child-only fund did not raise MiraError(not_found)')
            except MiraError:
                pass

        if not spec.switch_on:
            saved_all = db_session.scalars(select(MiraSuggestion).where(MiraSuggestion.user_id == user.id)).all()
            if saved_all:
                case_errors.append(f'switch off saved {len(saved_all)} MiraSuggestion rows')

        if case_errors:
            failures.append(f'family {spec.idx}: ' + '; '.join(case_errors))

    if families_with_pick < 60:
        failures.append(f'too thin: only {families_with_pick} families had a buy pick (<60)')
    if total_stops < 10:
        failures.append(f'too thin: only {total_stops} stop suggestions (<10)')

    assert not failures, f'{len(failures)} failures (showing up to 10):\n' + '\n'.join(failures[:10])
    print(f'suggestions: 100 families, {total_picks} picks, {total_stops} stops, 0 rules broken')
