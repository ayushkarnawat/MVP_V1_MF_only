import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.real_estate_ref import StampDutyRule

PropertyKind = Literal["residential", "commercial", "land"]
AreaKind = Literal["urban", "rural", "metro_cess"]
BuyerKind = Literal["male", "female", "joint"]
SEED = Path(__file__).resolve().parents[3] / "data" / "stamp_duty_rules.json"


class StampDutyEstimate(BaseModel):
    base_value: Decimal
    duty_pct: Decimal
    cess_pct: Decimal
    stamp_duty: Decimal
    registration_pct: Decimal
    registration_cap: Decimal | None = None
    registration: Decimal
    total: Decimal
    effective_from: date
    source_notification_url: str | None = None
    source_kind: str = "third_party"
    note: str = ""


def load_seed(db: Session, path: Path | None = None) -> int:
    rows = json.loads((path or SEED).read_text(encoding="utf-8"))
    for row in rows:
        key = {name: row[name] for name in ("state_code", "property_kind", "area_kind", "buyer_kind")}
        key["effective_from"] = date.fromisoformat(row["effective_from"])
        rule = db.scalar(select(StampDutyRule).filter_by(**key))
        if rule is None:
            rule = StampDutyRule(**key)
            db.add(rule)
        for name in ("duty_pct", "cess_pct", "registration_pct", "registration_cap"):
            setattr(rule, name, Decimal(row[name]) if row[name] is not None else None)
        rule.source_notification_url = row["source_notification_url"]
        rule.source_kind = row["source_kind"]
        rule.needs_signoff = row["needs_signoff"]
        rule.note = row["note"]
        # Refresh the previous seed's availability-date placeholders as well.
        legacy_key = key | {"effective_from": date(2026, 12, 10)}
        legacy = db.scalar(select(StampDutyRule).filter_by(**legacy_key))
        if (legacy is not None and legacy is not rule
                and legacy.note == "third-party guide; verify against the state notification"):
            for name in ("duty_pct", "cess_pct", "registration_pct", "registration_cap",
                         "source_notification_url", "source_kind", "needs_signoff", "note"):
                setattr(legacy, name, getattr(rule, name))
        db.flush()
    return len(rows)


def estimate(
    db: Session, *, state_code: str, property_kind: PropertyKind, area_kind: AreaKind,
    buyer_kind: BuyerKind, price: Decimal, rr_value: Decimal | None, on: date,
) -> StampDutyEstimate | None:
    for value in (price, rr_value):
        if value is not None and (not isinstance(value, Decimal) or not value.is_finite() or value < 0):
            raise ValueError("Property amounts must be finite, nonnegative Decimals")
    # 'female' means all buyers on the deed are women; any male co-owner uses 'joint'.
    effective_buyer = "male" if buyer_kind == "female" and property_kind != "residential" else buyer_kind
    rule = db.scalar(select(StampDutyRule).where(
        StampDutyRule.state_code == state_code, StampDutyRule.property_kind == property_kind,
        StampDutyRule.area_kind == area_kind, StampDutyRule.buyer_kind == effective_buyer,
        StampDutyRule.effective_from <= on,
        StampDutyRule.needs_signoff.is_(False),
    ).order_by(StampDutyRule.effective_from.desc()).limit(1))
    if rule is None:
        return None
    base = max(price, rr_value if rr_value is not None else price)
    duty = base * (rule.duty_pct + rule.cess_pct) / Decimal("100")
    registration = base * rule.registration_pct / Decimal("100")
    if rule.registration_cap is not None:
        registration = min(registration, rule.registration_cap)
    return StampDutyEstimate(
        base_value=base, duty_pct=rule.duty_pct, cess_pct=rule.cess_pct, stamp_duty=duty,
        registration_pct=rule.registration_pct, registration_cap=rule.registration_cap,
        registration=registration, total=duty + registration, effective_from=rule.effective_from,
        source_notification_url=rule.source_notification_url, source_kind=rule.source_kind, note=rule.note,
    )


def resolve_amount(prefill: StampDutyEstimate | None, *, override: Decimal | None = None) -> Decimal | None:
    """Preserve a user/fixture's explicit capital cost, including an explicit zero."""
    if override is not None:
        if not isinstance(override, Decimal) or not override.is_finite() or override < 0:
            raise ValueError("Stamp duty override must be a finite, nonnegative Decimal")
        return override
    return prefill.total if prefill is not None else None
