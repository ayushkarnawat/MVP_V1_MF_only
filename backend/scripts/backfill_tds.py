"""Restore TDS from confirmed imports' retained parser output. Run --dry-run first."""
import argparse
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio, normalise_folio_key
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.import_.confirm_people import _write_tds
from app.services.import_.parser import NormalizedTransaction, parse_statement_date


@dataclass(frozen=True)
class BackfillResult:
    imports_read: int
    rows_added: int
    rows_linked: int


def run(db: Session, *, dry_run: bool) -> BackfillResult:
    savepoint = db.begin_nested()
    try:
        before_rows = db.query(Transaction).filter_by(type=TransactionType.TDS).count()
        before_links = db.query(TransactionImport).join(Transaction,
            (Transaction.id == TransactionImport.transaction_id)
            & (Transaction.date == TransactionImport.transaction_date)
        ).filter(Transaction.type == TransactionType.TDS).count()
        imports_read = 0
        for imp in db.query(Import).filter_by(status=ImportStatus.CONFIRMED).order_by(Import.uploaded_at, Import.id):
            raw = imp.raw_parser_output
            if not isinstance(raw, dict):
                continue
            imports_read += 1
            for raw_folio in raw.get('folios', []):
                for raw_scheme in raw_folio.get('schemes', []):
                    candidates = db.query(Folio).join(Scheme, Scheme.id == Folio.scheme_id).filter(
                        Folio.household_member_id == imp.household_member_id,
                        Folio.folio_key == normalise_folio_key(raw_folio['folio']),
                        Scheme.amc_name == raw_folio['amc'],
                    )
                    if raw_scheme.get('isin'):
                        candidates = candidates.filter((Scheme.isin == raw_scheme['isin'])
                                                       | (Scheme.isin_reinvest == raw_scheme['isin']))
                    elif raw_scheme.get('amfi'):
                        candidates = candidates.filter(Scheme.amfi_code == str(raw_scheme['amfi']))
                    else:
                        candidates = candidates.filter(Scheme.name == raw_scheme.get('scheme'))
                    folios = candidates.all()
                    if len(folios) != 1:
                        continue
                    for row in raw_scheme.get('transactions', []):
                        value = row.get('amount') if row.get('type', '').upper() in ('TDS_TAX', 'TDS') else row.get('tds')
                        on = parse_statement_date(row.get('date'))
                        if value is None or on is None:
                            continue
                        norm = NormalizedTransaction(
                            folio=raw_folio['folio'], amc=raw_folio['amc'], scheme_name=raw_scheme.get('scheme', ''),
                            isin=raw_scheme.get('isin'), amfi=raw_scheme.get('amfi'), scheme_type=None,
                            txn_date=on, txn_type=TransactionType.TDS, description='TDS',
                            amount=None, units=None, nav=None, tds=Decimal(str(value)),
                        )
                        _write_tds(db, folios[0], norm, imp)
        added = db.query(Transaction).filter_by(type=TransactionType.TDS).count() - before_rows
        linked = db.query(TransactionImport).join(Transaction,
            (Transaction.id == TransactionImport.transaction_id)
            & (Transaction.date == TransactionImport.transaction_date)
        ).filter(Transaction.type == TransactionType.TDS).count() - before_links - added
        result = BackfillResult(imports_read, added, linked)
        if dry_run:
            savepoint.rollback()
        else:
            savepoint.commit()
        return result
    except BaseException:
        savepoint.rollback()
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    with SessionLocal() as db:
        result = run(db, dry_run=args.dry_run)
        if not args.dry_run:
            db.commit()
        print(f'imports_read={result.imports_read} rows_added={result.rows_added} rows_linked={result.rows_linked}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
