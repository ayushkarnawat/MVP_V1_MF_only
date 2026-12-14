import importlib.util
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Float, Numeric, create_engine, event, inspect, select, text
from sqlalchemy.orm import Session


GROUPS = {
    "identity": "scheme_id name base_name amc_name category_key category_raw plan_type option_kind idcw_frequency isin isin_reinvest amfi_code",
    "search": "search_key family_key is_live is_index_fund eligibility",
    "price": "nav nav_date first_nav_date history_days nav_stale_days ret_1d",
    "returns": "ret_1m ret_3m ret_6m ret_1y ret_3y ret_5y ret_since_inception anchor_1m anchor_3m anchor_6m anchor_1y anchor_3y anchor_5y anchor_since_inception",
    "risk": "volatility_3y max_drawdown_3y sharpe_3y beta_3y downside_dev risk_window_start risk_window_end risk_points risk_free_rate",
    "cost_size": "ter ter_period ter_gap_bps aum aum_period",
    "score": "score band return_percentile consistency_percentile downside_risk_percentile risk_adjusted_percentile upside_participation_percentile valuation_percentile cost_efficiency_percentile flags score_as_of not_scored_reason",
    "rank": "cat_rank cat_size rank_1y rank_3y rank_5y rank_1y_total rank_3y_total rank_5y_total peer_flag",
    "manager": "manager_names manager_since manager_count longest_tenure_years manager_ref_period",
    "holdings": "holdings_as_of stock_count top10_weight equity_pct large_cap_pct mid_cap_pct small_cap_pct pe pb pe_basis pb_basis",
    "meta": "missing_inputs benchmark_key similar_ids computed_at source_nav_date formula_version",
}
DECIMALS = (
    "nav ret_1d ret_1m ret_3m ret_6m ret_1y ret_3y ret_5y ret_since_inception "
    "volatility_3y max_drawdown_3y sharpe_3y beta_3y downside_dev risk_free_rate "
    "ter ter_gap_bps aum score return_percentile consistency_percentile "
    "downside_risk_percentile risk_adjusted_percentile upside_participation_percentile "
    "valuation_percentile cost_efficiency_percentile longest_tenure_years top10_weight "
    "equity_pct large_cap_pct mid_cap_pct small_cap_pct pe pb"
).split()


def test_columns_present_by_group():
    from app.models.reference import ExploreFundMetrics

    table = ExploreFundMetrics.__table__
    assert set(table.c.keys()) == {name for group in GROUPS.values() for name in group.split()}
    assert list(table.primary_key.columns.keys()) == ["scheme_id"]
    assert {fk.target_fullname for fk in table.foreign_keys} == {"schemes.id"}
    assert table.c.scheme_id.type.python_type is uuid.UUID
    assert table.c.computed_at.type.timezone
    assert all(table.c[name].nullable for name in GROUPS["score"].split())


def test_decimal_columns_are_numeric_not_float():
    from app.models.reference import ExploreFundMetrics

    table = ExploreFundMetrics.__table__
    assert not any(isinstance(column.type, Float) for column in table.c)
    for name in DECIMALS:
        column_type = table.c[name].type
        assert isinstance(column_type, Numeric) and column_type.asdecimal
        expected = (14, 4) if name == "nav" else (20, 4) if name in {"aum", "ter"} else (10, 2) if name == "ter_gap_bps" else (12, 6)
        assert (column_type.precision, column_type.scale) == expected


def test_partial_index_defined():
    from app.models.reference import ExploreFundMetrics

    indexes = {index.name: index for index in ExploreFundMetrics.__table__.indexes}
    index = indexes["ix_explore_fund_metrics_category_plan"]
    assert list(index.columns.keys()) == ["category_key", "plan_type"]
    for dialect in ("postgresql", "sqlite"):
        assert str(index.dialect_options[dialect]["where"]) == "is_live AND eligibility = 'ok'"
    assert list(indexes["ix_explore_fund_metrics_amc_plan"].columns.keys()) == ["amc_name", "plan_type"]


def test_round_trip_sqlite():
    from app.models.reference import ExploreFundMetrics, Scheme

    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("PRAGMA foreign_keys=ON"))
        Scheme.__table__.create(connection)
        ExploreFundMetrics.__table__.create(connection)
    try:
        scheme_id = uuid.UUID("00000000-0000-0000-0000-000000000021")
        with Session(engine) as db:
            db.add(Scheme(id=scheme_id, name="Synthetic Growth", amc_name="Synthetic AMC", sebi_category="Flexi Cap"))
            db.flush()
            db.add(ExploreFundMetrics(
                scheme_id=scheme_id, name="Synthetic Growth", amc_name="Synthetic AMC",
                category_key="flexi_cap", plan_type="direct", option_kind="growth",
                is_live=True, eligibility="ok", nav=Decimal("123.4567"),
                ret_3y=Decimal("0.123456"), ter=Decimal("0.6300"),
                nav_date=date(2026, 12, 4), computed_at=datetime(2026, 12, 5, tzinfo=timezone.utc),
                manager_names=["Synthetic Manager"], missing_inputs=["holdings"],
                similar_ids=[str(uuid.UUID(int=22))], formula_version="explore-v1",
            ))
            db.commit()
            db.expunge_all()
            row = db.scalars(select(ExploreFundMetrics)).one()
            assert row.scheme_id == scheme_id
            assert row.nav == Decimal("123.4567")
            assert row.ret_3y == Decimal("0.123456")
            assert row.ter == Decimal("0.6300")
            assert row.nav_date == date(2026, 12, 4)
            assert row.manager_names == ["Synthetic Manager"]
            assert row.missing_inputs == ["holdings"]
            assert row.similar_ids == [str(uuid.UUID(int=22))]
            assert all(getattr(row, name) is None for name in GROUPS["score"].split())
        assert {i["name"] for i in inspect(engine).get_indexes("explore_fund_metrics")} == {
            "ix_explore_fund_metrics_category_plan", "ix_explore_fund_metrics_amc_plan",
        }
    finally:
        engine.dispose()


def test_boolean_server_defaults_are_false():
    from app.models.reference import ExploreFundMetrics, Scheme

    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            Scheme.__table__.create(connection)
            ExploreFundMetrics.__table__.create(connection)
            connection.execute(text(
                "INSERT INTO explore_fund_metrics (scheme_id, name, amc_name, eligibility, "
                "computed_at, formula_version) VALUES "
                "('00000000000000000000000000000021', 'Synthetic Fund', 'Synthetic AMC', "
                "'ok', '2026-12-05 00:00:00', 'explore-v1')"
            ))
            row = connection.execute(select(
                ExploreFundMetrics.is_live, ExploreFundMetrics.is_index_fund,
            )).one()
            assert row.is_live is False
            assert row.is_index_fund is False
    finally:
        engine.dispose()


def test_migration_round_trip_sqlite():
    from app.models.reference import ExploreFundMetrics

    path = Path(__file__).resolve().parents[2] / "alembic/versions/0078_x2_explore_fund_metrics.py"
    spec = importlib.util.spec_from_file_location("x2_metrics_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0077"
    engine = create_engine("sqlite://")
    event.listen(engine, "connect", lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"))
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE schemes (id CHAR(32) PRIMARY KEY)"))
            connection.execute(text("INSERT INTO schemes VALUES ('00000000000000000000000000000021')"))
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
                columns = inspect(connection).get_columns("explore_fund_metrics")
                model = ExploreFundMetrics.__table__
                assert {c["name"] for c in columns} == set(model.c.keys())
                for column in columns:
                    assert str(column["type"]) == str(model.c[column["name"]].type)
                    assert column["nullable"] == model.c[column["name"]].nullable
                assert connection.execute(text("SELECT count(*) FROM explore_fund_metrics")).scalar_one() == 0
                assert {i["name"] for i in inspect(connection).get_indexes("explore_fund_metrics")} == {
                    "ix_explore_fund_metrics_category_plan", "ix_explore_fund_metrics_amc_plan",
                }
                # Exercise the migrated partial index, including its exclusion predicate.
                for number, live, eligibility in ((1, True, "ok"), (2, False, "ok"), (3, True, "stale_nav")):
                    scheme_id = f"{number:032x}"
                    connection.execute(text("INSERT INTO schemes VALUES (:id)"), {"id": scheme_id})
                    connection.execute(text(
                        "INSERT INTO explore_fund_metrics (scheme_id, name, amc_name, is_live, eligibility, "
                        "category_key, plan_type, computed_at, formula_version) "
                        "VALUES (:id, 'Synthetic Fund', 'Synthetic AMC', :live, :eligibility, "
                        "'flexi_cap', 'direct', '2026-12-05 00:00:00', 'explore-v1')"
                    ), {"id": scheme_id, "live": live, "eligibility": eligibility})
                assert connection.execute(text(
                    "SELECT count(*) FROM explore_fund_metrics INDEXED BY ix_explore_fund_metrics_category_plan "
                    "WHERE is_live AND eligibility = 'ok' AND category_key = 'flexi_cap' AND plan_type = 'direct'"
                )).scalar_one() == 1
                migration.downgrade()
                assert inspect(connection).get_table_names() == ["schemes"]
                assert connection.execute(text("SELECT count(*) FROM schemes")).scalar_one() == 4
                migration.upgrade()
                assert connection.execute(text("SELECT count(*) FROM explore_fund_metrics")).scalar_one() == 0
    finally:
        engine.dispose()
