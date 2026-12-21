"""Owner-approved Delhi land rates only; never download or infer colony categories."""
import csv
import sys
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.real_estate_ref import RrRate

SOURCE_URL = 'https://revenue.delhi.gov.in/sites/default/files/revenue/revised_circle-rate-english0001.pdf'
SOURCE_NOTE = 'Delhi Gazette 22/09/2014, revision pending'
# Copy of the owner-checked CSV kept under backend/data so it ships in the image (Docs/ is not copied into it).
DEFAULT_CSV = Path(__file__).resolve().parents[2] / 'data/delhi_circle_rates.csv'


def load(db: Session, path: Path = DEFAULT_CSV, *, fy: str = '2026-27') -> int:
    if not Path(path).is_file():
        raise FileNotFoundError(f'Delhi circle-rate CSV not found at {path}; pass --csv /path/to/file.csv')
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    if not lines or not lines[0].startswith('# OWNER-CHECKED: '):
        raise ValueError('Delhi rates require an OWNER-CHECKED marker at the top')
    date.fromisoformat(lines[0].removeprefix('# OWNER-CHECKED: ').strip())
    records = list(csv.DictReader(StringIO('\n'.join(line for line in lines if not line.startswith('#')))))
    land = [row for row in records if row['table'] == 'Table-1 land']
    if len(land) != 8 or {row['category'] for row in land} != set('ABCDEFGH'):
        raise ValueError('Expected exactly eight Delhi land categories A to H')
    rates = [(row['category'], Decimal(row['rate_residential_per_sqm'])) for row in land]
    if any(not rate.is_finite() or rate <= 0 for _, rate in rates):
        raise ValueError('Delhi rates must be positive finite decimals')
    for category, rate in rates:
        for kind, factor in (('residential', Decimal(1)), ('commercial', Decimal(3))):
            row = db.scalar(select(RrRate).where(RrRate.state_code == 'DL', RrRate.fy == fy,
                RrRate.district == 'Delhi', RrRate.zone_code == category, RrRate.property_kind == kind))
            if row is None:
                row = RrRate(state_code='DL', fy=fy, district='Delhi', zone_code=category, property_kind=kind)
                db.add(row)
            row.zone_label = category
            row.rate = rate * factor
            row.unit = 'sqm'
            row.area_basis = 'plot'
            row.adjustments_json = {'commercial_land_multiplier': '3'} if kind == 'commercial' else {}
            row.source_url = SOURCE_URL
            row.source_note = SOURCE_NOTE
    db.flush()
    return 16


def main() -> None:
    import argparse
    from app.db.session import SessionLocal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=None, help='CSV path (same as --csv)')
    parser.add_argument('--csv', type=Path, default=None)
    parser.add_argument('--fy', default='2026-27')
    args = parser.parse_args()
    with SessionLocal() as db:
        load(db, args.csv or args.path or DEFAULT_CSV, fy=args.fy)
        db.commit()


if __name__ == '__main__':
    main()
