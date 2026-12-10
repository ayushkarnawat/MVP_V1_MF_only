#!/usr/bin/env python3
"""Seed reviewed SGB tranches from the frozen RBI/NSE CSV, without network access."""
import argparse
import csv
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import SgbSeries
from app.services.gold.sgb_schedule import add_months, derived_tranches, interest_dates

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "sgb_series.csv"
# All prices/windows reviewed: 2026-12-10-sgb-flagged-cells-review.md, evening addendum.
REVIEWED_TRANCHES = frozenset(str(number) for number in range(1, 68))
# These dates were confirmed after extraction; the frozen CSV retains its N flags.
CONFIRMED_ISSUE_DATES = {
    "1": date(2015, 11, 30), "2": date(2016, 2, 8),
    "60": date(2022, 6, 28), "61": date(2022, 8, 30), "67": date(2024, 2, 21),
}


class UnconfirmedTranche(ValueError):
    pass


def _decimal(value: str) -> Decimal:
    result = Decimal(value)
    if not result.is_finite() or result <= 0:
        raise ValueError("Expected a positive finite value")
    return result


def read_series(path: Path = CSV_PATH) -> list[SgbSeries]:
    result = []
    codes, isins = set(), set()
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(line for line in stream if not line.startswith("#")):
            code = row.get("tranche_no", "").strip()
            try:
                if code not in REVIEWED_TRANCHES:
                    raise ValueError("Price and window have not been reviewed")
                price = _decimal(row["issue_price_inr_per_g"])
                sub_open = date.fromisoformat(row["sub_open"])
                sub_close = date.fromisoformat(row["sub_close"])
                flag = row["issue_date_confirmed_by_redemption_pr"].strip().split(" ")[0]  # draft has "Y (manual read)" variants
                if flag not in {"Y", "N"}:
                    raise ValueError("Missing issue-date confirmation flag")
                issue = date.fromisoformat(row["issue_date"])
                derived = flag == "N" and code not in CONFIRMED_ISSUE_DATES
                if code in CONFIRMED_ISSUE_DATES and flag == "N":
                    issue = CONFIRMED_ISSUE_DATES[code]
                if not sub_open <= sub_close < issue:
                    raise ValueError("Invalid subscription window")
                if derived and not 3 <= (issue - sub_close).days <= 8:
                    raise ValueError("Derived issue date must be 3 to 8 days after subscription closes")
                isin = row["isin"].strip()
                if len(isin) != 12 or not row["series_name"].strip() or not row["source_urls"].strip():
                    raise ValueError("Missing tranche identity or source")
                if code in codes or isin in isins:
                    raise ValueError("Duplicate tranche or ISIN")
                codes.add(code)
                isins.add(isin)
                maturity = add_months(issue, 96)
                result.append(SgbSeries(
                    name=row["series_name"], tranche_code=code, isin=isin,
                    subscription_from=sub_open, subscription_to=sub_close,
                    issue_date=issue, issue_date_derived=derived, issue_price=price,
                    online_price=_decimal(row["online_price_inr_per_g"]) if row["online_price_inr_per_g"] else None,
                    rate_pct=_decimal(row["interest_rate_pct"]), maturity_date=maturity,
                    first_premature_date=add_months(issue, 60),
                    interest_dates=[day.isoformat() for day in interest_dates(issue, maturity)],
                    source_url=row["source_urls"],
                ))
            except (KeyError, ValueError, InvalidOperation) as exc:
                raise UnconfirmedTranche(f"Tranche {code}: {exc}") from exc
    return result


def load(db: Session, path: Path = CSV_PATH, *, on: date | None = None) -> int:
    candidates = read_series(path)  # Validate the whole file before any writes.
    today = on if on is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date()
    changed = 0
    for candidate in candidates:
        current = db.scalar(select(SgbSeries).where(SgbSeries.tranche_code == candidate.tranche_code))
        if current is not None and not current.issue_date_derived and candidate.issue_date_derived:
            candidate.issue_date = current.issue_date
            candidate.issue_date_derived = False
            candidate.maturity_date = add_months(current.issue_date, 96)
            candidate.first_premature_date = add_months(current.issue_date, 60)
            candidate.interest_dates = [day.isoformat() for day in interest_dates(current.issue_date, candidate.maturity_date)]
        candidate.is_active = candidate.maturity_date > today
        if current is None:
            db.add(candidate)
            changed += 1
        else:
            fields = [column.name for column in SgbSeries.__table__.columns if column.name != "id"]
            if any(getattr(current, key) != getattr(candidate, key) for key in fields):
                for key in fields:
                    setattr(current, key, getattr(candidate, key))
                changed += 1
    db.flush()
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=CSV_PATH)
    args = parser.parse_args(argv)
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        changed = load(db, args.csv)
        db.commit()
    print(f"SGB series: {changed} changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
