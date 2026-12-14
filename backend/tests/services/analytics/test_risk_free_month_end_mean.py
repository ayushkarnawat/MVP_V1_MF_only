from datetime import date
from decimal import Decimal

from app.config import settings
from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.risk_free import risk_free_month_end_mean
from tests.services.fund_page.factories import make_session


ENDS = [date(2026, 1, 31), date(2026, 2, 28)]


def seed(db, on, value, *, series="tbill_91d", kind=BenchmarkReturnType.PRICE):
    db.add(BenchmarkIndexHistory(index_name=series, date=on,
                                return_type=kind, value=Decimal(value)))
    db.flush()


def test_mean_of_month_end_yields_then_effective_annual():
    with make_session() as db:
        seed(db, ENDS[0], "6")
        seed(db, ENDS[1], "7")
        seed(db, date(2026, 2, 1), "99")
        result = risk_free_month_end_mean(db, ENDS)
        assert result.quantize(Decimal("0.000001")) == Decimal("0.066603")


def test_uses_last_value_on_or_before_month_end():
    with make_session() as db:
        seed(db, date(2026, 1, 20), "6")
        seed(db, date(2026, 1, 30), "7")
        seed(db, date(2026, 2, 27), "7")
        seed(db, date(2026, 3, 1), "99")
        seed(db, ENDS[0], "99", series="other")
        seed(db, ENDS[0], "99", kind=BenchmarkReturnType.TRI)
        expected = (1 + Decimal("0.07") * 91 / 365) ** (Decimal(365) / 91) - 1
        assert risk_free_month_end_mean(db, ENDS) == expected


def test_none_when_no_value_before_first_month_end():
    with make_session() as db:
        seed(db, ENDS[1], "7")
        assert risk_free_month_end_mean(db, ENDS) is None
        assert risk_free_month_end_mean(db, []) is None


def test_ignores_config_fallback(monkeypatch):
    monkeypatch.setattr(settings, "risk_free_rate", Decimal("0.99"))
    with make_session() as db:
        assert risk_free_month_end_mean(db, ENDS) is None
        seed(db, ENDS[0], "0")
        seed(db, ENDS[1], "0")
        assert risk_free_month_end_mean(db, ENDS) == Decimal(0)
