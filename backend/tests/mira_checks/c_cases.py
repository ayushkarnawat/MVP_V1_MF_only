"""Made-up family fixture for Run 6c (agreement between Mira skills and page services)."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.models.assets import (
    Asset,
    AssetCashFlow,
    AssetLiability,
    AssetOwner,
    AssetValuation,
    GoldDetail,
    LiabilityBalance,
    PropertyDetail,
)
from app.models.enums import (
    AssetType,
    BenchmarkIndex,
    BenchmarkReturnType,
    DisclosureBatchStatus,
    ImportStatus,
    PlanType,
    Relationship,
    SchemePlanType,
    SchemeSource,
    SourceCasType,
    TransactionType,
)
from app.models.folio import Folio
from app.models.imports import Import
from app.models.metals import MetalRate, SgbSeries
from app.models.reference import (
    BenchmarkIndexHistory,
    DisclosureBatch,
    ExploreFundMetrics,
    NavHistory,
    Scheme,
    SchemeAaum,
    SchemeFacts,
    SchemeFundManager,
    SchemeHolding,
    SchemeTer,
    StockMaster,
)
from app.models.tax import MemberTaxProfile, TaxRuleRow, TaxRuleStatus
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.skills.base import SkillContext
from app.services.settings import clear_settings_cache

TODAY = date(2026, 12, 29)
NOW = datetime(2026, 12, 29, 9, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class FamilyFixture:
    ctx: SkillContext
    user: User
    adults: tuple[HouseholdMember, ...]
    child: HouseholdMember
    schemes: dict[str, Scheme]
    stocks: tuple[StockMaster, ...]
    gold_assets: tuple[Asset, ...]
    property_asset: Asset


def _add_nav_series(db, scheme: Scheme, prices: dict[date, Decimal]) -> None:
    db.add_all([NavHistory(scheme_id=scheme.id, date=on, nav=nav) for on, nav in prices.items()])


def build_family(db) -> FamilyFixture:
    """Build one made-up family with 4 people (1 child), 9 funds, SIPs, dividend, switch, reversal, gold and property."""
    user = User(phone_number='+919000000601', created_at=NOW)
    db.add(user)
    db.flush()

    asha = HouseholdMember(user_id=user.id, name='Asha Kulkarni', relationship=Relationship.SELF, is_head=True, created_at=NOW)
    vikram = HouseholdMember(user_id=user.id, name='Vikram Kulkarni', relationship=Relationship.SPOUSE, is_head=False, created_at=NOW)
    meera = HouseholdMember(user_id=user.id, name='Meera Kulkarni', relationship=Relationship.PARENT, is_head=False, created_at=NOW)
    kabir = HouseholdMember(user_id=user.id, name='Kabir Kulkarni', relationship=Relationship.CHILD, is_head=False, created_at=NOW)
    db.add_all([asha, vikram, meera, kabir])
    db.flush()

    for key in ('gold', 'real_estate'):
        db.add(FeatureFlag(key=key, environment=settings.environment, on=True, allow_list=[], approved_by='tester'))
    db.flush()
    clear_settings_cache()

    adults = (asha, vikram, meera)
    for member in adults:
        db.add(MemberTaxProfile(
            member_id=member.id,
            regime='new',
            slab_rate=Decimal('0.30'),
            income_band='up_to_50l',
            residency='resident',
        ))

    # Tax rules covering FY 2025-26 and FY 2026-27
    for tax_year, eff_from, eff_to in (
        ('2025-26', date(2025, 4, 1), date(2026, 3, 31)),
        ('2026-27', date(2026, 4, 1), None),
    ):
        db.add(TaxRuleRow(
            tax_class='equity_oriented', tax_year=tax_year, version_no=1, version_label='v1',
            effective_from=eff_from, effective_to=eff_to, long_term_after_months=12,
            stcg_rate=Decimal('0.20'), ltcg_rate=Decimal('0.125'), exemption_amount=Decimal('125000'),
            surcharge_cap=Decimal('0.15'), cess=Decimal('0.04'), stt_rate=Decimal('0.00001'), stamp_duty_rate=Decimal('0.00005'),
            elss_lock_in_years=3, status=TaxRuleStatus.ACTIVE,
        ))
        db.add(TaxRuleRow(
            tax_class='specified', tax_year=tax_year, version_no=1, version_label='v1',
            effective_from=eff_from, effective_to=eff_to, long_term_after_months=None,
            stcg_rate=None, ltcg_rate=None, exemption_amount=None,
            surcharge_cap=Decimal('0.15'), cess=Decimal('0.04'), stt_rate=Decimal('0'), stamp_duty_rate=Decimal('0.00005'),
            status=TaxRuleStatus.ACTIVE,
        ))
        db.add(TaxRuleRow(
            tax_class='income', tax_year=tax_year, version_no=1, version_label='v1',
            effective_from=eff_from, effective_to=eff_to,
            slab_choices={'new': ['0', '0.05', '0.10', '0.15', '0.20', '0.25', '0.30']},
            surcharge_bands={'up_to_50l': ['0', '0']},
            status=TaxRuleStatus.ACTIVE,
        ))

    # Nine funds of different kinds
    specs = [
        ('elss', 'SYN601', 'INF000SYN601', 'Invented ELSS Tax Saver', 'growth', 'Invented ELSS Tax Saver Direct Growth',
         'Invented AMC Alpha', 'Equity Scheme - ELSS', SchemePlanType.DIRECT, 'equity_oriented', 'elss', Decimal('0.65')),
        ('debt', 'SYN602', 'INF000SYN602', 'Invented Short Term Debt', 'growth', 'Invented Short Term Debt Direct Growth',
         'Invented AMC Alpha', 'Debt Scheme - Short Duration Fund', SchemePlanType.DIRECT, 'specified', 'short_duration', Decimal('0.45')),
        ('sold_out', 'SYN603', 'INF000SYN603', 'Invented Sold Out Flexi', 'growth', 'Invented Sold Out Flexi Direct Growth',
         'Invented AMC Beta', 'Equity Scheme - Flexi Cap Fund', SchemePlanType.DIRECT, 'equity_oriented', 'flexi_cap', Decimal('0.70')),
        ('regular_plan', 'SYN604', 'INF000SYN604', 'Invented Core Equity', 'growth', 'Invented Core Equity Regular Growth',
         'Invented AMC Beta', 'Equity Scheme - Large Cap Fund', SchemePlanType.REGULAR, 'equity_oriented', 'large_cap', Decimal('1.85')),
        ('direct_plan', 'SYN605', 'INF000SYN605', 'Invented Core Equity', 'growth', 'Invented Core Equity Direct Growth',
         'Invented AMC Beta', 'Equity Scheme - Large Cap Fund', SchemePlanType.DIRECT, 'equity_oriented', 'large_cap', Decimal('0.75')),
        ('sip_active', 'SYN606', 'INF000SYN606', 'Invented Bluechip', 'growth', 'Invented Bluechip Direct Growth',
         'Invented AMC Gamma', 'Equity Scheme - Large Cap Fund', SchemePlanType.DIRECT, 'equity_oriented', 'large_cap', Decimal('0.80')),
        ('dividend_fund', 'SYN607', 'INF000SYN607', 'Invented Dividend Yield', 'idcw_payout', 'Invented Dividend Yield Direct IDCW',
         'Invented AMC Gamma', 'Equity Scheme - Dividend Yield Fund', SchemePlanType.DIRECT, 'equity_oriented', 'dividend_yield', Decimal('0.90')),
        ('switch_target', 'SYN608', 'INF000SYN608', 'Invented Midcap', 'growth', 'Invented Midcap Direct Growth',
         'Invented AMC Delta', 'Equity Scheme - Mid Cap Fund', SchemePlanType.DIRECT, 'equity_oriented', 'mid_cap', Decimal('0.85')),
        ('gold_etf', 'SYN609', 'INF000SYN609', 'Invented Gold ETF', 'growth', 'Invented Gold ETF Direct Growth',
         'Invented AMC Delta', 'Other Scheme - Gold ETF', SchemePlanType.DIRECT, 'gold', 'gold_etf', Decimal('0.50')),
    ]

    schemes: dict[str, Scheme] = {}
    ter_period = date(2026, 11, 30)
    for key, code, isin, base, opt, name, amc, cat, ptype, tclass, cat_key, ter in specs:
        scheme = Scheme(
            amfi_code=code, isin=isin, base_name=base, option_kind=opt, search_key=name.lower(),
            name=name, amc_name=amc, sebi_category=cat, plan_type=ptype, is_active=True,
            source=SchemeSource.AMFI, tax_class=tclass,
        )
        db.add(scheme)
        db.flush()
        schemes[key] = scheme
        db.add(SchemeTer(scheme_id=scheme.id, reference_period=ter_period, ter_value=ter))
        db.add(SchemeAaum(scheme_id=scheme.id, reference_period=ter_period, aaum_value=Decimal('50000.00')))
        db.add(SchemeFacts(
            scheme_id=scheme.id,
            launch_date=date(2018, 1, 15),
            exit_load=[{'pct': '1', 'days_max': 365}, {'pct': '0', 'days_max': None}],
            extraction_status='extracted',
        ))

    # Multi-year NAV history so 1D, 1W, 1M, 3M, 6M, 1Y, 3Y, 5Y and transaction dates all have prices
    nav_dates = (
        date(2021, 12, 28),
        date(2023, 12, 28),
        date(2024, 6, 10),
        date(2025, 1, 15),
        date(2025, 5, 10),
        date(2025, 12, 29),
        date(2026, 1, 5),
        date(2026, 6, 15),
        date(2026, 6, 29),
        date(2026, 8, 5),
        date(2026, 9, 5),
        date(2026, 9, 29),
        date(2026, 10, 5),
        date(2026, 11, 5),
        date(2026, 11, 20),
        date(2026, 11, 29),
        date(2026, 12, 5),
        date(2026, 12, 10),
        date(2026, 12, 22),
        date(2026, 12, 27),
        date(2026, 12, 28),
        date(2026, 12, 29),
    )
    base_navs = {
        'elss': Decimal('100.00'),
        'debt': Decimal('50.00'),
        'sold_out': Decimal('80.00'),
        'regular_plan': Decimal('120.00'),
        'direct_plan': Decimal('130.00'),
        'sip_active': Decimal('90.00'),
        'dividend_fund': Decimal('60.00'),
        'switch_target': Decimal('110.00'),
        'gold_etf': Decimal('70.00'),
    }
    for idx_s, (key, scheme) in enumerate(schemes.items()):
        start_nav = base_navs[key]
        prices = {}
        for idx_d, on in enumerate(nav_dates):
            # Distinct steady growth + slight day-to-day movement on Dec 28 -> Dec 29
            step = Decimal(idx_d) * Decimal('1.25') + Decimal(idx_s) * Decimal('0.10')
            if on == date(2026, 12, 28):
                step -= Decimal('0.50')
            prices[on] = (start_nav + step).quantize(Decimal('0.01'))
        _add_nav_series(db, scheme, prices)

    # Benchmark index history for portfolio.benchmark_gap
    for b_idx, bench in enumerate(BenchmarkIndex):
        base_b = Decimal('10000') + Decimal(b_idx) * Decimal('500')
        for idx_d, on in enumerate(nav_dates):
            db.add(BenchmarkIndexHistory(
                index_name=bench.value,
                date=on,
                return_type=BenchmarkReturnType.TRI,
                value=base_b + Decimal(idx_d) * Decimal('120'),
            ))

    # Stocks & Disclosures for overlap and explore
    stocks = (
        StockMaster(isin='INE601000001', name='Invented Bank Ltd', sector='Financial Services', as_of_date=TODAY, source='synthetic'),
        StockMaster(isin='INE601000002', name='Invented Tech Ltd', sector='Information Technology', as_of_date=TODAY, source='synthetic'),
        StockMaster(isin='INE601000003', name='Invented Pharma Ltd', sector='Healthcare', as_of_date=TODAY, source='synthetic'),
        StockMaster(isin='INE601000004', name='Invented Motors Ltd', sector='Automobile', as_of_date=TODAY, source='synthetic'),
    )
    db.add_all(stocks)
    db.flush()

    equity_disclosure_keys = ('elss', 'regular_plan', 'direct_plan', 'sip_active', 'switch_target', 'dividend_fund')
    for key in equity_disclosure_keys:
        scheme = schemes[key]
        # Older disclosure for fund.changes
        old_batch = DisclosureBatch(
            scheme_id=scheme.id, as_of_date=date(2026, 10, 31),
            amc_name=scheme.amc_name, status=DisclosureBatchStatus.WRITTEN,
        )
        new_batch = DisclosureBatch(
            scheme_id=scheme.id, as_of_date=date(2026, 11, 30),
            amc_name=scheme.amc_name, status=DisclosureBatchStatus.WRITTEN,
        )
        db.add_all([old_batch, new_batch])
        db.flush()
        db.add_all([
            SchemeHolding(batch_id=old_batch.id, instrument_name=stocks[0].name, isin=stocks[0].isin,
                          sector_raw='Financials', asset_type=AssetType.EQUITY_DOMESTIC,
                          market_value=Decimal('4000'), pct_to_nav=Decimal('40.000')),
            SchemeHolding(batch_id=old_batch.id, instrument_name=stocks[1].name, isin=stocks[1].isin,
                          sector_raw='IT', asset_type=AssetType.EQUITY_DOMESTIC,
                          market_value=Decimal('3500'), pct_to_nav=Decimal('35.000')),
            SchemeHolding(batch_id=new_batch.id, instrument_name=stocks[0].name, isin=stocks[0].isin,
                          sector_raw='Financials', asset_type=AssetType.EQUITY_DOMESTIC,
                          market_value=Decimal('3500'), pct_to_nav=Decimal('35.000')),
            SchemeHolding(batch_id=new_batch.id, instrument_name=stocks[1].name, isin=stocks[1].isin,
                          sector_raw='IT', asset_type=AssetType.EQUITY_DOMESTIC,
                          market_value=Decimal('3000'), pct_to_nav=Decimal('30.000')),
            SchemeHolding(batch_id=new_batch.id, instrument_name=stocks[2].name, isin=stocks[2].isin,
                          sector_raw='Healthcare', asset_type=AssetType.EQUITY_DOMESTIC,
                          market_value=Decimal('2000'), pct_to_nav=Decimal('20.000')),
            SchemeHolding(batch_id=new_batch.id, instrument_name=stocks[3].name, isin=stocks[3].isin,
                          sector_raw='Auto', asset_type=AssetType.EQUITY_DOMESTIC,
                          market_value=Decimal('1500'), pct_to_nav=Decimal('15.000')),
        ])
        db.add(SchemeFundManager(
            scheme_id=scheme.id, manager_name=f'Invented Manager {key}',
            sequence_order=0, managing_since=date(2026, 11, 15),
            reference_period=date(2026, 11, 30), match_method='EXACT',
        ))

    # Debt scheme disclosure
    debt_batch = DisclosureBatch(
        scheme_id=schemes['debt'].id, as_of_date=date(2026, 11, 30),
        amc_name=schemes['debt'].amc_name, status=DisclosureBatchStatus.WRITTEN,
    )
    db.add(debt_batch)
    db.flush()
    db.add(SchemeHolding(
        batch_id=debt_batch.id, instrument_name='Invented Sovereign Bond 2028', isin='IN0020260001',
        sector_raw='Sovereign', asset_type=AssetType.DEBT,
        market_value=Decimal('10000'), pct_to_nav=Decimal('100.000'),
    ))

    # ExploreFundMetrics for all 9 funds
    all_ids = [str(s.id) for s in schemes.values()]
    for idx_s, (key, scheme, isin, _, _, _, _, _, ptype, _, cat_key, ter) in enumerate(
        [(s[0], schemes[s[0]], s[2], s[3], s[4], s[5], s[6], s[7], s[8], s[9], s[10], s[11]) for s in specs]
    ):
        db.add(ExploreFundMetrics(
            scheme_id=scheme.id, name=scheme.name, base_name=scheme.base_name, amc_name=scheme.amc_name,
            category_key=cat_key, category_raw=scheme.sebi_category,
            plan_type='direct' if ptype == SchemePlanType.DIRECT else 'regular',
            option_kind=scheme.option_kind, isin=isin, amfi_code=scheme.amfi_code,
            search_key=scheme.search_key, is_live=True, eligibility='ok',
            nav=base_navs[key] + Decimal('20'), nav_date=TODAY, first_nav_date=date(2021, 12, 28),
            history_days=1826, ret_1y=Decimal('14.5') + Decimal(idx_s), ret_3y=Decimal('16.0') + Decimal(idx_s),
            ret_5y=Decimal('15.0') + Decimal(idx_s), ter=ter, ter_period=ter_period,
            aum=Decimal('50000.00'), aum_period=ter_period, volatility_3y=Decimal('11.50'),
            max_drawdown_3y=Decimal('8.25'), top10_weight=Decimal('65.00'),
            holdings_as_of=date(2026, 11, 30), stock_count=4 if key != 'debt' else 1,
            similar_ids=[sid for sid in all_ids if sid != str(scheme.id)][:2],
            computed_at=NOW, source_nav_date=TODAY, formula_version='synthetic',
        ))

    # Imports per member
    imports = {}
    for member in (asha, vikram, meera, kabir):
        imp = Import(
            household_member_id=member.id, status=ImportStatus.CONFIRMED,
            source_cas_type=SourceCasType.CAMS, uploaded_at=NOW, statement_to_date=TODAY,
        )
        db.add(imp)
        db.flush()
        imports[member.id] = imp

    def add_folio(member, key, folio_no, plan_type):
        f = Folio(
            household_member_id=member.id, scheme_id=schemes[key].id,
            folio_number=folio_no, plan_type=plan_type,
            last_seen_as_of=TODAY, last_seen_source='cams', last_seen_import_id=imports[member.id].id,
        )
        db.add(f)
        db.flush()
        return f

    # Asha's folios:
    # 1. ELSS: purchased 2024-06-10 (long-term) + 2026-01-05 (turning long-term within 30 days of 2026-12-29!)
    f_asha_elss = add_folio(asha, 'elss', 'SYN601-ASHA', PlanType.DIRECT)
    f_asha_elss.units_check, f_asha_elss.units_check_diff = 'differs', Decimal('1.500')    # one real gap for the folio health answer
    db.add_all([
        Transaction(folio_id=f_asha_elss.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE,
                    date=date(2024, 6, 10), amount=Decimal('10000.00'), units=Decimal('100.000'), nav=Decimal('100.00')),
        Transaction(folio_id=f_asha_elss.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE,
                    date=date(2026, 1, 5), amount=Decimal('10750.00'), units=Decimal('100.000'), nav=Decimal('107.50')),
    ])

    # 2. Sold-out fund (Asha): bought 2024-06-10, partial sale in FY 2025-26 (2025-05-10), remaining sold in FY 2026-27 (2026-06-15)
    f_asha_sold = add_folio(asha, 'sold_out', 'SYN603-ASHA', PlanType.DIRECT)
    db.add_all([
        Transaction(folio_id=f_asha_sold.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE,
                    date=date(2024, 6, 10), amount=Decimal('8250.00'), units=Decimal('100.000'), nav=Decimal('82.50')),
        Transaction(folio_id=f_asha_sold.id, import_id=imports[asha.id].id, type=TransactionType.REDEMPTION,
                    date=date(2025, 5, 10), amount=Decimal('4250.00'), units=Decimal('50.000'), nav=Decimal('85.00')),
        Transaction(folio_id=f_asha_sold.id, import_id=imports[asha.id].id, type=TransactionType.REDEMPTION,
                    date=date(2026, 6, 15), amount=Decimal('4437.50'), units=Decimal('50.000'), nav=Decimal('88.75')),
    ])

    # 3. Active SIP with a missed payment (Dec 2026) and a reversed payment (Oct 2026)
    f_asha_sip = add_folio(asha, 'sip_active', 'SYN606-ASHA', PlanType.DIRECT)
    db.add_all([
        Transaction(folio_id=f_asha_sip.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE_SIP,
                    date=date(2026, 8, 5), amount=Decimal('5000.00'), units=Decimal('50.000'), nav=Decimal('100.00')),
        Transaction(folio_id=f_asha_sip.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE_SIP,
                    date=date(2026, 9, 5), amount=Decimal('5000.00'), units=Decimal('49.000'), nav=Decimal('102.04')),
        Transaction(folio_id=f_asha_sip.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE_SIP,
                    date=date(2026, 10, 5), amount=Decimal('5000.00'), units=Decimal('48.000'), nav=Decimal('104.17')),
        Transaction(folio_id=f_asha_sip.id, import_id=imports[asha.id].id, type=TransactionType.REVERSAL,
                    date=date(2026, 10, 6), amount=Decimal('5000.00'), units=Decimal('48.000'), nav=Decimal('104.17')),
        Transaction(folio_id=f_asha_sip.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE_SIP,
                    date=date(2026, 11, 5), amount=Decimal('5000.00'), units=Decimal('47.000'), nav=Decimal('106.38')),
        # Dec 5 missed!
    ])

    # 4. Regular plan (Asha) + Switch out to switch_target
    f_asha_reg = add_folio(asha, 'regular_plan', 'SYN604-ASHA', PlanType.REGULAR)
    f_asha_sw = add_folio(asha, 'switch_target', 'SYN608-ASHA', PlanType.DIRECT)
    db.add_all([
        Transaction(folio_id=f_asha_reg.id, import_id=imports[asha.id].id, type=TransactionType.PURCHASE,
                    date=date(2025, 5, 10), amount=Decimal('12500.00'), units=Decimal('100.000'), nav=Decimal('125.00')),
        Transaction(folio_id=f_asha_reg.id, import_id=imports[asha.id].id, type=TransactionType.SWITCH_OUT,
                    date=date(2026, 12, 27), amount=Decimal('2900.00'), units=Decimal('20.000'), nav=Decimal('145.00')),
        Transaction(folio_id=f_asha_sw.id, import_id=imports[asha.id].id, type=TransactionType.SWITCH_IN,
                    date=date(2026, 12, 28), amount=Decimal('2900.00'), units=Decimal('21.481'), nav=Decimal('135.00')),
    ])

    # Vikram's folios:
    # 5. Direct plan with active SIP (Aug-Dec 2026, all paid)
    f_vik_dir = add_folio(vikram, 'direct_plan', 'SYN605-VIK', PlanType.DIRECT)
    for m in (8, 9, 10, 11, 12):
        db.add(Transaction(
            folio_id=f_vik_dir.id, import_id=imports[vikram.id].id, type=TransactionType.PURCHASE_SIP,
            date=date(2026, m, 5), amount=Decimal('3000.00'), units=Decimal('20.000'), nav=Decimal('150.00'),
        ))

    # 6. Debt fund (Vikram)
    f_vik_debt = add_folio(vikram, 'debt', 'SYN602-VIK', PlanType.DIRECT)
    db.add(Transaction(
        folio_id=f_vik_debt.id, import_id=imports[vikram.id].id, type=TransactionType.PURCHASE,
        date=date(2025, 12, 29), amount=Decimal('20000.00'), units=Decimal('400.000'), nav=Decimal('50.00'),
    ))

    # Meera's folios:
    # 7. Dividend fund with dividend payout in Nov and Dec 2026
    f_meera_div = add_folio(meera, 'dividend_fund', 'SYN607-MEERA', PlanType.DIRECT)
    db.add_all([
        Transaction(folio_id=f_meera_div.id, import_id=imports[meera.id].id, type=TransactionType.PURCHASE,
                    date=date(2025, 5, 10), amount=Decimal('15000.00'), units=Decimal('200.000'), nav=Decimal('75.00')),
        Transaction(folio_id=f_meera_div.id, import_id=imports[meera.id].id, type=TransactionType.DIVIDEND_PAYOUT,
                    date=date(2026, 11, 20), amount=Decimal('600.00'), units=Decimal('0.000'), nav=Decimal('0.00')),
        Transaction(folio_id=f_meera_div.id, import_id=imports[meera.id].id, type=TransactionType.DIVIDEND_PAYOUT,
                    date=date(2026, 12, 10), amount=Decimal('400.00'), units=Decimal('0.000'), nav=Decimal('0.00')),
    ])

    # 8. Stopped SIP (Meera on elss, Jan-Jun 2025)
    f_meera_elss = add_folio(meera, 'elss', 'SYN601-MEERA', PlanType.DIRECT)
    for m in (1, 2, 3, 4, 5, 6):
        db.add(Transaction(
            folio_id=f_meera_elss.id, import_id=imports[meera.id].id, type=TransactionType.PURCHASE_SIP,
            date=date(2025, m, 15), amount=Decimal('2000.00'), units=Decimal('18.000'), nav=Decimal('111.11'),
        ))

    # Kabir (CHILD): holds gold_etf — must NEVER appear in any adult/family figure
    f_kabir = add_folio(kabir, 'gold_etf', 'SYN609-KABIR', PlanType.DIRECT)
    db.add(Transaction(
        folio_id=f_kabir.id, import_id=imports[kabir.id].id, type=TransactionType.PURCHASE,
        date=date(2026, 6, 15), amount=Decimal('9999.00'), units=Decimal('100.000'), nav=Decimal('99.99'),
    ))

    # Gold in two forms (physical coin for Asha, SGB for Vikram)
    db.add(MetalRate(
        rate_date=TODAY, metal='gold', purity_code='24k', method='etf_nav_derived',
        price_per_g=Decimal('8000.0000'), inputs_count=1, spread_pct=Decimal('0'),
    ))
    sgb = SgbSeries(
        name='Invented SGB 2027-I', tranche_code='SYN-SGB-27', isin='IN0020190010',
        subscription_from=date(2019, 6, 1), subscription_to=date(2019, 6, 5),
        issue_date=date(2019, 6, 15), issue_price=Decimal('3200.00'), rate_pct=Decimal('2.50'),
        maturity_date=date(2027, 6, 15), first_premature_date=date(2024, 6, 15),
        interest_dates=['06-15', '12-15'], source_url='https://example.test/sgb',
    )
    db.add(sgb)
    db.flush()

    gold_physical = Asset(
        user_id=user.id, asset_class='gold', subtype='physical', name='Invented Gold Coin',
        status='active', acquired_on=date(2024, 1, 10), acquired_on_precision='day',
        cost_basis_kind='purchase', entry_precision='exact', source='manual',
    )
    gold_sgb = Asset(
        user_id=user.id, asset_class='gold', subtype='sgb', name='Invented SGB Holding',
        status='active', acquired_on=date(2019, 6, 15), acquired_on_precision='day',
        cost_basis_kind='purchase', entry_precision='exact', source='manual',
    )
    db.add_all([gold_physical, gold_sgb])
    db.flush()
    db.add_all([
        AssetOwner(asset_id=gold_physical.id, household_member_id=asha.id, share_pct=Decimal('100')),
        GoldDetail(asset_id=gold_physical.id, gold_type='physical', held_in='locker_home',
                   form='coin', purity_code='24k', gross_weight_g=Decimal('10.0000')),
        AssetCashFlow(asset_id=gold_physical.id, flow_date=date(2024, 1, 10), kind='purchase',
                      quantity=Decimal('10.0000'), amount=Decimal('62000.00'), source='manual'),
        AssetOwner(asset_id=gold_sgb.id, household_member_id=vikram.id, share_pct=Decimal('100')),
        GoldDetail(asset_id=gold_sgb.id, gold_type='sgb', sgb_series_id=sgb.id, held_in='demat'),
        AssetCashFlow(asset_id=gold_sgb.id, flow_date=date(2019, 6, 15), kind='purchase',
                      quantity=Decimal('5.0000'), amount=Decimal('16000.00'), source='manual'),
    ])

    # One property with a loan (60% Asha, 40% Vikram)
    prop = Asset(
        user_id=user.id, asset_class='real_estate', subtype='flat', name='Invented Flat',
        status='active', acquired_on=date(2022, 4, 1), acquired_on_precision='day',
        cost_basis_kind='purchase', entry_precision='exact', source='manual',
    )
    db.add(prop)
    db.flush()
    db.add_all([
        PropertyDetail(asset_id=prop.id, type='flat', occupancy='self_occupied', possession_status='ready', value_mode='fixed'),
        AssetOwner(asset_id=prop.id, household_member_id=asha.id, share_pct=Decimal('60')),
        AssetOwner(asset_id=prop.id, household_member_id=vikram.id, share_pct=Decimal('40')),
        AssetCashFlow(asset_id=prop.id, flow_date=date(2022, 4, 1), kind='purchase',
                      amount=Decimal('4000000.00'), source='manual'),
        AssetValuation(asset_id=prop.id, as_of=TODAY, value=Decimal('5000000.00'), source='self'),
    ])
    # A plot whose value nobody has entered: Mira must say it is missing, not count it as zero
    plot = Asset(
        user_id=user.id, asset_class='real_estate', subtype='plot', name='Invented Plot',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual',
    )
    db.add(plot)
    db.flush()
    db.add_all([
        PropertyDetail(asset_id=plot.id, type='plot', possession_status='ready', value_mode='fixed'),
        AssetOwner(asset_id=plot.id, household_member_id=asha.id, share_pct=Decimal('100')),
    ])
    loan = AssetLiability(
        asset_id=prop.id, kind='home_loan', borrower_share_pct=Decimal('100'),
        lender='Invented Bank', original_amount=Decimal('2000000.00'), start_date=date(2022, 4, 1),
    )
    db.add(loan)
    db.flush()
    db.add(LiabilityBalance(liability_id=loan.id, as_on=TODAY, outstanding=Decimal('1500000.00'), source='manual'))

    db.flush()
    ctx = SkillContext(db, user, [asha.id, vikram.id, meera.id, kabir.id], 'Family', TODAY, 'en')
    return FamilyFixture(
        ctx=ctx, user=user, adults=adults, child=kabir, schemes=schemes,
        stocks=stocks, gold_assets=(gold_physical, gold_sgb), property_asset=prop,
    )
