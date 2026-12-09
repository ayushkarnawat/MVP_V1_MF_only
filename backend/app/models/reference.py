"""Reference-data tables — no household/user FK, shared platform-wide.

Per Database-Schema-Unifolio.md Design Principle 1.
"""
import uuid
from datetime import date as date_, datetime, timezone
from decimal import Decimal

from sqlalchemy.dialects import postgresql
from sqlalchemy import Text, JSON, Date, UniqueConstraint, CheckConstraint, Boolean, Index, text, true, DateTime, ForeignKey, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import MarketCapBucket, AssetType, DisclosureBatchStatus, ArnStatus, BenchmarkReturnType, PlanNameVariant, SchemeSource, SchemePlanType, enum_column


class SectorMap(Base):
    __tablename__ = "sector_map"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    raw_sector: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    canonical_sector: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="unmapped", server_default="unmapped")


class Scheme(Base):
    __tablename__ = "schemes"
    __table_args__ = (
        Index("ix_schemes_amc_base", "amc_name", "base_name"),
        Index("ix_schemes_search_key", "search_key", postgresql_ops={"search_key": "text_pattern_ops"}),
        CheckConstraint("option_kind IN ('growth', 'idcw_payout', 'idcw_reinvest', 'bonus', 'other')",
                        name="ck_schemes_option_kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    amfi_code: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    isin: Mapped[str | None] = mapped_column(String, index=True)
    isin_reinvest: Mapped[str | None] = mapped_column(String, index=True)
    base_name: Mapped[str | None] = mapped_column(String)
    option_kind: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    family_key: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    search_key: Mapped[str | None] = mapped_column(String, nullable=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    amc_name: Mapped[str] = mapped_column(String, nullable=False)
    sebi_category: Mapped[str] = mapped_column(String, nullable=False)
    plan_name_variant: Mapped[PlanNameVariant | None] = mapped_column(enum_column(PlanNameVariant))
    plan_type: Mapped[SchemePlanType | None] = mapped_column(enum_column(SchemePlanType))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    source: Mapped[SchemeSource] = mapped_column(enum_column(SchemeSource), nullable=False,
                                               default=SchemeSource.AMFI, server_default="amfi")

    tax_class: Mapped[str | None] = mapped_column(String(32))
    tax_class_override: Mapped[str | None] = mapped_column(String(32))

    # SEBI scheme code of this fund's row in AMFI's TER feed (NSDLSchemeCode).
    # Set once by an exact name match ("exact_name") or by hand ("manual");
    # every later month's TER joins by it (decided 8 Oct).
    ter_scheme_code: Mapped[str | None] = mapped_column(String, index=True)
    ter_link_source: Mapped[str | None] = mapped_column(String)
    ter_linked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ExploreFundMetrics(Base):
    __tablename__ = "explore_fund_metrics"
    __table_args__ = (
        Index("ix_explore_fund_metrics_category_plan", "category_key", "plan_type",
              postgresql_where=text("is_live AND eligibility = 'ok'"),
              sqlite_where=text("is_live AND eligibility = 'ok'")),
        Index("ix_explore_fund_metrics_amc_plan", "amc_name", "plan_type"),
        Index("ix_explore_fund_metrics_search_key_trgm", "search_key",
              postgresql_using="gin", postgresql_ops={"search_key": "gin_trgm_ops"}).ddl_if(dialect="postgresql"),
        Index("ix_explore_fund_metrics_search_key_prefix", "search_key",
              postgresql_ops={"search_key": "text_pattern_ops"}).ddl_if(dialect="postgresql"),
    )

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    base_name: Mapped[str | None] = mapped_column(Text)
    amc_name: Mapped[str] = mapped_column(Text, nullable=False)
    category_key: Mapped[str | None] = mapped_column(Text)
    category_raw: Mapped[str | None] = mapped_column(Text)
    plan_type: Mapped[str | None] = mapped_column(Text)
    option_kind: Mapped[str | None] = mapped_column(Text)
    idcw_frequency: Mapped[str | None] = mapped_column(Text)
    isin: Mapped[str | None] = mapped_column(Text)
    isin_reinvest: Mapped[str | None] = mapped_column(Text)
    amfi_code: Mapped[str | None] = mapped_column(Text)
    search_key: Mapped[str | None] = mapped_column(Text)
    family_key: Mapped[str | None] = mapped_column(Text)
    is_live: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    is_index_fund: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    eligibility: Mapped[str] = mapped_column(Text, nullable=False)
    nav: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    nav_date: Mapped[date_ | None] = mapped_column(Date)
    first_nav_date: Mapped[date_ | None] = mapped_column(Date)
    history_days: Mapped[int | None] = mapped_column(Integer)
    nav_stale_days: Mapped[int | None] = mapped_column(Integer)
    ret_1d: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_1m: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_3m: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_6m: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_1y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_3y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_5y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ret_since_inception: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    anchor_1m: Mapped[date_ | None] = mapped_column(Date)
    anchor_3m: Mapped[date_ | None] = mapped_column(Date)
    anchor_6m: Mapped[date_ | None] = mapped_column(Date)
    anchor_1y: Mapped[date_ | None] = mapped_column(Date)
    anchor_3y: Mapped[date_ | None] = mapped_column(Date)
    anchor_5y: Mapped[date_ | None] = mapped_column(Date)
    anchor_since_inception: Mapped[date_ | None] = mapped_column(Date)
    volatility_3y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    max_drawdown_3y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    sharpe_3y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    beta_3y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    downside_dev: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    risk_window_start: Mapped[date_ | None] = mapped_column(Date)
    risk_window_end: Mapped[date_ | None] = mapped_column(Date)
    risk_points: Mapped[int | None] = mapped_column(Integer)
    risk_free_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    ter: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    ter_period: Mapped[date_ | None] = mapped_column(Date)
    ter_gap_bps: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    aum: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    aum_period: Mapped[date_ | None] = mapped_column(Date)
    # Copied from the latest published V2 row; no score writer in Explore.
    score: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    band: Mapped[str | None] = mapped_column(Text)
    return_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    consistency_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    downside_risk_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    risk_adjusted_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    upside_participation_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    valuation_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    cost_efficiency_percentile: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    flags: Mapped[list[str] | None] = mapped_column(JSON)
    score_as_of: Mapped[date_ | None] = mapped_column(Date)
    not_scored_reason: Mapped[str | None] = mapped_column(Text)
    cat_rank: Mapped[int | None] = mapped_column(Integer)
    cat_size: Mapped[int | None] = mapped_column(Integer)
    rank_1y: Mapped[int | None] = mapped_column(Integer)
    rank_3y: Mapped[int | None] = mapped_column(Integer)
    rank_5y: Mapped[int | None] = mapped_column(Integer)
    rank_1y_total: Mapped[int | None] = mapped_column(Integer)
    rank_3y_total: Mapped[int | None] = mapped_column(Integer)
    rank_5y_total: Mapped[int | None] = mapped_column(Integer)
    peer_flag: Mapped[str | None] = mapped_column(Text)
    manager_names: Mapped[list[str] | None] = mapped_column(JSON)
    manager_since: Mapped[date_ | None] = mapped_column(Date)
    manager_count: Mapped[int | None] = mapped_column(Integer)
    longest_tenure_years: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    manager_ref_period: Mapped[date_ | None] = mapped_column(Date)
    holdings_as_of: Mapped[date_ | None] = mapped_column(Date)
    stock_count: Mapped[int | None] = mapped_column(Integer)
    top10_weight: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    equity_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    large_cap_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    mid_cap_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    small_cap_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    pe: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    pb: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    pe_basis: Mapped[str | None] = mapped_column(Text)
    pb_basis: Mapped[str | None] = mapped_column(Text)
    missing_inputs: Mapped[list[str] | None] = mapped_column(JSON)
    benchmark_key: Mapped[str | None] = mapped_column(Text)
    similar_ids: Mapped[list[str] | None] = mapped_column(JSON)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_nav_date: Mapped[date_ | None] = mapped_column(Date)
    formula_version: Mapped[str] = mapped_column(Text, nullable=False)


class FundScoreV2(Base):
    __tablename__ = "fund_score_v2"
    __table_args__ = (
        CheckConstraint("status IN ('DRAFT', 'PUBLISHED', 'HELD')", name="ck_fund_score_v2_status"),
        CheckConstraint("tier IN ('FULL', 'PROVISIONAL')", name="ck_fund_score_v2_tier"),
    )

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    as_of: Mapped[date_] = mapped_column(Date, primary_key=True)
    amfi_code: Mapped[str] = mapped_column(String, nullable=False)
    plan_type: Mapped[str] = mapped_column(String, nullable=False)
    sebi_category: Mapped[str] = mapped_column(String, nullable=False)
    tier: Mapped[str] = mapped_column(Text, nullable=False)
    median: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    hit: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    capture: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    ir: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    sortino: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    relpe: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    ter: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    p_median: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    p_hit: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    p_capture: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    p_ir: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    p_sortino: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    s_pe: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    p_ter: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    score: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    band: Mapped[str | None] = mapped_column(Text)
    rank: Mapped[int | None] = mapped_column(Integer)
    peer_count: Mapped[int | None] = mapped_column(Integer)
    flags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list, server_default="[]")
    display_only: Mapped[dict[str, str | None]] = mapped_column(JSON, nullable=False, default=dict, server_default="{}")
    status: Mapped[str] = mapped_column(Text, nullable=False, default="DRAFT", server_default="DRAFT")
    held_reason: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    methodology_version: Mapped[str] = mapped_column(Text, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                                default=lambda: datetime.now(timezone.utc), server_default=text("CURRENT_TIMESTAMP"))


class SchemeFacts(Base):
    __tablename__ = "scheme_facts"

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    launch_date: Mapped[date_ | None] = mapped_column(Date)
    objective: Mapped[str | None] = mapped_column(Text)
    min_lumpsum: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    min_sip: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    lock_in_months: Mapped[int | None] = mapped_column(Integer)
    exit_load: Mapped[list[dict[str, str | int | None]] | None] = mapped_column(JSON)
    redemption_days: Mapped[int | None] = mapped_column(Integer)
    riskometer: Mapped[str | None] = mapped_column(Text)
    benchmark_name: Mapped[str | None] = mapped_column(Text)
    manager_quals: Mapped[list[dict[str, str]] | None] = mapped_column(JSON)
    source_url: Mapped[str | None] = mapped_column(Text)
    as_of: Mapped[date_ | None] = mapped_column(Date)
    extraction_status: Mapped[str] = mapped_column(Text, nullable=False, default="no_source", server_default="no_source")


class NavHistory(Base):
    __tablename__ = "nav_history"

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    date: Mapped[date_] = mapped_column(primary_key=True)
    nav: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # 0038: Rs 10 lakh face-value units


class DebtPeerStats(Base):
    __tablename__ = "debt_peer_stats"

    debt_type: Mapped[str] = mapped_column(Text, primary_key=True)
    plan_type: Mapped[str] = mapped_column(Text, primary_key=True)
    metric: Mapped[str] = mapped_column(Text, primary_key=True)
    p33: Mapped[Decimal] = mapped_column(Numeric(14, 6), nullable=False)
    p67: Mapped[Decimal] = mapped_column(Numeric(14, 6), nullable=False)
    funds: Mapped[int] = mapped_column(Integer, nullable=False)
    as_of: Mapped[date_] = mapped_column(Date, nullable=False)


class FundClassLog(Base):
    __tablename__ = "fund_class_log"
    __table_args__ = (Index("ix_fund_class_log_scheme_id_seen_on", "scheme_id", "seen_on"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), nullable=False)
    asset_class: Mapped[str] = mapped_column(Text, nullable=False)
    debt_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    tax_class: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    seen_on: Mapped[date_] = mapped_column(Date, nullable=False)
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SchemeTer(Base):
    __tablename__ = "scheme_ter"

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    reference_period: Mapped[date_] = mapped_column(primary_key=True)
    # NULL means "checked this scheme against this period's AMFI feed, found
    # no usable TER" -- distinct from no row at all ("never checked"). See
    # amfi_ter_client.py's `_mark_checked_no_match` for why this distinction
    # exists (avoids re-triggering a full AMFI rescan forever for a scheme
    # that will never match, e.g. a matured FMP no longer in AMFI's feed).
    ter_value: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)


class SchemeAaum(Base):
    __tablename__ = "scheme_aaum"

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    reference_period: Mapped[date_] = mapped_column(primary_key=True)
    aaum_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)


class BenchmarkIndexMaster(Base):
    __tablename__ = "benchmark_index_master"
    __table_args__ = (
        CheckConstraint("source IN ('tri_endpoint', 'price_endpoint_verified')", name="ck_benchmark_index_source"),
        CheckConstraint("return_type = 'tri'", name="ck_benchmark_index_return_type"),
    )

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    nse_name: Mapped[str] = mapped_column(Text, nullable=False)
    family: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    return_type: Mapped[str] = mapped_column(Text, nullable=False, default="tri", server_default="tri")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")


class SchemeBenchmark(Base):
    __tablename__ = "scheme_benchmark"
    __table_args__ = (
        CheckConstraint("match_quality IN ('exact', 'proxy', 'none')", name="ck_scheme_benchmark_quality"),
        CheckConstraint("source IN ('factsheet', 'document', 'category_fallback')", name="ck_scheme_benchmark_source"),
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    declared_benchmark_name: Mapped[str] = mapped_column(Text, nullable=False)
    tier2_benchmark_name: Mapped[str | None] = mapped_column(Text)
    additional_benchmark_name: Mapped[str | None] = mapped_column(Text)
    mapped_index_key: Mapped[str | None] = mapped_column(Text)
    tracked_index_key: Mapped[str | None] = mapped_column(Text)
    tracked_match_quality: Mapped[str | None] = mapped_column(Text)
    match_quality: Mapped[str] = mapped_column(Text, nullable=False, default="none", server_default="none")
    source: Mapped[str] = mapped_column(Text, nullable=False, default="factsheet", server_default="factsheet")
    verified_on: Mapped[date_] = mapped_column(Date, nullable=False)
    printed_return_1y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    printed_return_3y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    printed_return_5y: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    printed_as_of: Mapped[date_ | None] = mapped_column(Date)
    price_only_as_tri: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")


class BenchmarkIndexHistory(Base):
    __tablename__ = "benchmark_index_history"

    index_name: Mapped[str] = mapped_column(Text, primary_key=True)
    date: Mapped[date_] = mapped_column(primary_key=True)
    # Python default too, not just server_default: existing code and tests create
    # rows without return_type (test_nse_indices_client.py), and an ORM insert of
    # a primary-key column needs the value up front.
    return_type: Mapped[BenchmarkReturnType] = mapped_column(
        enum_column(BenchmarkReturnType), primary_key=True,
        default=BenchmarkReturnType.PRICE, server_default="price",
    )
    value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)


class ArnDirectory(Base):
    __tablename__ = "arn_directory"

    arn_code: Mapped[str] = mapped_column(String, primary_key=True)
    distributor_name: Mapped[str | None] = mapped_column(String)
    status: Mapped[ArnStatus] = mapped_column(enum_column(ArnStatus), nullable=False, default=ArnStatus.UNRESOLVED)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String)
    pin: Mapped[str | None] = mapped_column(String)
    phone: Mapped[str | None] = mapped_column(String)
    email: Mapped[str | None] = mapped_column(String)
    valid_till: Mapped[date_ | None] = mapped_column(Date)
    euin: Mapped[str | None] = mapped_column(String)
    details_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FundScore(Base):
    __tablename__ = "fund_scores"

    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    risk_adjusted_tier: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_adjustment: Mapped[Decimal] = mapped_column(Numeric(3, 2), nullable=False)
    final_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)


class SchemeFundManager(Base):
    __tablename__ = "scheme_fund_managers"
    __table_args__ = (
        UniqueConstraint(
            "scheme_id", "manager_name", "reference_period",
            name="uq_scheme_fund_managers_scheme_manager_period",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), nullable=False, index=True)
    manager_name: Mapped[str] = mapped_column(String, nullable=False)
    # Verbatim source label (e.g. "Assistant Fund Manager") or NULL when the
    # source doesn't label one name as more senior than another (ABSL: every
    # name is unlabeled). Never fabricated as "Primary Manager" -- see
    # Review Focus #5 and the frontend spec's explicit "never a fabricated
    # label" rule.
    role: Mapped[str | None] = mapped_column(String, nullable=True)
    # 0 = first-listed/primary in the source's own order; used for stable
    # ordering only, never displayed as a rank.
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    managing_since_raw: Mapped[str | None] = mapped_column(String, nullable=True)
    managing_since: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    reference_period: Mapped[date_] = mapped_column(nullable=False)
    # "ISIN" | "EXACT" | "FUZZY" | "MANUAL" -- plain String + module constants
    # (amfi_factsheet_client.py), mirroring ter_link_source's convention,
    # not a DB enum.
    match_method: Mapped[str] = mapped_column(String, nullable=False)
    match_confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)


class SchemeReportedValuation(Base):
    __tablename__ = "scheme_reported_valuation"
    __table_args__ = (
        UniqueConstraint("scheme_id", "reference_period", "metric",
                         name="uq_scheme_reported_valuation_scheme_period_metric"),
        CheckConstraint(
            "metric IN ('pe', 'pb', 'portfolio_ytm', 'modified_duration', "
            "'macaulay_duration', 'average_maturity', 'prc_rate_class', 'prc_credit_class', 'riskometer')",
            name="ck_scheme_reported_valuation_metric"),
        CheckConstraint("basis IN ('trailing', 'forward', 'not_stated')",
                        name="ck_scheme_reported_valuation_basis"),
        CheckConstraint("method IN ('harmonic', 'weighted_average', 'not_stated', 'file_footer', 'factsheet', 'computed')",
                        name="ck_scheme_reported_valuation_method"),
        Index("ix_scheme_reported_valuation_reference_period", "reference_period"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), nullable=False)
    reference_period: Mapped[date_] = mapped_column(Date, nullable=False)
    metric: Mapped[str] = mapped_column(Text, nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    basis: Mapped[str] = mapped_column(Text, nullable=False)
    method: Mapped[str] = mapped_column(Text, nullable=False)
    source_file: Mapped[str] = mapped_column(Text, nullable=False)
    page: Mapped[int] = mapped_column(Integer, nullable=False)
    parsed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc),
    )


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    start_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    scenario_type: Mapped[str] = mapped_column(String, nullable=False, default="CRASH")
    is_ongoing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    display_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    parent_scenario_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("scenarios.id"), nullable=True)
    phase_label: Mapped[str | None] = mapped_column(String, nullable=True)
    phase_order: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # A text[] on Postgres, JSON on SQLite (every backend test builds its database with
    # create_all, and SQLite has no ARRAY). Read in Python only, never queried inside.
    had_redemption_freeze_schemes: Mapped[list[str] | None] = mapped_column(
        JSON().with_variant(postgresql.ARRAY(Text), "postgresql"), nullable=True
    )
    # Picker quick stat (card 10): market move + AUM-weighted equity/debt fund moves.
    quick_market_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    quick_equity_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    quick_debt_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    quick_weight_quarter: Mapped[date_ | None] = mapped_column(Date, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "scenario_type IN ('CRASH', 'BULL_RUN', 'POLICY_RATE', 'HYPOTHETICAL')",
            name="ck_scenarios_type",
        ),
        Index(
            "uq_scenarios_top_level_name", "name", unique=True,
            postgresql_where=text("parent_scenario_id IS NULL"),
            sqlite_where=text("parent_scenario_id IS NULL"),
        ),
    )


class ScenarioSchemeResult(Base):
    __tablename__ = "scenario_scheme_results"
    __table_args__ = (Index("ix_scenario_scheme_results_scheme_id", "scheme_id"),)

    scenario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scenarios.id"), primary_key=True)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    pct_change: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    is_proxied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    proxy_basis: Mapped[str | None] = mapped_column(String, nullable=True)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class ScenarioCategoryAverage(Base):
    __tablename__ = "scenario_category_averages"

    scenario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scenarios.id"), primary_key=True)
    sebi_category: Mapped[str] = mapped_column(String, primary_key=True)
    avg_pct_change: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    scheme_count: Mapped[int] = mapped_column(Integer, nullable=False)


class ScenarioHypotheticalAssumption(Base):
    __tablename__ = "scenario_hypothetical_assumptions"

    scenario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scenarios.id"), primary_key=True)
    asset_class: Mapped[str] = mapped_column(String, primary_key=True)
    assumed_pct_change: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    assumption_note: Mapped[str] = mapped_column(String, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "asset_class IN ('Equity', 'Index/ETF', 'Gold', 'Silver', 'Overseas', "
            "'Debt-short', 'Debt-long', 'Hybrid', 'Other')",
            name="ck_scenario_hypothetical_assumptions_asset_class",
        ),
    )


class MarketCapClassification(Base):
    __tablename__ = "market_cap_classifications"
    __table_args__ = (UniqueConstraint("isin", "effective_date", name="uq_market_cap_isin_date"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    isin: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    bucket: Mapped[MarketCapBucket] = mapped_column(enum_column(MarketCapBucket), nullable=False)
    effective_date: Mapped[date_] = mapped_column(Date, nullable=False)
    source_period: Mapped[date_] = mapped_column(Date, nullable=False)


class DisclosureBatch(Base):
    __tablename__ = "disclosure_batches"
    __table_args__ = (
        UniqueConstraint("scheme_id", "as_of_date", name="uq_disclosure_batches_scheme_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), nullable=False, index=True)
    as_of_date: Mapped[date_] = mapped_column(Date, nullable=False)
    amc_name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[DisclosureBatchStatus] = mapped_column(
        enum_column(DisclosureBatchStatus), nullable=False, default=DisclosureBatchStatus.PENDING,
    )
    source_url: Mapped[str | None] = mapped_column(String, nullable=True)
    raw_file_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    # "EXACT" | "FUZZY" -- same convention as SchemeFundManager.match_method (plain
    # String + module constants in portfolio_disclosure_matching.py, not a DB enum).
    match_method: Mapped[str | None] = mapped_column(String, nullable=True)
    match_confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    parse_errors: Mapped[list[dict] | None] = mapped_column(
        JSON().with_variant(postgresql.JSONB(astext_type=String()), "postgresql"), nullable=True,
    )
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    written_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SchemeHolding(Base):
    __tablename__ = "scheme_holdings"
    __table_args__ = (
        Index("ix_scheme_holdings_batch", "batch_id"),
        Index("ix_scheme_holdings_isin", "isin"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    batch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("disclosure_batches.id"), nullable=False)
    instrument_name: Mapped[str] = mapped_column(String, nullable=False)
    isin: Mapped[str | None] = mapped_column(String, nullable=True)
    sector_raw: Mapped[str | None] = mapped_column(String, nullable=True)
    asset_type: Mapped[AssetType] = mapped_column(enum_column(AssetType), nullable=False)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    market_value: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    pct_to_nav: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    rating_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    rating_bucket: Mapped[str | None] = mapped_column(Text, nullable=True)
    ytm: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    maturity_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    instrument_kind: Mapped[str | None] = mapped_column(Text, nullable=True)


class SchemeHoldingHistory(Base):
    __tablename__ = "scheme_holdings_history"
    __table_args__ = (
        Index("ix_scheme_holdings_history_scheme_month", "scheme_id", "month"),
        Index("ix_scheme_holdings_history_run_id", "run_id", postgresql_where=text("run_id IS NOT NULL"),
              sqlite_where=text("run_id IS NOT NULL")),
        UniqueConstraint("scheme_id", "month", "isin", "name", name="uq_scheme_holdings_history_row"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), nullable=False)
    month: Mapped[date_] = mapped_column(Date, nullable=False)
    isin: Mapped[str | None] = mapped_column(String, nullable=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    sector: Mapped[str | None] = mapped_column(String, nullable=True)
    weight_pct: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    shares: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    market_value: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    rating_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    rating_bucket: Mapped[str | None] = mapped_column(Text, nullable=True)
    ytm: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    maturity_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    instrument_kind: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Set only by the 36-month backfill runner (Task X0-5), so one run can be undone; NULL for rows
    # archived by the retention prune. Not a foreign key: a run id is an opaque label.
    run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)


class StockMaster(Base):
    __tablename__ = "stock_master"

    isin: Mapped[str] = mapped_column(String(12), primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    sector: Mapped[str | None] = mapped_column(String)
    pe_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    pb_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    as_of_date: Mapped[date_] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    pb_source: Mapped[str | None] = mapped_column(String)
    footnote: Mapped[str | None] = mapped_column(Text)
    # NSE trading symbol (migration 0044, Home News backend). NULL until the
    # daily stock job fills it (O5, not in this scope); the news tagger uses
    # it only when present, falling back to name/ISIN matching otherwise.
    nse_symbol: Mapped[str | None] = mapped_column(String(32))
    bse_scrip_code: Mapped[str | None] = mapped_column(String)
    pe_as_of: Mapped[date_ | None] = mapped_column(Date)
    pb_as_of: Mapped[date_ | None] = mapped_column(Date)
    pe_source: Mapped[str | None] = mapped_column(String)
    # Book value per share read from the company's own half-year or year-end filing (migration 0052,
    # T2.12 Step B). The daily stock job divides each day's close by it; Yahoo and screener.in stay as
    # the labelled fallback while these are empty. `book_value_filing_ref` is the filing's xbrl address.
    book_value_per_share: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    book_value_as_of: Mapped[date_ | None] = mapped_column(Date)
    book_value_filing_ref: Mapped[str | None] = mapped_column(Text)
    book_value_basis: Mapped[str | None] = mapped_column(String)


class StockValuationMonthly(Base):
    """Month is the first day of the month; writers must normalise."""
    __tablename__ = "stock_valuation_monthly"
    __table_args__ = (
        CheckConstraint("pe IS NULL OR pe > 0", name="ck_stock_valuation_monthly_pe"),
        Index("ix_stock_valuation_monthly_month", "month"),
    )

    isin: Mapped[str] = mapped_column(String(12), primary_key=True)
    month: Mapped[date_] = mapped_column(Date, primary_key=True)
    pe: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    as_of_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    computed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FundPeMonthly(Base):
    """Month is the first day of the month; writers must normalise."""
    __tablename__ = "fund_pe_monthly"
    __table_args__ = (
        CheckConstraint("pe IS NULL OR pe > 0", name="ck_fund_pe_monthly_pe"),
        CheckConstraint("coverage_pct >= 0 AND coverage_pct <= 100", name="ck_fund_pe_monthly_coverage"),
        CheckConstraint("basis = 'computed'", name="ck_fund_pe_monthly_basis"),
        Index("ix_fund_pe_monthly_month", "month"),
    )

    scheme_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("schemes.id"), primary_key=True)
    month: Mapped[date_] = mapped_column(Date, primary_key=True)
    pe: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    coverage_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=False)
    basis: Mapped[str] = mapped_column(Text, nullable=False, server_default="computed")
    computed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IndexPeMonthly(Base):
    """Month is the first day of the month; writers must normalise."""
    __tablename__ = "index_pe_monthly"
    __table_args__ = (
        CheckConstraint("pe IS NULL OR pe > 0", name="ck_index_pe_monthly_pe"),
        Index("ix_index_pe_monthly_month", "month"),
    )

    index_key: Mapped[str] = mapped_column(Text, primary_key=True)
    month: Mapped[date_] = mapped_column(Date, primary_key=True)
    pe: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    as_of_date: Mapped[date_ | None] = mapped_column(Date, nullable=True)
    computed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
