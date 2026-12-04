from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import AssetType, BenchmarkIndex, TransactionType
from app.services.dashboard.schemas import AllocationBucket, MemberStatus, XirrBasis, XirrCaution


class CoverageFund(BaseModel):
    scheme_id: UUID
    scheme_name: str


class LookthroughFundAge(CoverageFund):
    holdings_as_of: date
    cadence: str
    age_tag: Literal["older_than_60_days", "on_cycle"] | None


class FundContribution(LookthroughFundAge):
    fund_weight_pct: Decimal
    stock_weight_pct: Decimal


class LookthroughCoverage(BaseModel):
    covered_value_pct: Decimal
    not_published_yet: list[CoverageFund]
    not_available_from_amc: list[CoverageFund]
    missing_value_schemes: list[CoverageFund]
    funds: list[LookthroughFundAge]


class StockHoldingRow(BaseModel):
    isin: str | None
    instrument_name: str
    sector_raw: str | None
    asset_type: AssetType
    exposure_pct: Decimal
    exposure_value: Decimal
    contributing_funds: list[FundContribution]


class StockHoldingsSummary(BaseModel):
    rows: list[StockHoldingRow]
    nav_as_of: date | None
    holdings_as_of: date | None
    total_portfolio_value: Decimal
    coverage: LookthroughCoverage
    truncated: bool
    total_stock_count: int
    hide_headlines: bool
    excluded_share: Decimal
    non_equity_share: Decimal


class AggregateStockHoldingsResponse(BaseModel):
    members: list[MemberStatus]
    stock_holdings: StockHoldingsSummary


class CapAllocationBucket(BaseModel):
    key: Literal["LARGE", "MID", "SMALL", "OTHER"]
    value: Decimal
    percentage_total: Decimal
    percentage_equity: Decimal
    # Empty means a stored payload from before classified-equity percentages.
    percentage_classified: str = ""
    rows: list[StockHoldingRow]
    # rows is capped (CAP_ROWS_LIMIT, largest first); the value, percentages and this count cover every stock.
    row_count: int = 0


class CapAllocationOther(BaseModel):
    non_equity_value: Decimal
    unclassified_equity_value: Decimal
    non_equity_rows: list[StockHoldingRow]
    unclassified_equity_rows: list[StockHoldingRow]
    non_equity_count: int = 0
    unclassified_equity_count: int = 0


class CapAllocationSummary(BaseModel):
    unclassified_share_pct: str = ""
    buckets: list[CapAllocationBucket]
    other: CapAllocationOther
    total_portfolio_value: Decimal
    total_equity_value: Decimal
    nav_as_of: date | None
    holdings_as_of: date | None
    classification_as_of: date | None
    coverage: LookthroughCoverage
    hide_headlines: bool
    excluded_share: Decimal


class AggregateCapAllocationResponse(BaseModel):
    members: list[MemberStatus]
    cap_allocation: CapAllocationSummary


class AnalyticsAllocationSummary(BaseModel):
    by_category: list[AllocationBucket]
    by_amc: list[AllocationBucket]
    total_value: str


class AggregateAnalyticsAllocationResponse(BaseModel):
    members: list[MemberStatus]
    allocation: AnalyticsAllocationSummary


class FundTerRow(BaseModel):
    scheme_id: str
    scheme_name: str
    plan_type: str | None = None
    ter: str | None = None
    value: str
    cost_1y: str | None = None
    cost_3y: str | None = None
    cost_5y: str | None = None
    # Optional (MF-B ask C139): rupees a year a Direct holding saves against its own
    # Regular sibling, value x (Regular TER - Direct TER) / 100. None when not Direct,
    # no sibling or no TER on either side, or Direct is not cheaper.
    annual_ter_saving: str | None = None


class WeightedTerSummary(BaseModel):
    """PRD-04 FR-10 — weighted by the user's own holding value, not the
    fund's platform-wide AAUM (see amfi_aaum_client.py's docstring)."""

    weighted_ter: str | None
    covered_value: str
    total_value: str
    reference_period: date | None
    uncovered_schemes: list[str]
    cost_1y: str | None = None
    cost_3y: str | None = None
    cost_5y: str | None = None
    funds: list[FundTerRow] = Field(default_factory=list)


class DirectRegularTerComparison(BaseModel):
    """PRD-04 FR-11 — same weighting method as WeightedTerSummary, split
    by PlanType.DIRECT vs. PlanType.REGULAR."""

    direct: WeightedTerSummary
    regular: WeightedTerSummary


class AggregateWeightedTerResponse(BaseModel):
    members: list[MemberStatus]
    ter: WeightedTerSummary


class AggregateDirectRegularTerResponse(BaseModel):
    members: list[MemberStatus]
    ter: DirectRegularTerComparison


class IndexXirrRow(BaseModel):
    index: BenchmarkIndex
    xirr: str | None


class BenchmarkWindowRow(BaseModel):
    """Portfolio XIRR and each index's hypothetical XIRR over one window.

    A "1Y", "3Y" or "5Y" window does not start exactly one, three or five years before today: it starts at
    the month end that many years before the last completed month end, because the opening value comes
    from the month-end snapshots. "1Y" therefore spans 12 to 13 months (366 to 397 days; 389 days on
    24 Oct 2026, starting 30 Sep 2025). `start_date` is that real start and the page must show it. "SI"
    starts at the first transaction. A window is unavailable (`available` false, every rate null) when the
    household has no complete snapshot at its start, or when a CAS opening balance falls inside it
    (`unavailable_reason == "opening_balance_in_window"`)."""

    window: Literal["1Y", "3Y", "5Y", "SI"]
    available: bool
    start_date: date | None = Field(
        description="The real first day of the window (the month-end snapshot date), not today minus N years. "
        "1Y spans 12 to 13 months. Null when the window is unavailable."
    )
    portfolio_xirr: str | None
    indices: list[IndexXirrRow]
    unavailable_reason: Literal["opening_balance_in_window"] | None = Field(
        default=None,
        description="Why a window with enough history is still unavailable: a CAS opening balance (dated at "
        "its statement start, not when the money was invested) falls inside it, so the money in and the "
        "start value cannot be told apart. Null otherwise, including when there is simply not enough history.",
    )


class FundWindowXirr(BaseModel):
    window: Literal["1Y", "3Y", "5Y", "SI"]
    fund_xirr: str | None
    benchmark_xirr: str | None


class PortfolioBenchmarkSummary(BaseModel):
    """PRD-04 FR-8 — portfolio XIRR from the full transaction history,
    alongside XIRR for all 4 Nifty indices computed via the same
    cash-flow-timing method (see xirr.py, benchmark.py)."""

    portfolio_xirr: str | None
    benchmarks: list[IndexXirrRow]
    windows: list[BenchmarkWindowRow] = []


class AggregatePortfolioBenchmarkResponse(BaseModel):
    members: list[MemberStatus]
    benchmark: PortfolioBenchmarkSummary


class FundBenchmarkRow(BaseModel):
    """PRD-04 FR-9 — per-fund-appropriate benchmark, not the same index
    for every fund (e.g. a large-cap fund vs. Nifty 50, a midcap fund vs.
    Nifty Midcap 150)."""

    scheme_id: str
    scheme_name: str
    benchmark_index: str | None = None
    fund_xirr: str | None
    benchmark_xirr: str | None
    windows: list[FundWindowXirr] = []
    xirr_as_of: str | None = None
    xirr_basis: XirrBasis | None = None
    since_purchase_return: str | None = None
    xirr_caution: XirrCaution | None = None


class DeclaredFundWindowXirr(FundWindowXirr):
    start_date: date | None = None
    reason: str | None = None


class DeclaredFundBenchmarkRow(BaseModel):
    scheme_id: str
    scheme_name: str
    index_key: str | None
    source: Literal["factsheet", "closest", "category", "none"]
    declared_name: str | None = None
    note: str | None = None
    mapping_age_days: int | None = None
    windows: list[DeclaredFundWindowXirr] = Field(default_factory=list)


class FundVsBenchmarkSummary(BaseModel):
    declared_comparison: list[DeclaredFundBenchmarkRow] | None = None
    funds: list[FundBenchmarkRow]
    overall_portfolio_xirr: str | None
    overall_broad_market_xirr: str | None


class AggregateFundVsBenchmarkResponse(BaseModel):
    members: list[MemberStatus]
    comparison: FundVsBenchmarkSummary


class PeriodReturn(BaseModel):
    fund_return: str | None = None
    category_avg: str | None = None
    peers: int = 0
    # How `category_avg` was weighted: "fund_size" (weighted by average assets
    # under management; funds with no size on record are left out of it and
    # counted in `funds_without_size`), or "equal" (a plain mean, used only when
    # no fund in the pool has a size). None when there is no average, and on
    # payloads stored before weighting existed (those were plain means, so the
    # screen must not claim a weighting for them).
    weighting: Literal["fund_size", "equal"] | None = None
    funds_without_size: int = 0


class CategoryRankRow(BaseModel):
    """One held fund's returns against category-and-plan averages weighted by fund size."""

    scheme_id: str
    scheme_name: str
    sebi_category: str | None
    category_unavailable: bool
    insufficient_history: bool
    # Legacy blended average for desktop/print/phone views until the cleanup release.
    category_avg_return: str | None
    thin_category: bool
    periods: dict[str, PeriodReturn] = Field(default_factory=dict)
    plan_type: str | None = None
    # Same meaning as PeriodReturn.weighting / funds_without_size, for the legacy figure.
    category_avg_weighting: Literal["fund_size", "equal"] | None = None
    category_avg_funds_without_size: int = 0


class FundScoreRow(BaseModel):
    """PRD-04 FR-5/FR-7 — one fund's composite score plus the full
    breakdown (return_percentile, risk_percentile, consistency_hit_rate)
    so it's never displayed as a bare number or a single-word label. The
    six `*_return`/`*_deviation`/`consistency_*` fields below are the raw
    numbers behind those percentiles — computed in `scorer.py` regardless,
    now also threaded through for the card's "See the evidence" section
    instead of being discarded after the percentile conversion."""

    scheme_id: str
    scheme_name: str
    category_unavailable: bool
    insufficient_history: bool
    thin_category: bool
    risk_adjusted_tier: int | None
    cost_adjustment: str | None
    final_score: str | None
    return_percentile: str | None
    risk_percentile: str | None
    consistency_hit_rate: str | None
    scheme_return: str | None
    category_avg_return: str | None
    downside_deviation: str | None
    category_avg_downside_deviation: str | None
    consistency_hits: int | None
    consistency_total_windows: int | None


class PortfolioScoreSummary(BaseModel):
    """PRD-04 FR-6 — AUM-weighted (by the member's own holding value, same
    convention as FR-10's weighted TER) roll-up of held funds' final_score,
    computed on-read, never stored."""

    funds: list[FundScoreRow]
    weighted_score: str | None
    covered_value: str
    total_value: str
    uncovered_schemes: list[str]


class AggregatePortfolioScoreResponse(BaseModel):
    members: list[MemberStatus]
    score: PortfolioScoreSummary


class CategoryRankingSummary(BaseModel):
    funds: list[CategoryRankRow]


class AggregateCategoryRankingResponse(BaseModel):
    members: list[MemberStatus]
    ranking: CategoryRankingSummary


class AnalyticsSectionState(BaseModel):
    payload: dict | None
    computed_at: datetime | None
    failed_at: datetime | None


class AnalyticsScopeResponse(BaseModel):
    scope: str
    recomputing: bool
    sections: dict[str, AnalyticsSectionState]


class AnalyticsRetryResponse(BaseModel):
    dispatched: bool


class InvestmentWithdrawalEntry(BaseModel):
    transaction_id: str
    date: date
    type: TransactionType
    amount: str
    direction: str
    scheme_name: str
    household_member_id: str
    household_member_name: str
    # Optional ledger detail (MF-B ask C133); absent on payloads stored before it.
    units: str | None = None
    nav: str | None = None
    folio: str | None = None  # masked: "XXXX" + last four alphanumerics
    # Batch C 17c: the full folio number as first printed; absent on payloads stored before it (recompute fills it).
    folio_number: str | None = None
    # Fund link (IF-E BE1); absent on payloads stored before it, no recompute needed.
    scheme_id: str | None = None


class InvestmentWithdrawalBucket(BaseModel):
    period: str  # "YYYY-MM" for monthly buckets, "YYYY" for yearly
    invested: str
    withdrawn: str
    entries: list[InvestmentWithdrawalEntry]
    switched_in: str = "0.00"
    switched_out: str = "0.00"


class InvestmentWithdrawalSipSummary(BaseModel):
    active_count: int
    total_monthly_amount: str
    missed_count: int
    # Optional (MF-B ask C133): the SIP with the most missed instalments and the date
    # of the first one it missed; both None when nothing is missed.
    missed_sip_fund: str | None = None
    missed_sip_date: date | None = None


class InvestmentWithdrawalResult(BaseModel):
    total_invested: str
    total_withdrawn: str
    net_invested: str
    current_value: str
    absolute_gain: str
    monthly: list[InvestmentWithdrawalBucket]
    yearly: list[InvestmentWithdrawalBucket]
    sip_summary: InvestmentWithdrawalSipSummary
    # Value of units received as gifts minus units given away, at transfer
    # value. Not cash, so outside Invested/Withdrawn; absolute_gain excludes
    # it (decided 9 Oct). Non-zero drives the frontend's gift note.
    gifts_net: str = "0.00"
    total_switched_in: str = "0.00"
    total_switched_out: str = "0.00"
    switch_count: int = 0
    opening_holdings: str = "0.00"


class AggregateInvestmentWithdrawalResponse(BaseModel):
    members: list[MemberStatus]
    data: InvestmentWithdrawalResult


class PeriodRank(BaseModel):
    rank: int | None = None
    total: int = 0
    status: Literal["ranked", "not_enough_history", "not_ranked_index_fund"] = "not_enough_history"


class PerformanceRankingFund(BaseModel):
    scheme_id: str
    scheme_name: str
    sebi_category: str | None = None
    plan_type: str | None = None
    periods: dict[Literal["1Y", "3Y", "5Y"], PeriodRank] = Field(default_factory=dict)
    disclaimer_key: str | None = None
    ranked_as: str | None = None


class PerformanceRankingResult(BaseModel):
    funds: list[PerformanceRankingFund] = Field(default_factory=list)


class AggregatePerformanceRankingResponse(BaseModel):
    members: list[MemberStatus]
    ranking: PerformanceRankingResult


class ManagerFundRow(BaseModel):
    scheme_id: str
    scheme_name: str
    household_value: str
    sequence_order: int
    role: str | None = None  # this manager's role on this fund, as printed ("Assistant Fund Manager")


class ManagerGroup(BaseModel):
    main_source: Literal["marked", "assumed"] = "assumed"
    manager_name: str
    amc_name: str = ""
    percentage: str = "0.00"
    role: str | None
    total_household_value: str
    funds: list[ManagerFundRow]


class UnavailableScheme(BaseModel):
    scheme_id: str
    scheme_name: str
    amc_name: str


class FundManagerAllocationSummary(BaseModel):
    manager_groups: list[ManagerGroup]
    unavailable_schemes: list[UnavailableScheme]
    portfolio_value: str = "0.00"
    covered_value: str = "0.00"
    covered_percentage: str = "0.00"


class AggregateFundManagerAllocationResponse(BaseModel):
    members: list[MemberStatus]
    fund_manager: FundManagerAllocationSummary


class ScenarioSummaryRow(BaseModel):
    scenario_id: str
    name: str
    description: str = ""
    scenario_type: str
    start_date: str | None
    end_date: str | None
    is_ongoing: bool
    display_rank: int | None
    parent_scenario_id: str | None
    has_phases: bool
    had_redemption_freeze_schemes: list[str] | None
    quick_market_pct: str | None      # Nifty 50 TRI over the window (card 10)
    quick_equity_pct: str | None      # AUM-weighted equity funds
    quick_debt_pct: str | None        # AUM-weighted debt funds
    quick_weight_quarter: str | None  # the AUM quarter used as weights


class ScenarioPhaseResult(BaseModel):
    label: str
    order: int
    start_date: str
    end_date: str | None
    is_ongoing: bool
    pct: str | None


class ScenarioFundResult(BaseModel):
    scheme_id: str
    scheme_name: str
    pct: str | None
    is_proxied: bool
    proxy_basis: str | None
    is_frozen: bool
    basis: str | None = None
    basis_note: str | None = None
    basis_label: str | None = None


class ScenarioMemberFundResult(BaseModel):
    scheme_id: str
    scheme_name: str
    rupee_impact: str | None
    is_proxied: bool = False
    proxy_basis: str | None = None
    is_frozen: bool = False
    basis: str | None = None
    basis_note: str | None = None
    basis_label: str | None = None


class ScenarioMemberResult(BaseModel):
    household_member_id: str
    member_name: str
    rupee_impact: str
    pct: str | None                  # this member's own % (fix 6)
    funds: list[ScenarioMemberFundResult]


class ScenarioBenchmarkResult(BaseModel):
    name: str
    pct: str


class ScenarioHypotheticalAssumptionRow(BaseModel):
    asset_class: str
    assumed_pct_change: str
    assumption_note: str


class ScenarioAssetClassRow(BaseModel):
    bucket: str
    rupee_impact: str
    covered_value: str
    pct: str | None


class DebtScenarioRow(BaseModel):
    scheme_id: str
    name: str
    debt_type: str | None
    modified_duration: str | None
    value: str
    move_pct: str
    move_rupees: str
    basis: Literal["duration", "assumption_no_duration"]


class DebtScenarioTotal(BaseModel):
    value: str
    move_pct: str
    move_rupees: str


class CreditScenarioRow(BaseModel):
    label: Literal["AAA & sovereign", "AA", "A & below"]
    spread_pp: str
    move_rupees: str | None
    available: bool = True


class ScenarioResultRow(BaseModel):
    scenario: ScenarioSummaryRow
    portfolio_impact_pct: str | None   # Σ rupee impact ÷ covered_value (fix 6)
    rupee_impact: str | None
    covered_value: str | None          # absent when hypothetical assumptions are unset
    total_value: str | None
    no_data_funds: int | None
    benchmarks: list[ScenarioBenchmarkResult]
    phases: list[ScenarioPhaseResult]
    by_fund: list[ScenarioFundResult]
    by_member: list[ScenarioMemberResult]
    hypothetical_assumptions: list[ScenarioHypotheticalAssumptionRow]
    assumptions_not_set: bool
    by_asset_class: list[ScenarioAssetClassRow] = []
    funds_data_available: bool = True
    debt_rows: list[DebtScenarioRow] = []
    debt_total: DebtScenarioTotal | None = None
    rate_change_pp: str | None = None
    credit_rows: list[CreditScenarioRow] = []


class AssetAllocationClassFund(CoverageFund):
    value: Decimal
    percentage: Decimal  # percent of the asset class, not of the portfolio


class AssetAllocationClass(BaseModel):
    key: Literal["equity", "debt", "gold", "cash_like", "real_estate", "others", "arbitrage"]
    value: Decimal
    percentage: Decimal
    # Optional (MF-B ask C133, Asset Class drill): funds contributing to the class,
    # largest first; None on payloads stored before this field existed.
    funds: list[AssetAllocationClassFund] | None = None


class AssetAllocationOuter(BaseModel):
    key: Literal["LARGE", "MID", "SMALL", "OTHER"]
    value: Decimal
    percentage: Decimal


class AssetAllocationVariant(BaseModel):
    classes: list[AssetAllocationClass]
    equity_outer: list[AssetAllocationOuter]
    cap_allocation: CapAllocationSummary


class AllocationRowOut(BaseModel):
    key: str
    label: str
    percentage: Decimal


class DebtTypeRow(BaseModel):
    key: str
    label: str
    value: Decimal
    percentage: Decimal
    funds: list[AssetAllocationClassFund]


class DebtCoverage(BaseModel):
    funds_total: int
    funds_looked_through: int


class DebtMetricCoverage(BaseModel):
    funds_total: int = 0
    funds_with_metric: int = 0
    value_pct: Decimal = Decimal("0")


class DebtCreditFund(CoverageFund):
    debt_type: str
    value: Decimal
    percentage: Decimal


class DebtLookThrough(BaseModel):
    by_type: list[DebtTypeRow]
    by_rating: list[AllocationRowOut]
    by_maturity: list[AllocationRowOut] = Field(default_factory=list)
    credit_funds: list[DebtCreditFund] = Field(default_factory=list)
    weighted_ytm: Decimal | None = None
    weighted_modified_duration: Decimal | None = None
    ytm_coverage: DebtMetricCoverage = Field(default_factory=DebtMetricCoverage)
    duration_coverage: DebtMetricCoverage = Field(default_factory=DebtMetricCoverage)
    rate_shock_1pct: Decimal | None = None
    coverage: DebtCoverage


class AssetAllocationSummary(BaseModel):
    debt: DebtLookThrough | None = None
    as_disclosed: AssetAllocationVariant
    arbitrage_as_cash: AssetAllocationVariant
    total_portfolio_value: Decimal
    covered_value: Decimal
    nav_as_of: date | None
    holdings_as_of: date | None
    coverage: LookthroughCoverage
    hide_headlines: bool
    excluded_share: Decimal
    arbitrage_funds: list[CoverageFund]


class AggregateAssetAllocationResponse(BaseModel):
    members: list[MemberStatus]
    asset_allocation: AssetAllocationSummary


class OverlapBands(BaseModel):
    low: Decimal
    high: Decimal


class OverlapCommonStock(BaseModel):
    isin: str
    instrument_name: str
    weight_a: Decimal
    weight_b: Decimal


class OverlapResult(BaseModel):
    overlap_pct: Decimal
    common_stocks: list[OverlapCommonStock]
    common_total: int


class OverlapFund(CoverageFund):
    current_value: Decimal


class OverlapPair(OverlapResult):
    fund_a: OverlapFund
    fund_b: OverlapFund


class OverlapDriver(BaseModel):
    isin: str
    instrument_name: str
    contribution_pct: Decimal  # the smaller of the stock's two fund weights, percent of net assets
    share_of_pair_pct: Decimal  # contribution_pct as a percent of the pair's overlap_pct


class OverlapImpactPair(BaseModel):
    fund_a: OverlapFund
    fund_b: OverlapFund
    overlap_pct: Decimal
    drivers: list[OverlapDriver]


class ConcentrationPoint(BaseModel):
    stock_count: int
    exposure_pct: Decimal


class ExcludedFund(BaseModel):
    name: str
    reason: str


class OverlapSummary(BaseModel):
    equity_funds: list[OverlapFund] = Field(default_factory=list)
    excluded_funds: list[ExcludedFund] = Field(default_factory=list)
    by_category: dict[str, OverlapSummary] = Field(default_factory=dict)
    message: str | None = None
    matrix_funds: list[OverlapFund]
    matrix: list[OverlapPair]  # unordered pairs; diagonal omitted
    pairs_above_low: list[OverlapPair]
    # Optional (MF-C ask C139), None on payloads stored before they existed.
    # Stock-level impact: the largest common stocks behind each of the top pairs above low.
    impact_pairs: list[OverlapImpactPair] | None = None
    # Pairs at exactly the low band, which the strict pairs_above_low leaves out; an
    # inclusive view is pairs_above_low + this, re-sorted by overlap.
    pairs_at_low_boundary: list[OverlapPair] | None = None
    matrix_truncated: bool
    total_fund_count: int
    common_stock_limit: int
    bands: OverlapBands
    concentration: list[ConcentrationPoint]
    total_stock_count: int
    nav_as_of: date | None
    holdings_as_of: date | None
    total_portfolio_value: Decimal
    coverage: LookthroughCoverage
    hide_headlines: bool
    excluded_share: Decimal


class AggregateOverlapResponse(BaseModel):
    members: list[MemberStatus]
    overlap: OverlapSummary


class ValuationMissingHolding(BaseModel):
    isin: str | None
    instrument_name: str
    exposure_value: Decimal
    percentage_equity: Decimal
    reason: str


class ValuationValue(BaseModel):
    value: str | None = None
    source: Literal["factsheet", "computed", "none"] = "none"
    as_of: date
    basis: str = "not_stated"
    method: str = "not_stated"
    coverage_pct: str | None = None
    reason: str | None = None
    # A plain sentence, set only when the value is withheld; None whenever a value is shown.
    unavailable_reason: str | None = None


class ValuationFund(BaseModel):
    scheme_id: UUID
    scheme_name: str
    pe: ValuationValue
    pb: ValuationValue


class ValuationMetric(BaseModel):
    ratio: Decimal | None
    coverage_pct: Decimal
    enough_data: bool
    as_of_date: date | None
    missing: list[ValuationMissingHolding]
    overseas: list[ValuationMissingHolding] = Field(default_factory=list)
    fund_coverage_pct: Decimal = Decimal("0")
    reason: str | None = None
    # A plain sentence, set only when the ratio is withheld; None whenever a ratio is shown.
    unavailable_reason: str | None = None


class ValuationIndex(BaseModel):
    index_name: str
    pe_ratio: Decimal | None
    pb_ratio: Decimal | None
    pe_as_of: date | None
    pb_as_of: date | None
    pe_delta_pct: Decimal | None
    pb_delta_pct: Decimal | None


class ValuationSummary(BaseModel):
    funds: list[ValuationFund] = Field(default_factory=list)
    pe: ValuationMetric
    pb: ValuationMetric
    indices: list[ValuationIndex]
    total_equity_value: Decimal
    total_portfolio_value: Decimal
    nav_as_of: date | None
    holdings_as_of: date | None
    coverage: LookthroughCoverage
    hide_headlines: bool
    excluded_share: Decimal
    footnotes: list[str]


class AggregateValuationResponse(BaseModel):
    members: list[MemberStatus]
    valuation: ValuationSummary
