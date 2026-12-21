"""Invented Detailed payload adapter; trxnType is already mapped to our enum."""

import json
from datetime import date
from decimal import Decimal

from app.models.enums import TransactionType
from app.models.folio import normalise_folio_key
from app.services.import_.parser import ParsedInvestor, ParsedScheme, ParseResult, mask_pan
from app.services.import_.people import ParsedPerson
from app.services.import_.source_rows import SourceRow, normalise_row


def _decimal(value: str | int | None) -> Decimal | None:
    return Decimal(value) if value is not None else None


def mfc_result(payload: dict) -> ParseResult:
    investor = payload["investor"]
    start, end = date.fromisoformat(payload["fromDate"]), date.fromisoformat(payload["toDate"])
    schemes, transactions, raw_folios, folio_keys = [], [], [], []
    for folio in payload["folios"]:
        number = normalise_folio_key(folio["folio"])
        folio_keys.append((folio["amc"], number))
        raw_schemes = []
        for scheme in folio["schemes"]:
            rows = []
            for txn in scheme["transactions"]:
                row = normalise_row(SourceRow(
                    folio=number, amc=folio["amc"], scheme_name=scheme["scheme"],
                    isin=scheme.get("isin"), amfi=scheme.get("amfi"), scheme_type=scheme.get("type", "EQUITY"),
                    txn_date=date.fromisoformat(txn["trxnDate"]), txn_type=TransactionType(txn["trxnType"]),
                    description=txn.get("description", txn["trxnType"]), amount=_decimal(txn.get("trxnAmount")),
                    units=_decimal(txn.get("trxnUnits")), nav=_decimal(txn.get("trxnNav")), person_key="p1",
                    external_ref=f"{folio['amcCode']}|{number}|{txn['userTrxnNo']}", route="mfcentral",
                    balance=None, stamp_duty=_decimal(txn.get("stampDuty")), stt=_decimal(txn.get("sttTax")),
                    tds=_decimal(txn.get("totalTax")),
                    amount_includes_stamp_duty=txn.get("amountIncludesStampDuty", False),
                    is_reversal=txn.get("isReversal", False), reverses_ref=txn.get("reversesRef"),
                ))
                rows.append(row)
            transactions.extend(rows)
            schemes.append(ParsedScheme(
                name=scheme["scheme"], isin=scheme.get("isin"), amfi=scheme.get("amfi"),
                scheme_type=scheme.get("type", "EQUITY"), folio=number, amc=folio["amc"],
                transaction_count=len(rows), plan_name_variant="direct", plan_type="direct", person_key="p1",
                open_units=Decimal(scheme.get("open", "0")), close_units=_decimal(scheme.get("closingBalance")),
            ))
            raw_schemes.append({
                "scheme": scheme["scheme"], "isin": scheme.get("isin"), "amfi": scheme.get("amfi"),
                "open": scheme.get("open", "0"), "close": scheme.get("closingBalance"),
                "valuation": scheme.get("valuation", {}),
                "transactions": [{
                    "date": row.txn_date.isoformat(), "type": row.txn_type.name, "description": row.description,
                    "amount": str(row.amount) if row.amount is not None else None,
                    "units": str(row.units) if row.units is not None else None,
                    "nav": str(row.nav) if row.nav is not None else None, "balance": None,
                } for row in rows],
            })
        raw_folios.append({**{key: folio[key] for key in (
            "nomineeStatus", "kycStatus", "email", "taxStatus",
        ) if key in folio}, "folio": number, "amc": folio["amc"], "schemes": raw_schemes})
    pan = investor.get("pan")
    return ParseResult(
        investor=ParsedInvestor(name=investor["name"], email=investor.get("email"), pan=pan, pan_masked=mask_pan(pan)),
        schemes=schemes, transactions=transactions, raw_json=json.dumps({"folios": raw_folios}),
        cas_type="DETAILED", file_type="MFCENTRAL", statement_from=start, statement_to=end,
        people=[ParsedPerson(key="p1", pan=pan, pan_masked=mask_pan(pan), name=investor["name"],
                             name_source="holder_line", needs_name=False, folio_keys=folio_keys, matched_by_name=[])],
    )
