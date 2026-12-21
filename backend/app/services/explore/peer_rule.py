"""Shared peer eligibility and one representative per fund and plan."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.settings import get_setting

PeerFlag = Literal["not_ranked", "small_peer_group", "none"]


@dataclass(frozen=True)
class PoolRow:
    scheme_id: UUID
    amfi_code: str | None
    fund_key: str
    plan_type: str
    option_kind: str
    nav_date: date | None
    history_days: int
    is_legacy_class: bool


def peer_minimum(db: Session, on: date | None = None) -> int:
    return get_setting(db, "debt.peer_min_funds", 6, on=on)


def peer_flag(n_funds: int, *, db: Session | None = None, on: date | None = None,
              minimum: int | None = None) -> PeerFlag:
    if minimum is not None:
        if n_funds < minimum:
            return "not_ranked"
        return "small_peer_group" if n_funds < 10 else "none"
    if db is None:
        with SessionLocal() as session:
            return peer_flag(n_funds, db=session, on=on)
    return peer_flag(n_funds, minimum=peer_minimum(db, on))


def pick_pool_rows(rows: Sequence[PoolRow]) -> list[PoolRow]:
    picked: dict[tuple[str, str], PoolRow] = {}
    for row in rows:
        if row.is_legacy_class:
            continue
        key = (row.fund_key, row.plan_type)
        previous = picked.get(key)
        if previous is None or (row.nav_date or date.min, row.history_days) > (
            previous.nav_date or date.min, previous.history_days
        ):
            picked[key] = row
    return list(picked.values())
