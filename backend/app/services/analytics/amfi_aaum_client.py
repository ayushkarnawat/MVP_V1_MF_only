"""AMFI scheme-wise AAUM (Average AUM) bulk ingestion.

This is ingestion infrastructure for PRD-04 FR-4 (category-average
weighting, built in a later Phase 4 step) — front-loaded now per the
design doc's confirmed build order, which groups "AMFI TER + AAUM
integrations" into one step. It is **not** consumed by FR-10/FR-11 (see
the design doc's "Two distinct meanings of AUM-weighted" note — the
user's own portfolio TER is weighted by the user's holding value, not by
a fund's platform-wide AAUM).

**Verification caveat (updated 2026-09-10, live staging run).** The
original design-research note (2026-08-10) claiming the financial-years
endpoint returns `{"data":[{"id":..,"financial_year":".."}]}` did not
match a live fetch on 2026-09-10: `data` is actually a `"[21]{schema}\n
value,id\n..."` CSV-style string, not a JSON array — see `_parse_years_csv`.
The periods endpoint's shape is now confirmed too: `data` is a single
object `{"financial_year": .., "periods": [{"id":.., "period":..}, ...]}`,
not a flat list — the `periods` key must be unwrapped explicitly. Also
confirmed live: AMFI's `id` counts *down* from the most recent entry
(`id: 1` = the current financial year / most recent period in a year;
higher `id` = further in the past) — the opposite of the `max()` this
module originally used to pick "latest", which was a silent bug (always
returned the *oldest* year/period, never crashed). `_most_recent_by_id`
now uses `min()` accordingly. Every failure mode here (missing years/
periods, an unrecognized period label, no scheme matches) still degrades
to "nothing ingested this run" rather than a wrong value.
"""

from __future__ import annotations

import re
import uuid
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

import httpx

from app.services.source_watch.hooks import client_hooks
from sqlalchemy.orm import Session

from app.db.session import commit_off_loop
from app.models.reference import Scheme, SchemeAaum

AMFI_AAUM_BASE = "https://www.amfiindia.com/api/average-aum-schemewise"
_AAUM_VALUE_FIELD = "ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas"


def _parse_years_csv(raw: str) -> list[dict]:
    """`data` is a `"[count]{financial_year:string,id:int}\\nvalue,id\\n..."`
    string, not JSON — split on the last comma per line since the label
    itself ("April 2026 - March 2027") contains no comma but could in
    principle, so rpartition is the safe direction to split from."""
    lines = raw.strip().splitlines()
    years = []
    for line in lines[1:]:  # skip the "[count]{schema}" header line
        financial_year, _, id_str = line.rpartition(",")
        if financial_year and id_str.strip().lstrip("-").isdigit():
            years.append({"financial_year": financial_year, "id": int(id_str)})
    return years


async def _fetch_financial_years() -> list[dict]:
    async with httpx.AsyncClient(event_hooks=client_hooks("amfi_aaum"), timeout=30.0) as client:
        resp = await client.get(AMFI_AAUM_BASE, params={"strType": "Typewise", "MF_ID": 0})
        resp.raise_for_status()
        raw = resp.json().get("data", "")
    return _parse_years_csv(raw) if isinstance(raw, str) else (raw or [])


async def _fetch_periods(fy_id: int) -> list[dict]:
    async with httpx.AsyncClient(event_hooks=client_hooks("amfi_aaum"), timeout=30.0) as client:
        resp = await client.get(AMFI_AAUM_BASE, params={"strType": "Typewise", "MF_ID": 0, "fyId": fy_id})
        resp.raise_for_status()
        data = resp.json().get("data", {})
    return data.get("periods", []) if isinstance(data, dict) else []


async def _fetch_aaum_rows(fy_id: int, period_id: int) -> list[dict]:
    async with httpx.AsyncClient(event_hooks=client_hooks("amfi_aaum"), timeout=30.0) as client:
        resp = await client.get(
            AMFI_AAUM_BASE, params={"strType": "Typewise", "MF_ID": 0, "fyId": fy_id, "periodId": period_id}
        )
        resp.raise_for_status()
        payload = resp.json()

    # Rows are "grouped by AMC" per the design doc — flatten to a single
    # scheme-row list regardless of whether the payload is already flat or
    # AMC-grouped, so this function tolerates either shape without
    # stacking a second unverified assumption on top of the periods one.
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    rows: list[dict] = []
    for entry in data or []:
        if not isinstance(entry, dict):
            continue
        if "schemes" in entry and "AMFI_Code" not in entry:
            rows.extend(entry["schemes"])
        else:
            rows.append(entry)
    return rows


def _most_recent_by_id(items: list[dict]) -> dict | None:
    # AMFI's id counts down from the most recent entry (id 1 = newest) —
    # the opposite of a typical auto-increment id, confirmed via live fetch.
    return min(items, key=lambda item: item["id"]) if items else None


def _period_end_date(period: dict) -> date | None:
    """Best-effort parse of a period's ending month from its label — see
    module docstring's verification caveat. Returns None (caller skips
    ingestion for this run) rather than guessing on an unrecognized
    shape."""
    label = (period.get("period") or period.get("text") or period.get("name") or "").strip()
    match = re.search(r"([A-Za-z]+)\s+(\d{4})$", label)
    if not match:
        return None
    month_name, year_str = match.groups()
    for fmt in ("%B", "%b"):
        try:
            month = datetime.strptime(month_name, fmt).month
            break
        except ValueError:
            continue
    else:
        return None
    year = int(year_str)
    return date(year, month, monthrange(year, month)[1])


def _extract_aaum_value(row: dict) -> Decimal | None:
    nested = row.get("AverageAumForTheMonth")
    value = nested.get(_AAUM_VALUE_FIELD) if isinstance(nested, dict) else None
    if value in (None, ""):
        return None
    return Decimal(str(value))


def _upsert_scheme_aaum(db: Session, scheme_id: uuid.UUID, reference_period: date, aaum_value: Decimal) -> None:
    existing = db.get(SchemeAaum, (scheme_id, reference_period))
    if existing is not None:
        existing.aaum_value = aaum_value
    else:
        db.add(SchemeAaum(scheme_id=scheme_id, reference_period=reference_period, aaum_value=aaum_value))


@dataclass(frozen=True)
class AaumResult:
    saved: int
    quarter_end: date | None
    reason: str | None


async def refresh_aaum_data(db: Session) -> AaumResult:
    """Fetch the latest financial year's latest period's scheme-wise AAUM
    and upsert `scheme_aaum` for every locally-known scheme matched
    directly by `AMFI_Code`. Return the count and a reason when nothing was saved."""
    try:
        years = await _fetch_financial_years()
        latest_year = _most_recent_by_id(years)
        if latest_year is None:
            return AaumResult(0, None, "no financial years returned")
        latest_period = _most_recent_by_id(await _fetch_periods(latest_year["id"]))
        if latest_period is None and len(years) > 1:
            # A new financial year can be listed before its first quarter is out: read the year before it.
            latest_year = _most_recent_by_id([year for year in years if year is not latest_year])
            latest_period = _most_recent_by_id(await _fetch_periods(latest_year["id"]))
        if latest_period is None:
            return AaumResult(0, None, "no periods returned")
        rows = await _fetch_aaum_rows(latest_year["id"], latest_period["id"])
    except httpx.HTTPError:
        return AaumResult(0, None, "could not read AMFI fund sizes")

    reference_period = _period_end_date(latest_period)
    if reference_period is None:
        return AaumResult(0, None, "could not read the quarter end")

    if not rows:
        return AaumResult(0, reference_period, "no rows returned")
    if not any("AMFI_Code" in row for row in rows):
        return AaumResult(0, reference_period, f"{len(rows)} rows, none with the field AMFI_Code")

    local_by_code = {s.amfi_code: s for s in db.query(Scheme).all()}
    saved = 0
    for row in rows:
        scheme = local_by_code.get(str(row.get("AMFI_Code") or ""))
        if scheme is None:
            continue
        aaum_value = _extract_aaum_value(row)
        if aaum_value is None:
            continue
        _upsert_scheme_aaum(db, scheme.id, reference_period, aaum_value)
        saved += 1

    await commit_off_loop(db)
    return AaumResult(saved, reference_period, None if saved else "no rows matched a saved fund with a fund size")
