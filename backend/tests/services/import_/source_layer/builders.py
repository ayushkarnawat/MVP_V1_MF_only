"""Invented statements for the shared source layer tests."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import uuid
from collections.abc import Callable, Sequence
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch
from pathlib import Path
from typing import Literal

from sqlalchemy.orm import Session

from app.models.enums import PlanNameVariant, Relationship, SchemePlanType, TransactionType
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.import_.parser import NormalizedTransaction, ParsedInvestor, ParsedScheme, ParseResult
from app.services.import_.people import ParsedPerson, folio_key
from app.services.import_.schemas import ImportConfirmResponse, PersonConfirmation
from app.services.import_.facts import FactDraft
from app.services.import_.coverage_gap import UNIT_INFLOW_TYPES, UNIT_OUTFLOW_TYPES

SCHEME_NAME = "Alpha Flexi Cap Fund - Direct Plan - Growth"
AMC = "Alpha Mutual Fund"
Row = tuple[date, str] | tuple[date, str, str]


def make_member(db: Session, name: str = "Rahul") -> HouseholdMember:
    user = User(id=uuid.uuid4(), phone_number=f"+91{uuid.uuid4().int % 10**10:010d}",
                created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name=name,
                             relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    db.add(member)
    db.commit()
    return member


def cas_statement(
    *, start: date, end: date, rows: Sequence[Row] = (), open_units: str = "0",
    cost: str = "0", close_units: str | None = None, folio: str = "1001/1",
    facts: dict | None = None,
) -> ParseResult:
    transactions = [NormalizedTransaction(
        folio=folio, amc=AMC, scheme_name=SCHEME_NAME, isin="INF900A01010", amfi="900001",
        scheme_type="EQUITY", txn_date=row[0], txn_type=TransactionType.PURCHASE,
        description="Purchase", amount=Decimal(row[1]) * Decimal("50"), units=Decimal(row[1]),
        nav=Decimal("50"), person_key="p1", balance=Decimal(row[2]) if len(row) == 3 else None,
    ) for row in rows]
    closing = (Decimal(close_units) if close_units is not None else
               Decimal(open_units) + sum((t.units for t in transactions), Decimal("0")))
    scheme = ParsedScheme(
        name=SCHEME_NAME, isin="INF900A01010", amfi="900001", scheme_type="EQUITY",
        folio=folio, amc=AMC, transaction_count=len(rows), plan_name_variant="direct",
        plan_type="direct", person_key="p1", open_units=Decimal(open_units), close_units=closing,
        valuation_cost=Decimal(cost), valuation_nav=Decimal("50"), valuation_date=end,
    )
    entry = {
        "scheme": SCHEME_NAME, "isin": scheme.isin, "amfi": scheme.amfi,
        "open": open_units, "close": str(closing),
        "valuation": {"cost": cost, "nav": "50", "date": end.isoformat()},
        "transactions": [{"date": t.txn_date.isoformat(), "type": "PURCHASE",
                          "description": t.description, "amount": str(t.amount),
                          "units": str(t.units), "nav": str(t.nav),
                          "balance": str(t.balance) if t.balance is not None else None}
                         for t in transactions],
    }
    if facts is not None:
        entry["facts"] = facts
    return ParseResult(
        investor=ParsedInvestor(name="Rahul", email=None, pan_masked=None), schemes=[scheme],
        transactions=transactions, raw_json=json.dumps({"folios": [{
            "folio": folio, "amc": AMC, "schemes": [entry],
        }]}), cas_type="DETAILED", file_type="FileType.CAMS", statement_from=start, statement_to=end,
        people=[ParsedPerson(key="p1", pan=None, pan_masked=None, name="Rahul",
                             name_source="holder_line", needs_name=False,
                             folio_keys=[(AMC, folio_key(folio))], matched_by_name=[])],
    )


def upload(db: Session, member: HouseholdMember, result: ParseResult) -> ImportConfirmResponse:
    from app.services.import_.confirm_people import confirm_people_import
    from app.services.import_.service import start_import_session

    for parsed in result.schemes:
        if parsed.amfi and db.query(Scheme).filter_by(amfi_code=parsed.amfi).first() is None:
            db.add(Scheme(amfi_code=parsed.amfi, isin=parsed.isin, name=parsed.name,
                          base_name=parsed.name.split(" - ")[0], amc_name=parsed.amc,
                          sebi_category="Equity Scheme - Flexi Cap Fund",
                          plan_type=SchemePlanType.DIRECT, plan_name_variant=PlanNameVariant.DIRECT))
            db.commit()
    result.investor.name = member.name
    result.people[0].name = member.name
    with patch("app.services.import_.service._fetch_nav_history", new=AsyncMock(return_value=None)):
        preview = asyncio.run(start_import_session(
            db, member.user_id, member, result, "cas.pdf", b"%PDF synthetic",
        ))
    return confirm_people_import(db, preview.session_id, member.user_id,
                                 [PersonConfirmation(person_key=p.person_key) for p in preview.people])


def mfc_pull(payload_name: str, **overrides) -> ParseResult:
    from tests.services.import_.source_layer.mfc_mock import mfc_result

    path = Path(__file__).resolve().parents[3] / "fixtures" / "mfcentral" / payload_name
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload.update(overrides)
    result = mfc_result(payload)
    by_folio = {(item["amc"], folio_key(item["folio"])): item for item in payload["folios"]}
    for scheme in result.schemes:
        raw = by_folio[(scheme.amc, folio_key(scheme.folio))]
        facts = {}
        for key, fact in (("kycStatus", "kyc"), ("panKycStatus", "pan_kyc"), ("email", "email"),
                          ("mobile", "mobile"), ("taxStatus", "tax_status"), ("lien", "lien"),
                          ("unitsAvailable", "units_available"), ("redeemAllowed", "redeem_allowed"),
                          ("switchAllowed", "switch_allowed")):
            if key in raw:
                value = raw[key]
                if fact in ("kyc", "pan_kyc"):
                    value = value.lower().replace(" ", "_")
                facts[fact] = FactDraft(fact, value, "known", None)
        if raw.get("nomineeStatus") in ("Y", "N"):
            facts["nominee"] = FactDraft("nominee", {"registered": raw["nomineeStatus"] == "Y", "names": None},
                                         "known", "only_yes_no")
        scheme.facts = facts
    return result


def as_route(result: ParseResult, route: Literal["cas", "mfcentral"]) -> ParseResult:
    out = copy.deepcopy(result)
    was_mfc = out.file_type == "MFCENTRAL"
    out.file_type = "CAMS" if route == "cas" else "MFCENTRAL"
    raw_folios = []
    for scheme in out.schemes:
        rows = [row for row in out.transactions if row.key == scheme.key]
        balance = scheme.open_units
        occurrences = {}
        for row in sorted(rows, key=lambda row: (row.txn_date, row.txn_type in UNIT_OUTFLOW_TYPES)):
            row.route = route
            if route == "cas":
                balance += row.units if row.txn_type in UNIT_INFLOW_TYPES else -row.units if row.txn_type in UNIT_OUTFLOW_TYPES else Decimal("0")
                row.balance, row.external_ref, row.reverses_ref = balance, None, None
            else:
                row.balance = None
                if not was_mfc and row.external_ref is None:
                    key = (row.txn_date.isoformat(), str(row.amount), str(row.units), row.txn_type.value)
                    occurrences[key] = occurrences.get(key, 0) + 1
                    digest = hashlib.sha256(json.dumps(key).encode()).hexdigest()[:20]
                    row.external_ref = f"{scheme.amc}|{scheme.folio}|{digest}|{occurrences[key]}"
        if route == "cas":
            scheme.facts = {key: value for key, value in scheme.facts.items()
                            if key not in {"lien", "units_available", "redeem_allowed", "switch_allowed", "tax_status"}}
        nominee = scheme.facts.get("nominee")
        if nominee and nominee.state == "known":
            value = {"registered": nominee.value["registered"],
                     "names": ["Priya"] if route == "cas" and nominee.value["registered"] else None}
            scheme.facts["nominee"] = FactDraft("nominee", value, "known", None if route == "cas" else "only_yes_no")
        raw_scheme = {"scheme": scheme.name, "isin": scheme.isin, "amfi": scheme.amfi,
            "open": str(scheme.open_units), "close": str(scheme.close_units) if scheme.close_units is not None else None,
            "valuation": {"cost": str(scheme.valuation_cost) if scheme.valuation_cost is not None else None,
                          "nav": str(scheme.valuation_nav) if scheme.valuation_nav is not None else None},
            "transactions": [{"date": row.txn_date.isoformat(), "type": row.txn_type.name,
                "amount": str(row.amount), "units": str(row.units), "nav": str(row.nav),
                "balance": str(row.balance) if row.balance is not None else None} for row in rows]}
        if nominee and route == "cas":
            raw_scheme["nominees"] = scheme.facts["nominee"].value["names"] or []
        raw_folio = {"folio": scheme.folio, "amc": scheme.amc, "schemes": [raw_scheme]}
        for fact, field in (("kyc", "KYC"), ("pan_kyc", "PANKYC")):
            if fact in scheme.facts and scheme.facts[fact].state == "known":
                raw_folio[field] = scheme.facts[fact].value.upper().replace("_", " ")
        raw_folios.append(raw_folio)
    out.raw_json = json.dumps({"cas_type": "DETAILED", "investor_info": {"email": out.investor.email},
                               "folios": raw_folios}, default=str)
    return out


def three_way(db: Session, member: HouseholdMember, statements: Sequence[ParseResult], *,
              mode: Literal["cas", "mfcentral", "mixed"], first_route: Literal["cas", "mfcentral"] = "cas",
              adapter: Callable[[ParseResult], ParseResult] | None = None) -> list[ImportConfirmResponse]:
    responses = []
    for index, result in enumerate(statements):
        route = mode if mode != "mixed" else first_route if index % 2 == 0 else "mfcentral" if first_route == "cas" else "cas"
        converted = as_route(result, route)
        if route == "mfcentral" and adapter is not None:
            converted = adapter(converted)
        responses.append(upload(db, member, converted))
    return responses
