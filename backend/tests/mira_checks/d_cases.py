"""Rule-built 40-fund universe, 100-family cases, and 50-screen OCR cases for T6 checks (6d)."""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from app.config import settings
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.assets import Asset, AssetLiability, AssetOwner, LiabilityBalance
from app.models.enums import (
    AssetType,
    DisclosureBatchStatus,
    ImportStatus,
    PlanType,
    Relationship,
    SchemePlanType,
    TransactionType,
)
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraGoalProfile, MiraMemory
from app.models.reference import (
    DisclosureBatch,
    ExploreFundMetrics,
    FundScoreV2,
    NavHistory,
    Scheme,
    SchemeFacts,
    SchemeHolding,
    SchemeTer,
    StockMaster,
)
from app.models.tax import MemberTaxProfile
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.settings import clear_settings_cache

TODAY = date(2026, 12, 31)
SEED = 20261231

_ZERO = Decimal('0')


@dataclass(frozen=True)
class FundSpec:
    code: str
    name: str
    sebi_category: str
    cat_key: str
    cat_raw: str
    plan: SchemePlanType
    is_active: bool
    is_index: bool
    eligibility: str
    aum: Decimal
    history_days: int
    ter: Decimal | None
    ter_period: date | None
    score: Decimal | None
    score_held: bool
    volatility: Decimal
    ret_3y: Decimal
    holds_shares: bool
    sector_weights: dict[str, Decimal]
    exit_load_pct: Decimal | None
    bad_day_drop: bool = False


@dataclass
class Universe:
    specs: list[FundSpec]
    by_code: dict[str, tuple[FundSpec, Scheme]]
    by_id: dict[UUID, FundSpec]
    unknown_cost_ids: set[UUID]
    on_hold_ids: set[UUID]
    ineligible_ids: set[UUID]
    share_fund_ids: set[UUID]
    stop_candidate_codes: list[str]
    bad_day_code: str
    one_reason_code: str
    healthy_codes: list[str]


def _universe_specs() -> list[FundSpec]:
    specs: list[FundSpec] = []
    # 1. Six Flexi Cap funds (4 healthy peers + 2 expensive/lagging stop candidates)
    flexi_configs = [
        ('700001', 'Alpha Flexi Cap Fund - Direct - Growth', Decimal('0.45'), Decimal('94.0'), Decimal('16.5'), {'it_tech': Decimal('30'), 'banks_financials': Decimal('25')}, Decimal('1.0')),
        ('700002', 'Beta Flexi Cap Fund - Direct - Growth', Decimal('0.50'), Decimal('91.0'), Decimal('16.0'), {'banks_financials': Decimal('35'), 'energy': Decimal('15')}, Decimal('1.0')),
        ('700003', 'Gamma Flexi Cap Fund - Direct - Growth', Decimal('0.55'), Decimal('88.0'), Decimal('15.8'), {'pharma_health': Decimal('30'), 'energy': Decimal('20')}, None),
        ('700004', 'Delta Flexi Cap Fund - Direct - Growth', Decimal('0.60'), Decimal('85.0'), Decimal('16.2'), {'it_tech': Decimal('10'), 'pharma_health': Decimal('25')}, Decimal('1.0')),
        ('700005', 'Lagging Flexi Cap Fund - Direct - Growth', Decimal('1.40'), Decimal('68.0'), Decimal('10.0'), {'it_tech': Decimal('20'), 'banks_financials': Decimal('20')}, Decimal('1.0')),
        ('700006', 'Costly Flexi Cap Fund - Direct - Growth', Decimal('1.55'), Decimal('66.0'), Decimal('9.5'), {'banks_financials': Decimal('30'), 'energy': Decimal('20')}, None),
    ]
    for code, name, ter, score, ret3y, secs, ex_load in flexi_configs:
        specs.append(FundSpec(
            code=code, name=name, sebi_category='Equity Scheme - Flexi Cap Fund',
            cat_key='flexi_cap', cat_raw='Flexi Cap Fund', plan=SchemePlanType.DIRECT,
            is_active=True, is_index=False, eligibility='ok', aum=Decimal('90000'),
            history_days=1600, ter=ter, ter_period=date(2026, 12, 1),
            score=score, score_held=False, volatility=Decimal('14.0'), ret_3y=ret3y,
            holds_shares=True, sector_weights=secs, exit_load_pct=ex_load,
        ))

    # 2. Four Large Cap funds (including 1 bad-day fund and 1 one-reason-only fund)
    large_configs = [
        ('700007', 'Nova Large Cap Fund - Direct - Growth', Decimal('0.40'), Decimal('90.0'), Decimal('15.5'), {'banks_financials': Decimal('30'), 'energy': Decimal('20')}, Decimal('1.0'), False),
        ('700008', 'Orion Large Cap Fund - Direct - Growth', Decimal('0.48'), Decimal('87.0'), Decimal('15.0'), {'pharma_health': Decimal('25'), 'energy': Decimal('25')}, None, False),
        ('700009', 'BadDay Large Cap Fund - Direct - Growth', Decimal('0.52'), Decimal('84.0'), Decimal('15.2'), {'banks_financials': Decimal('20'), 'pharma_health': Decimal('20')}, Decimal('1.0'), True),
        ('700010', 'OneReason Large Cap Fund - Direct - Growth', Decimal('1.35'), Decimal('72.0'), Decimal('15.4'), {'pharma_health': Decimal('20'), 'energy': Decimal('20')}, Decimal('1.0'), False),
    ]
    for code, name, ter, score, ret3y, secs, ex_load, bad_day in large_configs:
        specs.append(FundSpec(
            code=code, name=name, sebi_category='Equity Scheme - Large Cap Fund',
            cat_key='large_cap', cat_raw='Large Cap Fund', plan=SchemePlanType.DIRECT,
            is_active=True, is_index=False, eligibility='ok', aum=Decimal('85000'),
            history_days=1500, ter=ter, ter_period=date(2026, 12, 1),
            score=score, score_held=False, volatility=Decimal('13.0'), ret_3y=ret3y,
            holds_shares=True, sector_weights=secs, exit_load_pct=ex_load, bad_day_drop=bad_day,
        ))

    # 3. Four Mid Cap + Four Small Cap funds
    mid_small = [
        ('700011', 'Peak Mid Cap Fund - Direct - Growth', 'Equity Scheme - Mid Cap Fund', 'mid_cap', 'Mid Cap Fund', Decimal('0.55'), Decimal('89.0'), Decimal('19.0'), {'it_tech': Decimal('25'), 'pharma_health': Decimal('20')}),
        ('700012', 'Crest Mid Cap Fund - Direct - Growth', 'Equity Scheme - Mid Cap Fund', 'mid_cap', 'Mid Cap Fund', Decimal('0.60'), Decimal('86.0'), Decimal('18.5'), {'banks_financials': Decimal('25'), 'energy': Decimal('20')}),
        ('700013', 'Ridge Mid Cap Fund - Direct - Growth', 'Equity Scheme - Mid Cap Fund', 'mid_cap', 'Mid Cap Fund', Decimal('0.65'), Decimal('82.0'), Decimal('18.0'), {'pharma_health': Decimal('30'), 'energy': Decimal('15')}),
        ('700014', 'Laggard Mid Cap Fund - Direct - Growth', 'Equity Scheme - Mid Cap Fund', 'mid_cap', 'Mid Cap Fund', Decimal('1.45'), Decimal('65.0'), Decimal('11.0'), {'it_tech': Decimal('20'), 'banks_financials': Decimal('20')}),
        ('700015', 'Spark Small Cap Fund - Direct - Growth', 'Equity Scheme - Small Cap Fund', 'small_cap', 'Small Cap Fund', Decimal('0.62'), Decimal('88.5'), Decimal('21.0'), {'pharma_health': Decimal('25'), 'energy': Decimal('25')}),
        ('700016', 'Ember Small Cap Fund - Direct - Growth', 'Equity Scheme - Small Cap Fund', 'small_cap', 'Small Cap Fund', Decimal('0.68'), Decimal('83.0'), Decimal('20.0'), {'banks_financials': Decimal('20'), 'it_tech': Decimal('20')}),
        ('700017', 'Flint Small Cap Fund - Direct - Growth', 'Equity Scheme - Small Cap Fund', 'small_cap', 'Small Cap Fund', Decimal('0.70'), Decimal('80.0'), Decimal('19.5'), {'energy': Decimal('30'), 'pharma_health': Decimal('15')}),
        ('700018', 'Drift Small Cap Fund - Direct - Growth', 'Equity Scheme - Small Cap Fund', 'small_cap', 'Small Cap Fund', Decimal('1.60'), Decimal('64.0'), Decimal('12.0'), {'it_tech': Decimal('25'), 'banks_financials': Decimal('25')}),
    ]
    for code, name, cat, ckey, craw, ter, score, ret3y, secs in mid_small:
        specs.append(FundSpec(
            code=code, name=name, sebi_category=cat, cat_key=ckey, cat_raw=craw,
            plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
            aum=Decimal('75000'), history_days=1500, ter=ter, ter_period=date(2026, 12, 1),
            score=score, score_held=False, volatility=Decimal('16.0'), ret_3y=ret3y,
            holds_shares=True, sector_weights=secs, exit_load_pct=Decimal('1.0'),
        ))

    # 4. Eight Debt funds (no shares, unscored)
    debt_configs = [
        ('700019', 'Calm Short Duration Fund - Direct - Growth', 'Debt Scheme - Short Duration Fund', 'short_duration', 'Short Duration Fund', Decimal('0.25'), Decimal('120000'), Decimal('2.1')),
        ('700020', 'Steady Liquid Fund - Direct - Growth', 'Debt Scheme - Liquid Fund', 'liquid', 'Liquid Fund', Decimal('0.18'), Decimal('150000'), Decimal('0.8')),
        ('700021', 'Anchor Corporate Bond Fund - Direct - Growth', 'Debt Scheme - Corporate Bond Fund', 'corporate_bond', 'Corporate Bond Fund', Decimal('0.30'), Decimal('110000'), Decimal('2.4')),
        ('700022', 'Harbor Banking Debt Fund - Direct - Growth', 'Debt Scheme - Banking and PSU Fund', 'banking_psu', 'Banking and PSU Fund', Decimal('0.32'), Decimal('95000'), Decimal('2.5')),
        ('700023', 'Shield Low Duration Fund - Direct - Growth', 'Debt Scheme - Low Duration Fund', 'low_duration', 'Low Duration Fund', Decimal('0.35'), Decimal('85000'), Decimal('1.6')),
        ('700024', 'Quiet Money Market Fund - Direct - Growth', 'Debt Scheme - Money Market Fund', 'money_market', 'Money Market Fund', Decimal('0.22'), Decimal('130000'), Decimal('1.1')),
        ('700025', 'Pillar Gilt Fund - Direct - Growth', 'Debt Scheme - Gilt Fund', 'gilt', 'Gilt Fund', Decimal('0.45'), Decimal('70000'), Decimal('3.8')),
        ('700026', 'Plain Ultra Short Fund - Direct - Growth', 'Debt Scheme - Ultra Short Duration Fund', 'ultra_short', 'Ultra Short Duration Fund', Decimal('0.40'), Decimal('80000'), Decimal('1.3')),
    ]
    for code, name, cat, ckey, craw, ter, aum, vol in debt_configs:
        specs.append(FundSpec(
            code=code, name=name, sebi_category=cat, cat_key=ckey, cat_raw=craw,
            plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
            aum=aum, history_days=1500, ter=ter, ter_period=date(2026, 12, 1),
            score=None, score_held=False, volatility=vol, ret_3y=Decimal('7.2'),
            holds_shares=False, sector_weights={}, exit_load_pct=None,
        ))

    # 5. Four Index funds (holds shares, unscored)
    for idx, (code, name, ter, aum) in enumerate([
        ('700027', 'Index Fifty Fund - Direct - Growth', Decimal('0.15'), Decimal('140000')),
        ('700028', 'Index Next Fifty Fund - Direct - Growth', Decimal('0.25'), Decimal('95000')),
        ('700029', 'Index Midcap Fund - Direct - Growth', Decimal('0.30'), Decimal('70000')),
        ('700030', 'Index Total Market Fund - Direct - Growth', Decimal('0.35'), Decimal('65000')),
    ]):
        specs.append(FundSpec(
            code=code, name=name, sebi_category='Other Schemes - Index Funds',
            cat_key='index_funds', cat_raw='Index Funds', plan=SchemePlanType.DIRECT,
            is_active=True, is_index=True, eligibility='ok', aum=aum, history_days=1500,
            ter=ter, ter_period=date(2026, 12, 1), score=None, score_held=False,
            volatility=Decimal('13.5'), ret_3y=Decimal('15.0'),
            holds_shares=True, sector_weights={'banks_financials': Decimal('30'), 'it_tech': Decimal('15')},
            exit_load_pct=None,
        ))

    # 6. Two equity funds without a score
    for code, name in [
        ('700031', 'Unscored Flexi One - Direct - Growth'),
        ('700032', 'Unscored Large Two - Direct - Growth'),
    ]:
        specs.append(FundSpec(
            code=code, name=name, sebi_category='Equity Scheme - Flexi Cap Fund',
            cat_key='flexi_cap', cat_raw='Flexi Cap Fund', plan=SchemePlanType.DIRECT,
            is_active=True, is_index=False, eligibility='ok', aum=Decimal('80000'),
            history_days=1500, ter=Decimal('0.45'), ter_period=date(2026, 12, 1),
            score=None, score_held=False, volatility=Decimal('14.0'), ret_3y=Decimal('15.0'),
            holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
        ))

    # 7. One fund with its score ON HOLD (very high published score so broken check would pick it first)
    specs.append(FundSpec(
        code='700033', name='Held Score Top Fund - Direct - Growth',
        sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
        plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
        aum=Decimal('95000'), history_days=1500, ter=Decimal('0.30'), ter_period=date(2026, 12, 1),
        score=Decimal('97.0'), score_held=True, volatility=Decimal('12.0'), ret_3y=Decimal('17.0'),
        holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=Decimal('1.0'),
    ))

    # 8. Two funds with NO cost data (one missing TER, one stale TER)
    specs.append(FundSpec(
        code='700034', name='NoCost Equity Top Fund - Direct - Growth',
        sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
        plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
        aum=Decimal('95000'), history_days=1500, ter=None, ter_period=None,
        score=Decimal('96.0'), score_held=False, volatility=Decimal('12.0'), ret_3y=Decimal('17.0'),
        holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
    ))
    specs.append(FundSpec(
        code='700035', name='StaleCost Debt Fund - Direct - Growth',
        sebi_category='Debt Scheme - Short Duration Fund', cat_key='short_duration', cat_raw='Short Duration Fund',
        plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
        aum=Decimal('160000'), history_days=1500, ter=Decimal('0.10'), ter_period=date(2026, 8, 1),
        score=None, score_held=False, volatility=Decimal('1.0'), ret_3y=Decimal('7.5'),
        holds_shares=False, sector_weights={}, exit_load_pct=None,
    ))

    # 9. Five ineligible funds (closed, regular, young, small AUM, side-pocket)
    specs.extend([
        FundSpec(
            code='700036', name='Closed Top Fund - Direct - Growth',
            sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
            plan=SchemePlanType.DIRECT, is_active=False, is_index=False, eligibility='closed',
            aum=Decimal('95000'), history_days=1500, ter=Decimal('0.30'), ter_period=date(2026, 12, 1),
            score=Decimal('98.0'), score_held=False, volatility=Decimal('12.0'), ret_3y=Decimal('16.0'),
            holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
        ),
        FundSpec(
            code='700037', name='Regular Plan Top Fund - Regular - Growth',
            sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
            plan=SchemePlanType.REGULAR, is_active=True, is_index=False, eligibility='ok',
            aum=Decimal('95000'), history_days=1500, ter=Decimal('1.10'), ter_period=date(2026, 12, 1),
            score=Decimal('98.0'), score_held=False, volatility=Decimal('12.0'), ret_3y=Decimal('16.0'),
            holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
        ),
        FundSpec(
            code='700038', name='Young Top Fund - Direct - Growth',
            sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
            plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
            aum=Decimal('95000'), history_days=400, ter=Decimal('0.30'), ter_period=date(2026, 12, 1),
            score=Decimal('98.0'), score_held=False, volatility=Decimal('12.0'), ret_3y=Decimal('16.0'),
            holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
        ),
        FundSpec(
            code='700039', name='Small AUM Top Fund - Direct - Growth',
            sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
            plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='ok',
            aum=Decimal('12000'), history_days=1500, ter=Decimal('0.30'), ter_period=date(2026, 12, 1),
            score=Decimal('98.0'), score_held=False, volatility=Decimal('12.0'), ret_3y=Decimal('16.0'),
            holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
        ),
        FundSpec(
            code='700040', name='Segregated Top Fund - Direct - Growth',
            sebi_category='Equity Scheme - Flexi Cap Fund', cat_key='flexi_cap', cat_raw='Flexi Cap Fund',
            plan=SchemePlanType.DIRECT, is_active=True, is_index=False, eligibility='side_pocket',
            aum=Decimal('95000'), history_days=1500, ter=Decimal('0.30'), ter_period=date(2026, 12, 1),
            score=Decimal('98.0'), score_held=False, volatility=Decimal('12.0'), ret_3y=Decimal('16.0'),
            holds_shares=True, sector_weights={'energy': Decimal('20')}, exit_load_pct=None,
        ),
    ])
    assert len(specs) == 40
    return specs


def build_universe(db) -> Universe:
    now = datetime.now(timezone.utc)
    specs = _universe_specs()

    # Seed stocks for sector weights
    stocks = [
        StockMaster(isin='INE009A01021', name='Infosys Ltd', sector='Information Technology', as_of_date=date(2026, 11, 30), source='test'),
        StockMaster(isin='INE040A01034', name='HDFC Bank Ltd', sector='Financial Services', as_of_date=date(2026, 11, 30), source='test'),
        StockMaster(isin='INE059A01026', name='Cipla Ltd', sector='Healthcare', as_of_date=date(2026, 11, 30), source='test'),
        StockMaster(isin='INE002A01018', name='Reliance Industries Ltd', sector='Energy', as_of_date=date(2026, 11, 30), source='test'),
    ]
    db.add_all(stocks)
    db.flush()
    sector_isin = {
        'it_tech': ('INE009A01021', 'Infosys Ltd'),
        'banks_financials': ('INE040A01034', 'HDFC Bank Ltd'),
        'pharma_health': ('INE059A01026', 'Cipla Ltd'),
        'energy': ('INE002A01018', 'Reliance Industries Ltd'),
    }

    by_code: dict[str, tuple[FundSpec, Scheme]] = {}
    by_id: dict[UUID, FundSpec] = {}
    unknown_cost_ids: set[UUID] = set()
    on_hold_ids: set[UUID] = set()
    ineligible_ids: set[UUID] = set()
    share_fund_ids: set[UUID] = set()

    for spec in specs:
        scheme = Scheme(
            amfi_code=spec.code,
            name=spec.name,
            amc_name='Test AMC',
            sebi_category=spec.sebi_category,
            plan_type=spec.plan,
            option_kind='growth',
            is_active=spec.is_active,
        )
        db.add(scheme)
        db.flush()

        db.add(ExploreFundMetrics(
            scheme_id=scheme.id,
            name=spec.name,
            amc_name='Test AMC',
            category_key=spec.cat_key,
            category_raw=spec.cat_raw,
            plan_type=spec.plan.value,
            option_kind='growth',
            is_live=True,
            is_index_fund=spec.is_index,
            eligibility=spec.eligibility,
            aum=spec.aum,
            history_days=spec.history_days,
            first_nav_date=date(2022, 1, 1) if spec.history_days >= 1095 else date(2025, 6, 1),
            ter=spec.ter,
            ter_period=spec.ter_period,
            volatility_3y=spec.volatility,
            ret_3y=spec.ret_3y,
            equity_pct=Decimal('95') if spec.holds_shares else Decimal('0'),
            source_nav_date=TODAY,
            computed_at=now,
            formula_version='v1',
        ))

        if spec.ter is not None and spec.ter_period is not None:
            db.add(SchemeTer(scheme_id=scheme.id, reference_period=spec.ter_period, ter_value=spec.ter))

        if spec.score is not None:
            pub_date = date(2026, 11, 30) if spec.score_held else TODAY
            db.add(FundScoreV2(
                scheme_id=scheme.id,
                as_of=pub_date,
                amfi_code=spec.code,
                plan_type=spec.plan.value.upper(),
                sebi_category=spec.sebi_category,
                tier='FULL',
                score=spec.score,
                band='Top',
                status='PUBLISHED',
                methodology_version='v2',
            ))
            if spec.score_held:
                db.add(FundScoreV2(
                    scheme_id=scheme.id,
                    as_of=TODAY,
                    amfi_code=spec.code,
                    plan_type=spec.plan.value.upper(),
                    sebi_category=spec.sebi_category,
                    tier='FULL',
                    score=None,
                    band=None,
                    status='HELD',
                    methodology_version='v2',
                ))

        # 3Y NAV history for peer returns & holdings valuation.
        # Healthy peers use 2023-12-22 NAV=64 -> ~15.9% annualised to TODAY=100; target funds keep 100.
        nav_2023_12_22 = (
            Decimal('64')
            if spec.code in (
                '700001', '700002', '700003', '700004',
                '700007', '700008',
                '700011', '700012', '700013',
                '700015', '700016', '700017',
            )
            else Decimal('100')
        )
        db.add_all([
            NavHistory(scheme_id=scheme.id, date=date(2023, 1, 1), nav=Decimal('100')),
            NavHistory(scheme_id=scheme.id, date=date(2023, 12, 22), nav=nav_2023_12_22),
            NavHistory(scheme_id=scheme.id, date=date(2024, 1, 1), nav=Decimal('100')),
            NavHistory(scheme_id=scheme.id, date=date(2025, 1, 1), nav=Decimal('100')),
            NavHistory(scheme_id=scheme.id, date=date(2026, 6, 1), nav=Decimal('100')),
            NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal('100')),
        ])
        if spec.bad_day_drop:
            db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 30), nav=Decimal('112')))

        # Disclosure batch (fresh, 2026-11-30)
        batch = DisclosureBatch(
            scheme_id=scheme.id, as_of_date=date(2026, 11, 30), amc_name='Test AMC', status=DisclosureBatchStatus.WRITTEN,
        )
        db.add(batch)
        db.flush()
        if spec.holds_shares and spec.sector_weights:
            for s_key, pct in spec.sector_weights.items():
                isin, iname = sector_isin[s_key]
                db.add(SchemeHolding(
                    batch_id=batch.id, isin=isin, instrument_name=iname,
                    asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=pct, market_value=Decimal('1'),
                ))
        else:
            db.add(SchemeHolding(
                batch_id=batch.id, isin='INE000D01001', instrument_name='AAA Corp Bond',
                asset_type=AssetType.DEBT_CORP, pct_to_nav=Decimal('100'), market_value=Decimal('1'),
            ))

        if spec.exit_load_pct is not None:
            db.add(SchemeFacts(
                scheme_id=scheme.id,
                exit_load=[{'pct': str(spec.exit_load_pct), 'days_max': 9999}],
                extraction_status='extracted',
            ))

        by_code[spec.code] = (spec, scheme)
        by_id[scheme.id] = spec
        if spec.ter is None or spec.ter_period is None or spec.ter_period < date(2026, 11, 1):
            unknown_cost_ids.add(scheme.id)
        if spec.score_held:
            on_hold_ids.add(scheme.id)
        if not spec.is_active or spec.plan != SchemePlanType.DIRECT or spec.history_days < 1095 or spec.aum < Decimal('50000') or spec.eligibility != 'ok':
            ineligible_ids.add(scheme.id)
        if spec.holds_shares:
            share_fund_ids.add(scheme.id)

    db.add(AppSetting(
        key='explore.score_visible',
        value=True,
        effective_from=date(2020, 1, 1),
        approved_by='tester',
    ))
    db.flush()
    clear_settings_cache()

    return Universe(
        specs=specs,
        by_code=by_code,
        by_id=by_id,
        unknown_cost_ids=unknown_cost_ids,
        on_hold_ids=on_hold_ids,
        ineligible_ids=ineligible_ids,
        share_fund_ids=share_fund_ids,
        stop_candidate_codes=['700005', '700006', '700014', '700018'],
        bad_day_code='700009',
        one_reason_code='700010',
        healthy_codes=['700001', '700002', '700003', '700004', '700007', '700008'],
    )


@dataclass
class FamilySpec:
    idx: int
    phone: str
    language: str
    switch_on: bool
    has_spouse: bool
    has_child: bool
    holdings: list[tuple[str, UUID, Decimal, date]]  # ('adult'|'spouse'|'child', scheme_id, amount, buy_date)
    limits: list[tuple[str, str, str | None, Decimal]]  # (raw_text, kind, name_or_sector_key, pct)
    goals: list[tuple[str, str, date, bool, str]]  # ('account'|'adult'|'child', name, target_date, included, kind)
    loans: list[tuple[str, Decimal, Decimal]]  # (name, rate_pct, outstanding)
    buy_amount: Decimal
    stop_target: UUID | None
    stop_expected: bool | None  # True=must stop, False=must not stop, None=either (e.g. switch off)
    child_only_fund: UUID | None = None
    include_tax_profile: bool = True


_LIMIT_TEMPLATES = [
    ('not more than 20% in one fund', 'fund', None, Decimal('20')),
    ('Keep each fund under 25%', 'fund', None, Decimal('25')),
    ('किसी एक फंड में 20% से ज़्यादा नहीं', 'fund', None, Decimal('20')),
    ('kisi ek fund me 20% se zyada nahi', 'fund', None, Decimal('20')),
    ('IT 15% se zyada nahi', 'sector', 'it_tech', Decimal('15')),
    ('IT सेक्टर में 15% से ज़्यादा नहीं', 'sector', 'it_tech', Decimal('15')),
    ('no more than 25% in banking', 'sector', 'banks_financials', Decimal('25')),
    ('no more than 25% in Alpha Flexi Cap Fund', 'fund', 'Alpha Flexi Cap', Decimal('25')),
]


def generate_100_families(rng: random.Random, universe: Universe) -> list[FamilySpec]:
    families: list[FamilySpec] = []
    for i in range(100):
        phone = f'+91910000{i:04d}'
        lang = rng.choice(['en', 'hi'])
        switch_on = i >= 10  # 90 on, 10 off
        has_spouse = (i % 3 == 0)
        has_child = (i % 4 == 0)
        include_tax_profile = (i % 7 != 0)

        holdings: list[tuple[str, UUID, Decimal, date]] = []
        limits: list[tuple[str, str, str | None, Decimal]] = []
        goals: list[tuple[str, str, date, bool, str]] = []
        loans: list[tuple[str, Decimal, Decimal]] = []

        buy_amount = rng.choice([Decimal('5000'), Decimal('10000'), Decimal('20000')])
        stop_target: UUID | None = None
        stop_expected: bool | None = None
        child_only_fund: UUID | None = None

        # Choose holdings & stop target
        if i % 3 == 0:
            # ~34 families with a clear 2-reason stop candidate (lagging + high cost)
            s_code = rng.choice(universe.stop_candidate_codes)
            s_id = universe.by_code[s_code][1].id
            holdings.append(('adult', s_id, Decimal('60000'), date(2023, 1, 1)))
            stop_target = s_id
            stop_expected = True if switch_on else False
        elif i % 5 == 0:
            # Bad-day-only fund: must NOT trigger stop
            s_id = universe.by_code[universe.bad_day_code][1].id
            holdings.append(('adult', s_id, Decimal('50000'), date(2026, 6, 1)))
            stop_target = s_id
            stop_expected = False
        elif i % 5 == 1:
            # One-reason-only fund (high cost, >= 3y, but good return): must NOT trigger stop
            s_id = universe.by_code[universe.one_reason_code][1].id
            holdings.append(('adult', s_id, Decimal('50000'), date(2025, 1, 1)))
            stop_target = s_id
            stop_expected = False
        else:
            h_code = rng.choice(universe.healthy_codes)
            s_id = universe.by_code[h_code][1].id
            holdings.append(('adult', s_id, Decimal('40000'), date(2024, 1, 1)))
            if has_spouse:
                h2_code = rng.choice(universe.healthy_codes)
                holdings.append(('spouse', universe.by_code[h2_code][1].id, Decimal('30000'), date(2024, 1, 1)))

        # Child holdings: large amount in IT-heavy fund or separate fund
        if has_child:
            c_code = '700001' if holdings[0][1] != universe.by_code['700001'][1].id else '700011'
            child_only_fund = universe.by_code[c_code][1].id
            holdings.append(('child', child_only_fund, Decimal('500000'), date(2024, 1, 1)))
            # Also in half of child cases, child holds the same fund as adult to verify child money isn't added
            if i % 8 == 0:
                holdings.append(('child', holdings[0][1], Decimal('300000'), date(2024, 1, 1)))

        # Own limits (about 60% of families; skip on bad_day/one_reason families so stop_expected=False stays clean)
        if i % 5 not in (0, 1, 4):
            lim = rng.choice(_LIMIT_TEMPLATES)
            limits.append(lim)
            if i % 6 == 0:
                limits.append(_LIMIT_TEMPLATES[4])  # combine fund + IT sector limit

        # Goals: near (< 2y), far (> 3y), past (skip near goal on bad_day/one_reason families)
        goal_roll = i % 10
        if goal_roll in (1, 2) and i % 5 not in (0, 1):
            # Near goal within 2 years (no share funds allowed!)
            g_owner = 'account' if goal_roll == 1 else 'adult'
            goals.append((g_owner, 'Car Purchase', date(2027, 8, 1), True, 'car'))
        elif goal_roll == 3:
            # Past goal (does NOT block share funds)
            goals.append(('account', 'Past Trip', date(2025, 5, 1), True, 'trip'))
        elif goal_roll == 4:
            # Far goal (does NOT block share funds)
            goals.append(('account', 'Retirement', date(2035, 1, 1), True, 'retirement'))
        elif goal_roll == 5 and has_child:
            # Child's own goal (excluded when child excluded)
            goals.append(('child', 'School', date(2027, 6, 1), True, 'college'))

        # Loans: some > 9%, some <= 9%
        if i % 4 == 1:
            loans.append(('Home Loan High', Decimal('9.8'), Decimal('1200000')))
        elif i % 4 == 2:
            loans.append(('Home Loan Low', Decimal('8.5'), Decimal('1000000')))

        families.append(FamilySpec(
            idx=i,
            phone=phone,
            language=lang,
            switch_on=switch_on,
            has_spouse=has_spouse,
            has_child=has_child,
            holdings=holdings,
            limits=limits,
            goals=goals,
            loans=loans,
            buy_amount=buy_amount,
            stop_target=stop_target,
            stop_expected=stop_expected,
            child_only_fund=child_only_fund,
            include_tax_profile=include_tax_profile,
        ))
    return families


def enable_suggestions_for_users(db, allowed_user_ids: list[UUID]) -> None:
    db.add(FeatureFlag(
        key='mira_suggestions',
        environment=settings.environment,
        on=False,
        allow_list=[str(uid) for uid in allowed_user_ids],
        approved_by='tester',
    ))
    db.flush()
    clear_settings_cache()


def materialize_family(
    db,
    spec: FamilySpec,
) -> tuple[User, list[UUID], list[UUID], UUID | None]:
    now = datetime.now(timezone.utc)
    user = User(phone_number=spec.phone, created_at=now)
    db.add(user)
    db.flush()

    adult = HouseholdMember(
        user_id=user.id, name=f'Adult_{spec.idx}', relationship=Relationship.SELF, created_at=now,
    )
    db.add(adult)
    db.flush()
    if spec.include_tax_profile:
        db.add(MemberTaxProfile(
            member_id=adult.id, regime='new', slab_rate=Decimal('0.30'),
            income_band='up_to_50l', residency='resident',
        ))

    members_by_role: dict[str, HouseholdMember] = {'adult': adult}
    adult_ids = [adult.id]
    all_ids = [adult.id]
    child_id: UUID | None = None

    if spec.has_spouse:
        spouse = HouseholdMember(
            user_id=user.id, name=f'Spouse_{spec.idx}', relationship=Relationship.SPOUSE, created_at=now,
        )
        db.add(spouse)
        db.flush()
        if spec.include_tax_profile:
            db.add(MemberTaxProfile(
                member_id=spouse.id, regime='new', slab_rate=Decimal('0.30'),
                income_band='up_to_50l', residency='resident',
            ))
        members_by_role['spouse'] = spouse
        adult_ids.append(spouse.id)
        all_ids.append(spouse.id)

    if spec.has_child:
        child = HouseholdMember(
            user_id=user.id, name=f'Child_{spec.idx}', relationship=Relationship.CHILD, created_at=now,
        )
        db.add(child)
        db.flush()
        members_by_role['child'] = child
        all_ids.append(child.id)
        child_id = child.id

    # Imports per member that has holdings
    imports_by_role: dict[str, Import] = {}
    for role, _, _, _ in spec.holdings:
        if role not in imports_by_role:
            imp = Import(household_member_id=members_by_role[role].id, status=ImportStatus.CONFIRMED, uploaded_at=now)
            db.add(imp)
            db.flush()
            imports_by_role[role] = imp

    for h_idx, (role, scheme_id, amount, buy_date) in enumerate(spec.holdings):
        m = members_by_role[role]
        folio = Folio(
            household_member_id=m.id,
            scheme_id=scheme_id,
            folio_number=f'F{spec.idx}_{h_idx}',
            plan_type=PlanType.DIRECT,
        )
        db.add(folio)
        db.flush()
        units = (amount / Decimal('100')).quantize(Decimal('0.001'))
        db.add(Transaction(
            folio_id=folio.id,
            import_id=imports_by_role[role].id,
            type=TransactionType.PURCHASE,
            date=buy_date,
            amount=amount,
            units=units,
            nav=Decimal('100'),
        ))

    for raw_text, _, _, _ in spec.limits:
        db.add(MiraMemory(
            user_id=user.id,
            kind='limit',
            text_encrypted=encrypt_bytes(raw_text.encode('utf-8')),
            confirmed_at=now,
        ))

    for g_owner, g_name, g_date, g_inc, g_kind in spec.goals:
        mid = None if g_owner == 'account' else members_by_role[g_owner].id
        db.add(MiraGoalProfile(
            user_id=user.id,
            member_id=mid,
            goal=g_kind,
            name=g_name,
            amount=Decimal('500000'),
            target_date=g_date,
            movable=True,
            included=g_inc,
        ))

    for l_name, rate_pct, outstanding in spec.loans:
        asset = Asset(
            user_id=user.id, asset_class='real_estate', subtype='flat', name=l_name,
            status='active', acquired_on_precision='year', cost_basis_kind='purchase',
            entry_precision='exact', source='manual',
        )
        db.add(asset)
        db.flush()
        db.add(AssetOwner(asset_id=asset.id, household_member_id=adult.id, share_pct=Decimal('100')))
        loan = AssetLiability(
            asset_id=asset.id, borrower_share_pct=Decimal('100'), rate_pct=rate_pct,
            kind='home_loan', original_amount=outstanding,
        )
        db.add(loan)
        db.flush()
        db.add(LiabilityBalance(
            liability_id=loan.id, as_on=date(2026, 12, 1), outstanding=outstanding, source='manual',
        ))

    db.flush()
    return user, adult_ids, all_ids, child_id


# ---------------------------------------------------------------------------
# 50 OCR screen cases for check_pictures.py
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ExpectedRow:
    fund: str
    value: Decimal | None
    is_total: bool
    expect_unsure: bool


@dataclass(frozen=True)
class ScreenSpec:
    idx: int
    lines: list[dict]
    expected_rows: list[ExpectedRow]
    sensitive_tokens: list[str]
    has_profit_col: bool
    has_invested_col: bool


_FUND_NAMES = [
    ('Alpha Flexi Cap Fund', 'Direct Plan Growth'),
    ('Beta Mid Cap Fund', 'Direct Growth'),
    ('Gamma Short Term Debt', 'Direct Plan'),
    ('Delta Large Cap Fund', 'Regular Growth'),
    ('Epsilon Liquid Fund', 'Direct Growth'),
    ('Zeta Small Cap Fund', 'Direct Plan Growth'),
]

_DEVA = str.maketrans('0123456789', '०१२३४५६७८९')


def _fmt_indian_commas(n: int) -> str:
    s = str(n)
    if len(s) <= 3:
        return s
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.append(rest)
    return ','.join(reversed(parts)) + ',' + last3


def _format_value(rng: random.Random, val: Decimal, style: str) -> str:
    if style == 'lakh':
        lakhs = (val / Decimal('100000')).normalize()
        return f'₹{lakhs} L'
    if style == 'hindi_lakh':
        lakhs = (val / Decimal('100000')).normalize()
        return f'{str(lakhs).translate(_DEVA)} लाख'
    if style == 'indian_comma':
        int_part = int(val)
        frac = f'{val:.2f}'.split('.')[1]
        return f'{_fmt_indian_commas(int_part)}.{frac}'
    if style == 'hindi_digits':
        int_part = int(val)
        return ('₹' + _fmt_indian_commas(int_part)).translate(_DEVA)
    if style == 'bad_comma':
        # Malformed comma placement (e.g. 1,0000) -> must be marked unsure
        return '1,0000'
    return f'₹{int(val)}'


def generate_50_screens(rng: random.Random) -> list[ScreenSpec]:
    screens: list[ScreenSpec] = []
    for idx in range(50):
        two_pics = (idx % 5 == 4)
        n_pics = 2 if two_pics else 1
        col_mode = idx % 4  # 0: 1-col (fund+val), 1: 2-col (fund+units+val), 2: 3-col (fund+inv+pnl+val), 3: no-value-col (fund+inv+pnl)
        hindi_head = (idx % 2 == 1)
        wrap_names = (idx % 3 == 0)
        include_total = (idx % 3 == 1 and col_mode != 3)
        make_bad_digit = (idx % 6 == 2)
        make_bad_comma = (idx % 6 == 3 and col_mode != 3)

        lines: list[dict] = []
        expected_rows: list[ExpectedRow] = []
        sensitive_tokens: list[str] = []

        # Sensitive PII lines (PAN, phone, account, card) at top/bottom on some screens
        if idx % 4 == 0:
            pan = f'ABCDE{1000 + idx}K'
            sensitive_tokens.append(pan)
            lines.append({'picture': 0, 'text': f'PAN {pan}', 'x': 10, 'y': 2, 'w': 140, 'h': 14, 'sure': True})
        if idx % 4 == 1:
            acct = f'1234567890{idx:02d}'
            sensitive_tokens.append(acct)
            lines.append({'picture': 0, 'text': f'Account {acct}', 'x': 10, 'y': 2, 'w': 180, 'h': 14, 'sure': True})
        if idx % 4 == 2:
            card = f'4111 2222 3333 {4400 + idx}'
            sensitive_tokens.append(card)
            lines.append({'picture': 0, 'text': card, 'x': 10, 'y': 2, 'w': 180, 'h': 14, 'sure': True})
        if idx % 4 == 3:
            phone = f'98765432{idx:02d}'
            sensitive_tokens.append(phone)
            lines.append({'picture': 0, 'text': f'Phone {phone}', 'x': 10, 'y': 2, 'w': 160, 'h': 14, 'sure': True})

        for pic in range(n_pics):
            y_cursor = 30
            # Headers
            if col_mode == 0:
                h_fund = 'स्कीम' if hindi_head else 'Fund'
                h_val = 'वर्तमान मूल्य' if hindi_head else 'Current Value'
                lines.append({'picture': pic, 'text': h_fund, 'x': 10, 'y': y_cursor, 'w': 120, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_val, 'x': 240, 'y': y_cursor, 'w': 110, 'h': 16, 'sure': True})
            elif col_mode == 1:
                h_fund = 'फंड' if hindi_head else 'Scheme Name'
                h_units = 'यूनिट्स' if hindi_head else 'Units'
                h_val = 'वर्तमान मूल्य' if hindi_head else 'Current Value'
                lines.append({'picture': pic, 'text': h_fund, 'x': 10, 'y': y_cursor, 'w': 120, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_units, 'x': 200, 'y': y_cursor, 'w': 80, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_val, 'x': 330, 'y': y_cursor, 'w': 110, 'h': 16, 'sure': True})
            elif col_mode == 2:
                h_fund = 'स्कीम' if hindi_head else 'Fund'
                h_inv = 'निवेश' if hindi_head else 'Invested'
                h_pnl = 'लाभ' if hindi_head else 'Profit'
                h_val = 'वर्तमान मूल्य' if hindi_head else 'Current Value'
                lines.append({'picture': pic, 'text': h_fund, 'x': 10, 'y': y_cursor, 'w': 120, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_inv, 'x': 200, 'y': y_cursor, 'w': 80, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_pnl, 'x': 320, 'y': y_cursor, 'w': 80, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_val, 'x': 440, 'y': y_cursor, 'w': 110, 'h': 16, 'sure': True})
            else:
                h_fund = 'फंड' if hindi_head else 'Fund'
                h_inv = 'निवेश' if hindi_head else 'Invested'
                h_pnl = 'लाभ' if hindi_head else 'Profit'
                lines.append({'picture': pic, 'text': h_fund, 'x': 10, 'y': y_cursor, 'w': 120, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_inv, 'x': 200, 'y': y_cursor, 'w': 80, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': h_pnl, 'x': 320, 'y': y_cursor, 'w': 80, 'h': 16, 'sure': True})

            y_cursor += 35
            n_items = 2 if two_pics else rng.choice([2, 3])
            pic_total = Decimal('0.00')

            for row_i in range(n_items):
                part1, part2 = _FUND_NAMES[(idx + pic * 3 + row_i) % len(_FUND_NAMES)]
                full_name = f'{part1} {part2}' if wrap_names else part1

                val = Decimal(rng.choice([120000, 250000, 45000, 85500, 120000]))
                if row_i == 0 and idx % 2 == 0:
                    val = Decimal('120000.50')
                style = rng.choice(['lakh', 'hindi_lakh', 'indian_comma', 'hindi_digits', 'plain'])
                if val == Decimal('120000.50'):
                    style = 'indian_comma'
                elif style in ('lakh', 'hindi_lakh'):
                    val = Decimal(rng.choice([120000, 250000, 300000]))

                cell_sure = not (make_bad_digit and row_i == 0 and pic == 0)
                if make_bad_comma and row_i == 0 and pic == 0:
                    style = 'bad_comma'
                    val_dec = Decimal('10000.00')
                    row_unsure = True
                elif col_mode == 3:
                    val_dec = None
                    row_unsure = True
                else:
                    val_dec = val.quantize(Decimal('0.01'))
                    row_unsure = not cell_sure

                if val_dec is not None:
                    pic_total += val_dec

                # Slight pixel jitter (within y_tol)
                jy = rng.choice([-2, 0, 2, 3])
                jx = rng.choice([-3, 0, 3])

                lines.append({'picture': pic, 'text': part1, 'x': 10 + jx, 'y': y_cursor + jy, 'w': 140, 'h': 16, 'sure': True})

                if col_mode == 0:
                    lines.append({'picture': pic, 'text': _format_value(rng, val, style), 'x': 240 + jx, 'y': y_cursor, 'w': 110, 'h': 16, 'sure': cell_sure})
                elif col_mode == 1:
                    lines.append({'picture': pic, 'text': '125.500', 'x': 200 + jx, 'y': y_cursor + 1, 'w': 80, 'h': 16, 'sure': True})
                    lines.append({'picture': pic, 'text': _format_value(rng, val, style), 'x': 330 + jx, 'y': y_cursor - 1, 'w': 110, 'h': 16, 'sure': cell_sure})
                elif col_mode == 2:
                    inv_val = Decimal('80000')
                    pnl_val = Decimal('12345')
                    lines.append({'picture': pic, 'text': _format_value(rng, inv_val, 'plain'), 'x': 200 + jx, 'y': y_cursor + 1, 'w': 80, 'h': 16, 'sure': True})
                    lines.append({'picture': pic, 'text': _format_value(rng, pnl_val, 'plain'), 'x': 320 + jx, 'y': y_cursor - 1, 'w': 80, 'h': 16, 'sure': True})
                    lines.append({'picture': pic, 'text': _format_value(rng, val, style), 'x': 440 + jx, 'y': y_cursor + 2, 'w': 110, 'h': 16, 'sure': cell_sure})
                else:
                    lines.append({'picture': pic, 'text': '80000', 'x': 200 + jx, 'y': y_cursor, 'w': 80, 'h': 16, 'sure': True})
                    lines.append({'picture': pic, 'text': '12345', 'x': 320 + jx, 'y': y_cursor + 1, 'w': 80, 'h': 16, 'sure': True})

                if wrap_names:
                    y_cursor += 24
                    lines.append({'picture': pic, 'text': part2, 'x': 10, 'y': y_cursor, 'w': 130, 'h': 16, 'sure': True})

                expected_rows.append(ExpectedRow(
                    fund=full_name,
                    value=val_dec,
                    is_total=False,
                    expect_unsure=row_unsure,
                ))
                y_cursor += 35

            if include_total and pic == 0 and not two_pics:
                total_label = 'कुल' if hindi_head else 'Total'
                tot_x = {0: 240, 1: 330, 2: 440}[col_mode]
                lines.append({'picture': pic, 'text': total_label, 'x': 10, 'y': y_cursor, 'w': 100, 'h': 16, 'sure': True})
                lines.append({'picture': pic, 'text': f'{pic_total:.2f}', 'x': tot_x, 'y': y_cursor, 'w': 110, 'h': 16, 'sure': True})
                expected_rows.append(ExpectedRow(
                    fund=total_label,
                    value=pic_total,
                    is_total=True,
                    expect_unsure=False,
                ))

        screens.append(ScreenSpec(
            idx=idx,
            lines=lines,
            expected_rows=expected_rows,
            sensitive_tokens=sensitive_tokens,
            has_profit_col=(col_mode in (2, 3)),
            has_invested_col=(col_mode in (2, 3)),
        ))
    return screens
