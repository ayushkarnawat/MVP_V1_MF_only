from datetime import date
from decimal import Decimal as D

from sqlalchemy import event

from app.models.enums import SchemePlanType
from app.models.reference import DebtPeerStats
from app.services.fund_classification import DebtType
from tests.services.fund_page.factories import make_session


def test_returns_the_newest_row():
    from app.services.analytics.peer_median import debt_thresholds

    with make_session() as db:
        # The primary key stores one current row per type, plan and metric.
        row = DebtPeerStats(debt_type="medium_long", plan_type="direct", metric="volatility",
                            p33=D(1), p67=D(2), funds=6, as_of=date(2026, 9, 30))
        db.add(row)
        db.flush()
        row.p33, row.p67, row.as_of = D(3), D(5), date(2026, 10, 31)
        db.add(DebtPeerStats(debt_type="medium_long", plan_type="regular", metric="volatility",
                             p33=D(7), p67=D(9), funds=6, as_of=date(2026, 11, 30)))
        db.flush()
        queries = []
        event.listen(db.get_bind(), "before_cursor_execute", lambda *args: queries.append(args[2]))
        result = debt_thresholds(db, DebtType.MEDIUM_LONG, SchemePlanType.DIRECT, "volatility")
        assert result == (D(3), D(5))
        assert all(isinstance(value, D) for value in result)
        assert len(queries) == 1


def test_none_when_absent():
    from app.services.analytics.peer_median import debt_thresholds

    with make_session() as db:
        args = (db, DebtType.MEDIUM_LONG, SchemePlanType.DIRECT, "volatility")
        assert debt_thresholds(*args) is None
        row = DebtPeerStats(debt_type="medium_long", plan_type="direct", metric="volatility",
                            p33=D(1), p67=D(2), funds=5, as_of=date(2026, 10, 31))
        db.add(row)
        db.flush()
        assert debt_thresholds(*args) is None
        row.funds = 6
        db.flush()
        assert debt_thresholds(*args, minimum=7) is None
