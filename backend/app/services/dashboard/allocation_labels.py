from app.services.fund_classification import _legacy_heading_fallback, classify_fund, legacy_bucket


def asset_class_bucket(sebi_category: str, scheme_name: str = "") -> str:
    fc = _legacy_heading_fallback(classify_fund(sebi_category, scheme_name), sebi_category)
    return legacy_bucket(fc, sebi_category)
