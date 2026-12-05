from __future__ import annotations

import asyncio
import json
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import patch

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from app.models.admin import AdminUser
from app.models.app_settings import FeatureFlag
from app.models.enums import AssetType, SchemePlanType, TransactionType
from app.models.reference import (
    FundClassLog, Scenario, ScenarioHypotheticalAssumption, Scheme,
    SchemeHolding, SchemeReportedValuation,
)
from app.models.transaction import Transaction
from app.services.admin.settings_admin import approve_setting, propose_setting
from app.services.analytics.asset_allocation_lookthrough import compute_asset_allocation
from app.services.analytics.scenario_assumptions import RATING_BUCKETS
from app.services.analytics.scenario_engine import compute_scenario_results
from app.services.classifier_overrides import PREFIX
from app.services.settings import clear_settings_cache
from tests.api.home_fixture import HomeFixtureRuntime, HomeHousehold, build_home_fixture, uid
from tests.services.fund_page.factories import (
    add_disclosure_batch, add_folio, add_nav_closed_form, add_purchase,
    add_scheme, put_section, uid as fund_uid,
)

FIXED_NOW = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)
AS_OF = date(2026, 11, 30)
START = date(2007, 1, 1)
PLAN = SchemePlanType.DIRECT
SCENARIO_IDS = {key: uid(f'debt-wire-{key}') for key in ('rate', 'crisis')}
# The shared builders derive these UUID5s from their own fixed namespace.
SCHEME_IDS = {key: fund_uid(f'scheme-debt-wire-{key}') for key in (
    'liquid', 'corporate', 'gilt', 'fmp', 'pocket', 'wound', 'unpriced',
    'credit', 'arbitrage', 'equity-a', 'equity-b', 'closed',
)}


class FixedDate(date):
    @classmethod
    def today(cls):
        return FIXED_NOW.date()


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return FIXED_NOW.astimezone(tz) if tz is not None else FIXED_NOW.replace(tzinfo=None)


@dataclass
class DebtFixtureRuntime:
    base: HomeFixtureRuntime
    patches: ExitStack

    @property
    def client(self) -> TestClient:
        return self.base.client

    @property
    def household(self) -> HomeHousehold:
        return self.base.household

    def close(self) -> None:
        try:
            self.base.close()
        finally:
            self.patches.close()
            clear_settings_cache()


def _disclosure(db: Session, scheme: Scheme, number: int, *, debt: bool) -> None:
    weights = ('20', '50', '10', '10', '10') if debt else ('100',)
    batch = add_disclosure_batch(db, scheme, AS_OF, [
        (f'Invented instrument {number}-{i}', f'ZZ{number:06d}{i:04d}', Decimal(weight),
         AssetType.DEBT if debt else AssetType.EQUITY_DOMESTIC, None)
        for i, weight in enumerate(weights)
    ])
    if not debt:
        return
    rows = db.query(SchemeHolding).filter_by(batch_id=batch.id).order_by(SchemeHolding.instrument_name).all()
    for i, (row, bucket) in enumerate(zip(rows, RATING_BUCKETS)):
        row.rating_bucket = bucket
        row.rating_raw = ('SOV', 'AAA', 'AA', 'A', 'Unrated')[i]
        row.ytm = Decimal('6.5') + Decimal(i) / 10
        row.maturity_date = date(2027 + i, 3, 31)
        row.instrument_kind = 'government_security' if i == 0 else 'corporate_bond'
    # This one genuine missing-column case supplies the Admin Debt files line.
    if scheme.id == SCHEME_IDS['unpriced']:
        for row in rows:
            row.rating_raw = row.rating_bucket = None
    for metric, value in (
        ('portfolio_ytm', '6.75'), ('modified_duration', '3.10'),
        ('macaulay_duration', '3.30'), ('average_maturity', '4.25'),
    ):
        db.add(SchemeReportedValuation(
            id=uid(f'debt-wire-{scheme.id}-{metric}'), scheme_id=scheme.id,
            reference_period=AS_OF, metric=metric, value=Decimal(value),
            method='file_footer', basis='not_stated', source_file='synthetic-debt-wire',
            page=1, parsed_at=FIXED_NOW,
        ))


def _seed(db: Session, runtime: HomeFixtureRuntime) -> None:
    specs = (
        ('liquid', 'Invented Liquid Fund', 'Debt Scheme - Liquid Fund'),
        ('corporate', 'Invented Corporate Bond Fund', 'Debt Scheme - Corporate Bond Fund'),
        ('gilt', 'Invented Gilt Fund', 'Debt Scheme - Gilt Fund'),
        ('fmp', 'Invented FMP (31 Mar 2028)', 'Debt Scheme - Fixed Maturity Plans'),
        ('credit', 'Invented Credit Risk Fund', 'Debt Scheme - Credit Risk Fund'),
        ('pocket', 'Invented Credit Risk Fund - Segregated Portfolio 1', 'Debt Scheme - Credit Risk Fund'),
        ('wound', 'Invented Wound Up Fund', 'Debt Scheme - Short Duration Fund'),
        ('unpriced', 'Invented Unpriced Fund', 'Debt Scheme - Money Market Fund'),
        ('arbitrage', 'Invented Arbitrage Fund', 'Hybrid Scheme - Arbitrage Fund'),
        ('equity-a', 'Invented Large Cap Fund', 'Equity Scheme - Large Cap Fund'),
        ('equity-b', 'Invented Flexi Cap Fund', 'Equity Scheme - Flexi Cap Fund'),
        ('closed', 'Invented FMP (15 Apr 2026)', 'Debt Scheme - Fixed Maturity Plans'),
    )
    schemes = {}
    for number, (key, name, category) in enumerate(specs):
        scheme = add_scheme(db, f'debt-wire-{key}', category, PLAN,
                            None if key in {'unpriced', 'wound'} else f'WIRE-{key}',
                            name=name, amc_name='Invented Wire Mutual Fund')
        scheme.isin = f'ZZWIRE{number:06d}'
        schemes[key] = scheme
        member = runtime.household.dev_id if key in {'credit', 'pocket'} or number % 2 else runtime.household.asha_id
        folio = add_folio(db, scheme, member, 'WIRE-CREDIT' if key in {'credit', 'pocket'} else f'WIRE-{key}')
        buy = add_purchase(db, folio, date(2019, 1, number + 1), Decimal('100'), Decimal('100'))
        if key == 'liquid':
            for suffix, kind, amount in (
                ('dividend', TransactionType.DIVIDEND_PAYOUT, '800'),
                ('tds', TransactionType.TDS, '80'),
            ):
                db.add(Transaction(
                    id=uid(f'debt-wire-{suffix}'), folio_id=folio.id, import_id=buy.import_id,
                    type=kind, date=date(2026, 7, 1), amount=Decimal(amount),
                    units=Decimal('0'), nav=Decimal('0'),
                ))
        if key == 'pocket':
            buy.type = TransactionType.SEGREGATION
            buy.date = date(2020, 4, 24)
            buy.amount = buy.nav = Decimal('0')
        if key == 'closed':
            db.add(Transaction(
                id=uid('debt-wire-maturity-payout'), folio_id=folio.id, import_id=buy.import_id,
                type=TransactionType.REDEMPTION, date=date(2026, 4, 15),
                amount=Decimal('12000'), units=Decimal('100'), nav=Decimal('120'),
            ))
        if key != 'unpriced':
            end = AS_OF if key == 'wound' else date(2026, 4, 15) if key == 'closed' else FIXED_NOW.date()
            add_nav_closed_form(db, scheme, START, end, Decimal('0.04') + Decimal(number) / 1000)
        _disclosure(db, scheme, number, debt=key not in {'arbitrage', 'equity-a', 'equity-b'})
    # Counts include the household fund: 21 corporate, 7 liquid, 5 gilt.
    for key, count in (('corporate', 21), ('liquid', 7), ('gilt', 5)):
        for i in range(1, count):
            peer = add_scheme(db, f'debt-wire-peer-{key}-{i}', schemes[key].sebi_category,
                              PLAN, f'WIRE-PEER-{key}-{i}', name=f'Invented {key} peer {i}')
            add_nav_closed_form(db, peer, date(2025, 11, 1), FIXED_NOW.date(),
                                Decimal('0.03') + Decimal(i) / 1000)
    db.add(Scenario(id=SCENARIO_IDS['rate'], name='Invented rate and spread shock',
                    description='Synthetic approved assumptions.', scenario_type='HYPOTHETICAL', display_rank=1))
    crisis = Scenario(id=SCENARIO_IDS['crisis'], name='Invented crisis window',
                      description='Synthetic NAV history, real scenario computation.',
                      scenario_type='CRASH', start_date=date(2020, 3, 2), end_date=date(2020, 4, 30), display_rank=2)
    db.add(crisis)
    db.flush()
    for asset, pct in (('Equity', '-20'), ('Debt-short', '-1'), ('Debt-long', '-4'), ('Hybrid', '-10'), ('Other', '-5')):
        db.add(ScenarioHypotheticalAssumption(scenario_id=SCENARIO_IDS['rate'], asset_class=asset,
                                              assumed_pct_change=Decimal(pct), assumption_note='Invented fixture assumption'))
    owner = AdminUser(id=uid('debt-wire-owner'), name='Invented Owner', email='wire-owner@example.invalid',
                      role='owner', status='active', created_at=FIXED_NOW)
    proposer = AdminUser(id=uid('debt-wire-proposer'), name='Invented Operator', email='wire-ops@example.invalid',
                         role='ops', status='active', created_at=FIXED_NOW)
    db.add_all([owner, proposer])
    for day, kind in ((date(2026, 11, 1), 'short_term'), (AS_OF, 'medium_long')):
        db.add(FundClassLog(id=uid(f'debt-wire-class-{day}'), scheme_id=schemes['corporate'].id,
                            asset_class='debt', debt_type=kind, tax_class='specified', source='category', seen_on=day))
    db.commit()
    for suffix, value in [('rate_change_pp', '1'), *[(f'spread_pp.{bucket}', value) for bucket, value in
                              zip(RATING_BUCKETS, ('0', '0.1', '0.4', '1.5', '2'))]]:
        row_id = propose_setting(db, proposer, f"scenario.{SCENARIO_IDS['rate']}.{suffix}", value,
                                 effective_from=START, reason='Synthetic wire assumption')
        approve_setting(db, owner, row_id, reason='Synthetic owner approval')
    override = json.dumps({'asset_class': 'debt', 'debt_type': 'medium_long', 'tax_class': 'specified',
                           'reason': 'Synthetic wire override'})
    row_id = propose_setting(db, proposer, f"{PREFIX}{schemes['corporate'].id}", override,
                             effective_from=START, reason='Synthetic wire override')
    approve_setting(db, owner, row_id, reason='Synthetic owner approval')
    db.add(FeatureFlag(key='scenario_hypotheticals', environment=settings.environment, on=True,
                       allow_list=[], set_by=str(proposer.id), approved_by=str(owner.id), at=FIXED_NOW))
    db.commit()
    compute_scenario_results(db, crisis)
    allocation = asyncio.run(compute_asset_allocation(db, [runtime.household.asha_id, runtime.household.dev_id]))
    put_section(db, runtime.household.user_id, 'combined', 'asset_allocation',
                allocation.model_dump(mode='json'), FIXED_NOW)
    db.commit()


def build_debt_fixture(*, variant: str = 'base') -> DebtFixtureRuntime:
    if variant != 'base':
        raise ValueError(f'Unknown debt fixture variant: {variant}')
    patches = ExitStack()
    base = None
    try:
        # Freeze inputs to the real services; never patch a route response.
        for module in ('app.services.dashboard.holdings', 'app.services.dashboard.nav',
                       'app.services.analytics.scenario_engine'):
            patches.enter_context(patch(f'{module}.date', FixedDate))
        # holdings reads the India date through this helper, not date.today()
        patches.enter_context(patch('app.services.dashboard.holdings.today_ist', lambda: FIXED_NOW.date()))
        for module in ('app.api.admin.today', 'app.services.admin.reference',
                       'app.services.settings', 'app.services.classifier_overrides',
                       'app.services.admin.settings_admin', 'app.services.admin.audit',
                       'app.models.reference', 'app.models.admin'):
            patches.enter_context(patch(f'{module}.datetime', FixedDatetime))
        patches.enter_context(patch('app.services.dashboard.nav._fetch_nav_history',
                                    side_effect=RuntimeError('Wire fixtures must not fetch live NAVs')))
        from app.services.admin import today as today_view
        from app.services.admin.today_modules import register_providers
        providers = dict(today_view._PROVIDERS)
        def restore_providers() -> None:
            today_view._PROVIDERS.clear()
            today_view._PROVIDERS.update(providers)
        patches.callback(restore_providers)
        register_providers()
        clear_settings_cache()
        base = build_home_fixture(variant='empty', now=FIXED_NOW)
        override = base.client.app.dependency_overrides[get_db]()
        try:
            _seed(next(override), base)
        finally:
            override.close()
        # As with household auth, inject a synthetic actor; keep real route services.
        from app.api.admin import reference, today
        for router in (reference.router, today.router):
            for route in router.routes:
                for dependency in route.dependant.dependencies:
                    if dependency.name == 'actor':
                        def owner(db: Session = Depends(get_db)) -> AdminUser:
                            actor = db.get(AdminUser, uid('debt-wire-owner'))
                            assert actor is not None
                            return actor
                        base.client.app.dependency_overrides[dependency.call] = owner
                        patches.callback(base.client.app.dependency_overrides.pop, dependency.call, None)
        return DebtFixtureRuntime(base, patches)
    except BaseException:
        if base is not None:
            base.close()
        patches.close()
        clear_settings_cache()
        raise
