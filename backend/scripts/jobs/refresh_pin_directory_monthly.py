"""Load an operator-supplied India Post CSV; never download from a portal."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.real_estate_ref import PinDirectory

DATA = Path(__file__).resolve().parents[2] / "data"
STATE_CODES = {
    "ANDAMAN AND NICOBAR ISLANDS": "AN", "ANDHRA PRADESH": "AP", "ARUNACHAL PRADESH": "AR",
    "ASSAM": "AS", "BIHAR": "BR", "CHANDIGARH": "CH", "CHHATTISGARH": "CG",
    "DADRA AND NAGAR HAVELI AND DAMAN AND DIU": "DN", "DADRA AND NAGAR HAVELI": "DN",
    "DAMAN AND DIU": "DN", "DELHI": "DL", "GOA": "GA", "GUJARAT": "GJ",
    "HARYANA": "HR", "HIMACHAL PRADESH": "HP", "JAMMU AND KASHMIR": "JK",
    "JHARKHAND": "JH", "KARNATAKA": "KA", "KERALA": "KL", "LADAKH": "LA",
    "LAKSHADWEEP": "LD", "MADHYA PRADESH": "MP", "MAHARASHTRA": "MH", "MANIPUR": "MN",
    "MEGHALAYA": "ML", "MIZORAM": "MZ", "NAGALAND": "NL", "ODISHA": "OD", "ORISSA": "OD",
    "PUDUCHERRY": "PY", "PONDICHERRY": "PY", "PUNJAB": "PB", "RAJASTHAN": "RJ",
    "SIKKIM": "SK", "TAMIL NADU": "TN", "TELANGANA": "TS", "TRIPURA": "TR",
    "UTTAR PRADESH": "UP", "UTTARAKHAND": "UK", "WEST BENGAL": "WB",
}


def _coordinate(value: str | None, limit: int) -> Decimal | None:
    if not value or value.strip().lower() in {"na", "n/a", "nan", "null", "not available"}:
        return None
    number = Decimal(value)
    if not number.is_finite() or abs(number) > limit:
        raise ValueError("Invalid PIN directory coordinate")
    return number


def load_csv(db: Session, path: Path, *, mapping_path: Path | None = None) -> int:
    mapping = json.loads((mapping_path or DATA / "pin_index_city_map.json").read_text(encoding="utf-8"))
    records: dict[tuple[str, str], dict[str, object]] = {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        headers = {re.sub(r"[^a-z0-9]", "", key.lower()) for key in reader.fieldnames or []}
        if not {"pincode", "officename", "officetype", "district", "statename"} <= headers:
            raise ValueError("Missing India Post CSV columns")
        for raw in reader:
            row = {re.sub(r"[^a-z0-9]", "", key.lower()): (value or "").strip() for key, value in raw.items() if key}
            pin, name = row["pincode"], row["officename"]
            if not re.fullmatch(r"[1-9][0-9]{5}", pin) or not name:
                raise ValueError("Invalid PIN or office name")
            state = STATE_CODES.get(row["statename"].upper())
            if not state or not row["district"] or not row["officetype"]:
                raise ValueError("Unknown state or missing PIN district/office type")
            try:
                lat = _coordinate(row.get("latitude"), 90)
                lng = _coordinate(row.get("longitude"), 180)
            except InvalidOperation as exc:
                raise ValueError("Invalid PIN directory coordinate") from exc
            records[pin, name] = dict(
                pin=pin, office_name=name, office_type=row["officetype"], district=row["district"],
                state_code=state, lat=lat, lng=lng,
                lgd_district_code=row.get("lgddistrictcode") or None,
                lgd_subdistrict_code=row.get("lgdsubdistrictcode") or None,
                index_geo_code=mapping.get(state, {}).get(row["district"].upper(), mapping["unmapped"]),
            )
    if not records:
        raise ValueError("Empty India Post CSV")
    dialect = db.get_bind().dialect.name
    insert = {"sqlite": sqlite_insert, "postgresql": pg_insert}.get(dialect)
    if insert is None:
        raise ValueError("PIN loader requires SQLite or PostgreSQL")
    values = list(records.values())
    for offset in range(0, len(values), 80):
        stmt = insert(PinDirectory).values(values[offset:offset + 80])
        stmt = stmt.on_conflict_do_update(
            index_elements=["pin", "office_name"],
            set_={column.name: getattr(stmt.excluded, column.name) for column in PinDirectory.__table__.columns if not column.primary_key},
        )
        db.execute(stmt)
    db.flush()
    db.expire_all()
    return len(values)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DATA / "pin_directory.csv")
    args = parser.parse_args()
    if not args.csv.is_file():
        # No operator CSV has been supplied yet: the table stays empty until seeded. Not a failure,
        # so the monthly cron stays quiet instead of emailing a false alarm.
        print(f"INFO pin-directory-monthly: no CSV at {args.csv}; nothing loaded (operator seeds the file or passes --csv)")
        return 0
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        try:
            count = load_csv(db, args.csv)
            db.commit()
        except Exception:
            db.rollback()
            raise
    print(f"pin-directory-monthly: loaded {count} offices; India Post via data.gov.in, GODL-India")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
