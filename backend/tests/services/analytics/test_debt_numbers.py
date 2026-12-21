import importlib
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.app_settings import AppSetting
from app.models.reference import SchemeHolding
from app.services.admin import settings_admin
from app.services.analytics import debt_numbers
from app.services.settings import clear_settings_cache


AS_OF = date(2026, 9, 30)
KEY = "debt.computed_min_coverage"


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    AppSetting.__table__.create(engine)
    clear_settings_cache()
    with Session(engine) as session:
        yield session
    clear_settings_cache()
    engine.dispose()


def holding(value, *, ytm=None, maturity=None):
    return SchemeHolding(
        market_value=Decimal(value),
        ytm=Decimal(ytm) if ytm is not None else None,
        maturity_date=maturity,
    )


def test_weighted_ytm_over_rows_with_yield(db):
    rows = [holding("40", ytm="6"), holding("20", ytm="9"), holding("40")]
    assert debt_numbers.computed_debt_numbers(db, rows, AS_OF) == {
        "portfolio_ytm": Decimal("7"),
    }


def test_average_maturity_years_from_dates(db):
    rows = [
        holding("40", maturity=date(2027, 9, 30)),
        holding("20", maturity=date(2028, 9, 29)),
        holding("40"),
    ]
    assert debt_numbers.computed_debt_numbers(db, rows, AS_OF) == {
        "average_maturity": Decimal(4) / Decimal(3),
    }


def test_below_coverage_returns_empty(db):
    rows = [
        holding("59", ytm="7", maturity=date(2027, 9, 30)),
        holding("41"),
    ]
    assert debt_numbers.computed_debt_numbers(db, rows, AS_OF) == {}


def test_coverage_is_checked_independently_for_each_metric(db):
    rows = [
        holding("60", ytm="0"),
        holding("40", maturity=date(2027, 9, 30)),
    ]
    assert debt_numbers.computed_debt_numbers(db, rows, AS_OF) == {
        "portfolio_ytm": Decimal("0"),
    }


@pytest.mark.parametrize("rows", [[], [holding("0", ytm="7")], [holding("100")]])
def test_no_usable_value_returns_empty(db, rows):
    assert debt_numbers.computed_debt_numbers(db, rows, AS_OF) == {}


def test_coverage_setting_uses_supplied_as_of(db):
    db.add_all([
        AppSetting(key=KEY, value="0.5", effective_from=AS_OF, approved_by="reviewer"),
        AppSetting(key=KEY, value="0.9", effective_from=date(2026, 10, 1), approved_by="reviewer"),
        AppSetting(key=KEY, value="1", effective_from=AS_OF, approved_by=None),
    ])
    db.flush()
    rows = [holding("50", ytm="7"), holding("50")]
    assert debt_numbers.computed_debt_numbers(db, rows, AS_OF) == {"portfolio_ytm": Decimal("7")}
    assert debt_numbers.computed_debt_numbers(db, rows, date(2026, 10, 1)) == {}


def test_setting_registration_allows_duplicate_spec():
    importlib.reload(debt_numbers)
    assert settings_admin.setting_spec(KEY) == settings_admin.SettingSpec("decimal", 0, 1, "0.6")


def test_setting_registration_propagates_other_errors(monkeypatch):
    def reject(key, spec):
        raise settings_admin.SettingsError(400, "invalid_setting")

    with monkeypatch.context() as patch:
        patch.setattr(settings_admin, "register_setting_spec", reject)
        with pytest.raises(settings_admin.SettingsError, match="invalid_setting"):
            importlib.reload(debt_numbers)
    importlib.reload(debt_numbers)
