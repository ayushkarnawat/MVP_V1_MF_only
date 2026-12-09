import importlib.util
import uuid
from decimal import Decimal

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

from tests.test_no_legacy_scorer import BACKEND


def test_retirement_drops_only_v1_data_and_downgrade_restores_empty_table():
    path = BACKEND / "alembic/versions/0085_sv2_retire_v1_drop_fund_scores.py"
    assert path.exists(), "V1 retirement migration is missing"
    spec = importlib.util.spec_from_file_location("retire_v1", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        metadata = sa.MetaData()
        sa.Table("schemes", metadata, sa.Column("id", sa.Uuid(), primary_key=True)).create(conn)
        sections = sa.Table(
            "analytics_sections", metadata,
            sa.Column("user_id", sa.Uuid(), primary_key=True),
            sa.Column("scope_key", sa.String(), primary_key=True),
            sa.Column("section", sa.String(), primary_key=True),
            sa.Column("payload", sa.JSON()),
        )
        sections.create(conn)
        conn.exec_driver_sql("CREATE TABLE fund_score_v2 (score NUMERIC)")
        conn.exec_driver_sql("INSERT INTO fund_score_v2 VALUES (77.7)")
        migration.op = Operations(MigrationContext.configure(conn))
        migration.downgrade()
        columns = {c["name"] for c in sa.inspect(conn).get_columns("fund_scores")}
        assert columns == {"scheme_id", "computed_at", "risk_adjusted_tier", "cost_adjustment", "final_score"}
        user_id = uuid.UUID(int=1)
        payloads = {
            "old-member": {"funds": [{"composite_score": "60"}]},
            "old-family": {"ranking": {"funds": [{"composite_score": "60"}]}},
            "performance": {"ranking": {"funds": [{"periods": {"1Y": {"rank": 1}}}]}},
            "empty": {"funds": []},
            "failed": None,
        }
        conn.execute(sections.insert(), [
            dict(user_id=user_id, scope_key=key, section="ranking", payload=value)
            for key, value in payloads.items()
        ] + [dict(user_id=user_id, scope_key="member", section="score", payload={"funds": []}),
             dict(user_id=user_id, scope_key="combined", section="category_ranking", payload={"composite_score": "keep"})])
        migration.upgrade()
        assert "fund_scores" not in sa.inspect(conn).get_table_names()
        remaining = set(conn.execute(sa.select(sections.c.scope_key, sections.c.section)).tuples())
        assert remaining == {("performance", "ranking"), ("empty", "ranking"), ("failed", "ranking"), ("combined", "category_ranking"), ("member", "score")}
        assert Decimal(conn.exec_driver_sql("SELECT CAST(score AS TEXT) FROM fund_score_v2").scalar()) == Decimal("77.7")
        migration.downgrade()
        assert conn.exec_driver_sql("SELECT count(*) FROM fund_scores").scalar() == 0
        assert set(conn.execute(sa.select(sections.c.scope_key, sections.c.section)).tuples()) == remaining
    engine.dispose()
