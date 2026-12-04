"""Scenario display groups and the shared classifier projection."""

from app.services.fund_classification import classify_fund, scenario_bucket

DISPLAY_GROUPS: tuple[str, ...] = (
    "Equity",
    "Hybrid",
    "Debt",
    "Gold and Silver",
    "Overseas",
    "Other",
)

_DISPLAY_GROUP_BY_BUCKET = {
    "Equity": "Equity",
    # Generic index funds and ETFs track Indian equity indices.
    "Index/ETF": "Equity",
    "Hybrid": "Hybrid",
    "Debt-short": "Debt",
    "Debt-long": "Debt",
    "Gold": "Gold and Silver",
    "Silver": "Gold and Silver",
    "Overseas": "Overseas",
    "Other": "Other",
}


def display_group(bucket: str) -> str:
    return _DISPLAY_GROUP_BY_BUCKET.get(bucket, "Other")


def underlying_asset_class(sebi_category: str, scheme_name: str = "") -> str:
    return scenario_bucket(classify_fund(sebi_category, scheme_name), sebi_category)
