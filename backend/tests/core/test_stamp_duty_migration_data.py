import importlib.util
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.orm import Session

from app.models.real_estate_ref import StampDutyRule
from app.services.real_estate.stamp_duty import estimate


def migration(name):
    path = Path(__file__).resolve().parents[2] / "alembic" / "versions" / name
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("legacy,missing", [(True, False), (False, False), (True, True)])
def test_upgrade_refreshes_stamp_duty_data(monkeypatch, legacy, missing):
    engine = sa.create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        ops = Operations(MigrationContext.configure(connection))
        old = migration("0090_gre_re_reference.py")
        new = migration("0099_stamp_duty_rule_source.py")
        monkeypatch.setattr(old, "op", ops)
        monkeypatch.setattr(new, "op", ops)
        old.upgrade()
        if legacy:
            connection.execute(sa.text("UPDATE stamp_duty_rules SET effective_from = '2026-12-10', "
                "duty_pct = 5, cess_pct = 2, source_notification_url = NULL, "
                "note = 'third-party guide; verify against the state notification'"))
        if missing:
            connection.execute(sa.text("DELETE FROM stamp_duty_rules WHERE area_kind = 'metro_cess' AND buyer_kind = 'male'"))
        for _ in range(2):
            new.upgrade()
            with Session(connection) as db:
                rows = db.scalars(sa.select(StampDutyRule)).all()
                assert len(rows) == 18
                seeds = json.loads((Path(__file__).resolve().parents[2] / "data" / "stamp_duty_rules.json").read_text())
                for seed in seeds:
                    row = next(r for r in rows if all(getattr(r, k) == seed[k] for k in
                        ("state_code", "property_kind", "area_kind", "buyer_kind")))
                    assert row.effective_from == date(2022, 4, 1)
                    for key in ("duty_pct", "cess_pct", "registration_pct", "registration_cap"):
                        assert getattr(row, key) == (Decimal(seed[key]) if seed[key] is not None else None)
                    for key in ("source_notification_url", "note", "needs_signoff", "source_kind"):
                        assert getattr(row, key) == seed[key]
                args = dict(state_code="MH", property_kind="residential", buyer_kind="male",
                            price=Decimal("8000000"), rr_value=None, on=date(2026, 12, 16))
                assert estimate(db, area_kind="urban", **args) is None
                result = estimate(db, area_kind="metro_cess", **args)
                assert (result.duty_pct, result.cess_pct, result.total) == (Decimal("5"), Decimal("1"), Decimal("510000"))
            new.downgrade()
