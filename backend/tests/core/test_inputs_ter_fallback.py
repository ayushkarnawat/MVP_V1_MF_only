from datetime import date
from decimal import Decimal

from app.models.reference import SchemeTer
from app.services.analytics.scorer_v2 import inputs
from app.services.explore.score_math import combine
from tests.services.analytics.scorer_v2.test_inputs import AS_OF, group


def test_cost_uses_latest_non_null_before_score_date(db_session):
    pool = group(db_session, 2)
    first, second = [ref.scheme_id for ref in pool.full]
    db_session.add_all([
        SchemeTer(scheme_id=first, reference_period=date(2026, 10, 1), ter_value=Decimal("0.70")),
        SchemeTer(scheme_id=first, reference_period=date(2026, 11, 1), ter_value=None),
        SchemeTer(scheme_id=first, reference_period=date(2026, 12, 1), ter_value=Decimal("0.60")),
        SchemeTer(scheme_id=second, reference_period=date(2026, 11, 1), ter_value=Decimal("0.69")),
    ])
    db_session.flush()
    bundle = inputs.load_inputs(db_session, pool, AS_OF)
    assert bundle.ter == {first: Decimal("0.70"), second: Decimal("0.69")}
    old = inputs.ter_for(db_session, first, AS_OF)
    current = inputs.ter_for(db_session, second, AS_OF)
    assert (old.value, old.month, old.stale) == (Decimal("0.70"), date(2026, 10, 1), True)
    assert (current.value, current.month, current.stale) == (Decimal("0.69"), date(2026, 11, 1), False)


def test_cost_missing_everywhere_is_neutral_50(db_session):
    pool = group(db_session)
    sid = pool.full[0].scheme_id
    db_session.add(SchemeTer(scheme_id=sid, reference_period=date(2026, 11, 1), ter_value=None))
    db_session.flush()
    bundle = inputs.load_inputs(db_session, pool, AS_OF)
    assert bundle.ter[sid] is None
    result = combine(dict(median=Decimal(60), hit=Decimal(60), capture=Decimal(60),
                          ir=Decimal(60), sortino=Decimal(60), pe=Decimal(60), ter=bundle.ter[sid]))
    assert result.components["ter"] == Decimal(50)
    assert result.flags == ("DATA_INCOMPLETE:ter",)
