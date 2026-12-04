from app.services.fund_classification import classify_fund, legacy_bucket


def asset_class_bucket(sebi_category: str, scheme_name: str = "") -> str:
    return legacy_bucket(classify_fund(sebi_category, scheme_name), sebi_category)
