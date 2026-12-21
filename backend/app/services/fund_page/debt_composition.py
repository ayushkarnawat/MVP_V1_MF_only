from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.reference import Scheme, SchemeReportedValuation
from app.models.enums import AssetType
from app.services.fund_classification import classify_fund
from app.services.fund_page.schemas import AllocationRowOut, DebtProfileOut, DebtTypeOut, StateNoteOut
from app.services.fund_page import debt_copy


DEBT_LABELS = {
    "overnight_liquid": "Overnight and liquid",
    "money_market": "Money market",
    "short_term": "Short term",
    "medium_long": "Medium and long term",
    "government": "Government",
    "credit_risk": "Credit risk",
    "target_maturity": "Target maturity",
    "fixed_maturity": "Fixed maturity",
}
METRICS = {
    "ytm": "portfolio_ytm", "modified_duration": "modified_duration",
    "macaulay_duration": "macaulay_duration", "average_maturity": "average_maturity",
    "prc_rate_class": "prc_rate_class", "prc_credit_class": "prc_credit_class",
    "riskometer": "riskometer",
}
METHOD_ORDER = {"file_footer": 0, "factsheet": 1, "computed": 2}


def build_debt_profile(db: Session, scheme: Scheme, as_of: date) -> DebtProfileOut:
    rows = db.query(SchemeReportedValuation).filter(
        SchemeReportedValuation.scheme_id == scheme.id,
        SchemeReportedValuation.reference_period <= as_of,
        SchemeReportedValuation.metric.in_(METRICS.values()),
        SchemeReportedValuation.method.in_(METHOD_ORDER),
    ).all()
    # Month first, so a stray mid-month 'as on' date in a factsheet cannot outrank the same month's footer.
    rows.sort(key=lambda row: (-(row.reference_period.year*12 + row.reference_period.month),
                               METHOD_ORDER[row.method], -row.reference_period.toordinal()))
    selected = {}
    for row in rows:
        selected.setdefault(row.metric, row)
    values, basis, dates = {}, {}, {}
    for name, metric in METRICS.items():
        row = selected.get(metric)
        value = row.value if row else None
        values[name] = int(value) if value is not None and name in {
            "prc_rate_class", "prc_credit_class", "riskometer",
        } else value
        basis[name] = row.method if row else None
        dates[name] = row.reference_period if row else None
    debt_type = classify_fund(scheme.sebi_category, scheme.name).debt_type
    return DebtProfileOut(
        **values, basis=basis, as_of=dates,
        debt_type=DebtTypeOut(key=debt_type.value, label=DEBT_LABELS[debt_type.value])
        if debt_type else None,
    )


def _allocation(totals, labels):
    return [AllocationRowOut(key=key, label=labels.get(key, key.replace("_", " ").title()), percentage=value)
            for key, value in totals.items() if value != 0]


def rating_allocation(rows):
    labels = {"sovereign": "Sovereign", "aaa_a1plus": "AAA and A1+", "aa": "AA",
              "a_and_below": "A and below", "unrated": "Unrated", "cash": "Cash"}
    totals = dict.fromkeys(labels, Decimal("0"))
    for row in rows:
        if row.asset_type in {AssetType.DEBT, AssetType.CASH_EQUIVALENT}:
            key = "cash" if row.asset_type == AssetType.CASH_EQUIVALENT else row.rating_bucket or "unrated"
            totals[key if key in totals else "unrated"] += row.pct_to_nav
    return _allocation(totals, labels)


def instrument_allocation(rows):
    totals = defaultdict(lambda: Decimal("0"))
    for row in rows:
        if row.asset_type in {AssetType.DEBT, AssetType.CASH_EQUIVALENT}:
            totals[row.instrument_kind or ("cash" if row.asset_type == AssetType.CASH_EQUIVALENT else "unknown")] += row.pct_to_nav
    return _allocation(dict(sorted(totals.items())), {})


def maturity_allocation(rows, as_of, debt_type):
    short = debt_type in {"overnight_liquid", "money_market"}
    labels = ["Under 30 days", "30 to 91 days", "Over 91 days"] if short else ["Under 1", "1 to 3", "3 to 5", "5 to 10", "Over 10"]
    keys = ["under_30_days", "30_to_91_days", "over_91_days"] if short else ["under_1", "1_to_3", "3_to_5", "5_to_10", "over_10"]
    names = dict(zip(keys, labels)) | {"cash": "Cash and TREPS", "unknown": debt_copy.NO_MATURITY}
    totals = dict.fromkeys(names, Decimal("0"))
    for row in rows:
        if row.asset_type not in {AssetType.DEBT, AssetType.CASH_EQUIVALENT}:
            continue
        if row.asset_type == AssetType.CASH_EQUIVALENT:
            key = "cash"
        elif row.maturity_date is None:
            key = "unknown"
        else:
            days = (row.maturity_date - as_of).days
            index = (0 if days < 30 else 1 if days <= 91 else 2) if short else (
                0 if days < 365 else 1 if days < 1095 else 2 if days < 1825 else 3 if days <= 3650 else 4)
            key = keys[index]
        totals[key] += row.pct_to_nav
    return _allocation(totals, names)


def debt_state_notes(scheme, batch, rows, profile, today, *, last_nav=None):
    notes = []
    def add(card, reason, sentence):
        notes.append(StateNoteOut(card=card, reason=reason, sentence=sentence))
    if batch is None:
        add("holdings", "no_file_for_type", debt_copy.NO_FILE)
    if profile:
        for metric in ("ytm", "modified_duration", "macaulay_duration", "average_maturity"):
            if getattr(profile, metric) is None:
                add(metric, "no_footer", debt_copy.NO_FOOTER)
    if batch is None:
        return notes
    expected = today.replace(day=1) - timedelta(days=1)
    if batch.as_of_date < expected:
        add("holdings", "file_late", debt_copy.LATE.format(
            month=expected.strftime("%B"), amc=scheme.amc_name,
            date=batch.as_of_date.strftime("%d %b %Y").lstrip("0")))
    if profile and any(profile.basis.get(name) != "file_footer" for name in ("ytm", "modified_duration")):
        methods = {profile.basis.get(name) for name in ("ytm", "modified_duration")}
        sentence = debt_copy.FACTSHEET if methods == {"factsheet"} else debt_copy.COMPUTED if methods == {"computed"} else debt_copy.NO_FOOTER
        add("debt_profile", "no_footer", sentence)
    unrated = sum((row.pct_to_nav for row in rows if row.asset_type == AssetType.DEBT and row.rating_bucket in {None, "unrated"}), Decimal("0"))
    if unrated:
        add("rating", "no_rating_in_file", debt_copy.UNRATED.format(share=format(unrated.normalize(), "f")))
    if any(row.asset_type == AssetType.DEBT and row.maturity_date is None for row in rows):
        add("maturity", "no_footer", debt_copy.NO_MATURITY)
    if classify_fund(scheme.sebi_category, scheme.name).low_confidence:
        add("classification", "low_confidence_class", debt_copy.LOW_CONFIDENCE)
    if last_nav is not None:
        add("price", "price_unavailable", debt_copy.NO_PRICE.format(date=last_nav.strftime("%d %b %Y").lstrip("0")))
    return notes
