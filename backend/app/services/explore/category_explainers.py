"""Versioned category explanations with the approved file as a fallback."""
import json
import logging
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.services.admin import content
from app.services.admin.audit import audit_system
from app.services.explore.category_groups import _normalise


class Explainer(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True, str_min_length=1)
    key: str
    title: str
    invests: str
    drivers: str
    risks: str
    horizon: str
    costs: str
    body: str
    version: int
    reviewed_on: date


@lru_cache(maxsize=1)
def seed_entries() -> tuple[dict, ...]:
    path = Path(__file__).resolve().parents[2] / "content/explore_category_explainers.json"
    return tuple(json.loads(path.read_text(encoding="utf-8"))["categories"])


def seed_category_explainers(db: Session, *, now: datetime | None = None) -> list[str]:
    creator = db.scalar(select(AdminUser.id).where(
        AdminUser.role == "owner", AdminUser.status.in_(("active", "invited")))
        .order_by(AdminUser.created_at, AdminUser.id).limit(1))
    if creator is None:
        return []
    when = now or datetime.now(timezone.utc)
    when = when.replace(tzinfo=timezone.utc) if when.tzinfo is None else when.astimezone(timezone.utc)
    created = []
    for entry in seed_entries():
        key = f"explore_category:{entry['key']}"
        if db.scalar(select(ContentVersion.id).where(
                ContentVersion.kind == "tutorial", ContentVersion.key == key).limit(1)) is not None:
            continue
        row = content._insert(db, None, created_by=creator, kind="tutorial", key=key,
                              body=entry, effective_from=date.fromisoformat(entry["reviewed_on"]),
                              reason="Seed Explore category explainer, drafted 7 Dec 2026", needs_legal_ok=False)
        row.status, row.approved_by, row.published_at = "published", creator, when
        db.flush()
        audit_system(db, "content.publish", str(row.id), reason="Seed Explore category explainer")
        created.append(key)
    return created


_ALIASES = {
    "elss": "elss",
    "balanced advantage": "balanced-advantage",
    "dynamic asset allocation or balanced advantage": "balanced-advantage",
    "childrens fund childrens": "childrens",
    "childrens fund childrens fund": "childrens",
    "gilt with 10 year constant duration": "gilt-10-year-constant-duration",
    "fof overseas": "fof-overseas", "fofs overseas": "fof-overseas",
    "fof domestic": "fof-domestic", "fofs domestic": "fof-domestic",
}


def explainer_slug(category_key: str | None, category_raw: str | None) -> str | None:
    entries = seed_entries()
    key = (category_key or "").strip().lower().replace("_", "-")
    if key in {entry["key"] for entry in entries}:
        return key
    raw = _normalise(category_raw or "")
    for entry in entries:
        if raw == _normalise(entry["title"]):
            return entry["key"]
    if raw in _ALIASES:
        return _ALIASES[raw]
    if raw.startswith("index funds"):
        return "index-funds"
    if raw.startswith("exchange traded funds") or raw.endswith((" etf", " etfs")):
        if "gold" in raw.split():
            return "gold-etf"
        if "silver" in raw.split():
            return None
        return "other-etfs"
    if raw.startswith(("fund of funds scheme domestic", "fund of funds domestic")):
        return "fof-domestic"
    if raw.startswith(("overseas fund of funds", "fund of funds overseas")):
        return "fof-overseas"
    return None


def explainer_for(db: Session, category_key: str | None, category_raw: str | None, *, on: date) -> Explainer | None:
    slug = explainer_slug(category_key, category_raw)
    if slug is None:
        return None
    key = f"explore_category:{slug}"
    row = content.current(db, "tutorial", key, on=on)
    if row is not None:
        try:
            body = dict(row.body, version=row.version) if isinstance(row.body, dict) else row.body
            return Explainer.model_validate(body)
        except ValidationError as exc:
            logging.getLogger(__name__).warning("%s: %s", key, type(exc).__name__)
    return Explainer.model_validate(next(entry for entry in seed_entries() if entry["key"] == slug))
