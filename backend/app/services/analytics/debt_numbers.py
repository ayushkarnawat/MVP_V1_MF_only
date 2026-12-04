from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.reference import SchemeHolding
from app.services.admin.settings_admin import SettingsError, SettingSpec, register_setting_spec
from app.services.settings import get_setting


try:
    register_setting_spec("debt.computed_min_coverage", SettingSpec("decimal", 0, 1, "0.6"))
except SettingsError as exc:
    if exc.detail != "setting_spec_exists":
        raise


def computed_debt_numbers(
    db: Session, holdings: list[SchemeHolding], as_of: date,
) -> dict[str, Decimal]:
    """Compute available metrics for one caller-selected disclosure batch."""
    minimum = get_setting(db, "debt.computed_min_coverage", Decimal("0.6"), on=as_of)
    total = sum((row.market_value for row in holdings), Decimal(0))
    if total <= 0:
        return {}

    result: dict[str, Decimal] = {}
    for metric, field in (("portfolio_ytm", "ytm"), ("average_maturity", "maturity_date")):
        covered = Decimal(0)
        weighted = Decimal(0)
        for row in holdings:
            value = getattr(row, field)
            if value is None:
                continue
            covered += row.market_value
            if metric == "average_maturity":
                value = Decimal((value - as_of).days)
            weighted += row.market_value * value
        if covered > 0 and covered >= total * minimum:
            divisor = covered * Decimal(365) if metric == "average_maturity" else covered
            result[metric] = weighted / divisor
    return result
