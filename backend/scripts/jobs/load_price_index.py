#!/usr/bin/env python3
"""Load append-only NHB assessment snapshots; never overwrite a vintage."""
import argparse
import calendar
import json
import sys
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from http.cookiejar import CookieJar
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.price_index import PriceIndexSeries

HOME = "https://residex.nhbonline.org.in/"
FORM = {"reporttype": "CITY", "lookup": "BOTH_INDEX", "pincode": "0", "wardid": "0",
        "pricemtdid": "2", "locid": "0", "chkbefore1718": "1"}
Post = Callable[[str, dict[str, str]], dict[str, Any]]


class PortalClient:
    def __init__(self):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        self.headers = {"User-Agent": "Mozilla/5.0 Unifolio price-index loader"}
        with self.opener.open(Request(HOME, headers=self.headers), timeout=60) as response:
            response.read()

    def post(self, url: str, data: dict[str, str]) -> dict[str, Any]:
        headers = {**self.headers, "Content-Type": "application/x-www-form-urlencoded"}
        with self.opener.open(Request(url, data=urlencode(data).encode("ascii"), headers=headers), timeout=60) as response:
            return json.loads(response.read(), parse_float=Decimal)


def _quarter(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%d", "%b %Y", "%B %Y"):
        try:
            parsed = datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
        if parsed.month not in (3, 6, 9, 12):
            return None
        end = date(parsed.year, parsed.month, calendar.monthrange(parsed.year, parsed.month)[1])
        return end if fmt != "%Y-%m-%d" or parsed == end else None
    return None


def _records(payload: object) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        if "HFC_INDEX" in payload:
            return [payload]
        return [row for value in payload.values() for row in _records(value)]
    if isinstance(payload, list):
        return [row for value in payload for row in _records(value)]
    return []


def _cells(payload: dict[str, Any]) -> dict[date, Decimal]:
    records = _records(payload)
    if not records:
        raise ValueError("schema change: assessment rows missing")
    cells = {}
    for record in records:
        dates = {parsed for value in record.values() if (parsed := _quarter(value)) is not None}
        if len(dates) != 1:
            raise ValueError("schema change: one unambiguous quarter label required")
        period = dates.pop()
        raw = record["HFC_INDEX"]
        if isinstance(raw, (float, bool)):
            raise ValueError("schema change: index must be an exact decimal")
        value = Decimal(str(raw))
        if not value.is_finite() or value <= 0 or period in cells:
            raise ValueError("schema change: invalid or duplicate index cell")
        cells[period] = value
    periods = sorted(cells)
    for left, right in zip(periods, periods[1:]):
        if (right.year - left.year) * 12 + right.month - left.month != 3:
            raise ValueError("missing quarter in assessment series")
    return cells


def _json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def load(db: Session, *, cities: dict[str, str], vintage: date, post: Post,
         expected_quarter: date | None = None) -> int:
    snapshots = []
    try:
        if not cities:
            raise ValueError("no index cities configured")
        for geo_code, geo_name in cities.items():
            for base in ("BY2013", "BY2018", "BY2024"):
                url = f"{HOME}Dashboard{base}/Get_NHBResiCersai_PriceTrend"
                payload = post(url, {**FORM, "cityid": geo_code})
                cells = _cells(payload)
                if base == "BY2024":
                    if expected_quarter is not None and max(cells) < expected_quarter:
                        raise ValueError("missing latest published quarter")
                    if (vintage - max(cells)).days > 180:
                        raise ValueError("missing new quarter: newest index is stale")
                snapshots.append((geo_code, geo_name, base, url, payload, cells))
    except Exception as exc:
        # Do not echo response bodies, cookies or transport exception text.
        print(f"PRICE_INDEX_ALERT fetch_or_schema_or_missing_quarter error={type(exc).__name__}")
        raise ValueError("NHB snapshot validation failed") from exc

    pending = []
    for geo_code, geo_name, base, url, payload, cells in snapshots:
        code = f"NHB_{base}_ASSESS"
        previous = db.scalars(select(PriceIndexSeries).where(
            PriceIndexSeries.index_code == code, PriceIndexSeries.geo_code == geo_code,
        ).order_by(PriceIndexSeries.vintage)).all()
        latest = {row.period_end: row for row in previous}
        if not set(latest).issubset(cells):
            print("PRICE_INDEX_ALERT missing_previously_loaded_quarter")
            raise ValueError("NHB snapshot omitted previously published quarters")
        existing = {(row.period_end, row.vintage): row for row in previous}
        for period, value in cells.items():
            if period in latest and latest[period].value == value:
                continue
            if (period, vintage) in existing or (period in latest and latest[period].vintage > vintage):
                print("PRICE_INDEX_ALERT conflicting_or_out_of_order_vintage")
                raise ValueError("NHB vintage must preserve the existing snapshot")
            pending.append(PriceIndexSeries(index_code=code, geo_code=geo_code, geo_name=geo_name,
                geo_level="city", period_end=period, vintage=vintage, value=value, base_period=base,
                is_provisional=False, source_url=url, raw_payload={}))
    # Retain all three portal responses once for each city/vintage. Other cells
    # point at that row by the existing primary key, so no schema change is needed.
    for geo_code in cities:
        city_rows = [row for row in pending if row.geo_code == geo_code]
        if not city_rows:
            continue
        prior_snapshot = db.scalar(select(PriceIndexSeries).where(
            PriceIndexSeries.geo_code == geo_code, PriceIndexSeries.vintage == vintage).limit(1))
        if prior_snapshot is not None:
            print("PRICE_INDEX_ALERT conflicting_or_out_of_order_vintage")
            raise ValueError("NHB vintage must preserve the existing city snapshot")
        head = city_rows[0]
        reference = {'index_code': head.index_code, 'geo_code': geo_code,
                     'period_end': head.period_end.isoformat(), 'vintage': vintage.isoformat()}
        head.raw_payload = {'snapshots': {base: _json_safe(payload)
            for city, _, base, _, payload, _ in snapshots if city == geo_code}}
        for row in city_rows[1:]:
            row.raw_payload = {'snapshot_ref': reference}
    db.add_all(pending)
    db.flush()
    return len(pending)


def expected_quarter(on: date) -> date:
    """Latest completed quarter allowing 90 days for publication; CLI can override."""
    cutoff = on - timedelta(days=90)
    month = ((cutoff.month - 1) // 3 + 1) * 3
    end = date(cutoff.year, month, calendar.monthrange(cutoff.year, month)[1])
    if end > cutoff:
        start_month = month - 2
        end = date(cutoff.year, start_month, 1) - timedelta(days=1)
    return end


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load NHB price-index snapshots.")
    parser.add_argument("--city", nargs=2, action="append", required=True, metavar=("CODE", "NAME"),
                        help="City ID and name from /ApplicationUtilities/GetAllCity; repeat per city.")
    parser.add_argument('--expected-quarter', type=date.fromisoformat,
                        help='Latest expected published quarter end (YYYY-MM-DD).')
    args = parser.parse_args(argv)
    try:
        client = PortalClient()
        with SessionLocal() as db:
            inserted = load(db, cities=dict(args.city),
                vintage=datetime.now(ZoneInfo("Asia/Kolkata")).date(), post=client.post,
                expected_quarter=args.expected_quarter or expected_quarter(datetime.now(ZoneInfo("Asia/Kolkata")).date()))
            db.commit()
        print(f"price-index-quarterly inserted={inserted}")
        return 0
    except Exception:
        print("PRICE_INDEX_ALERT price_index_quarterly_failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
