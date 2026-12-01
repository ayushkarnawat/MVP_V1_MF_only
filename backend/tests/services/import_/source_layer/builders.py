"""Invented statements for the shared source layer tests."""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Sequence
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import Session

from app.models.enums import PlanNameVariant, Relationship, SchemePlanType, TransactionType
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.import_.confirm_people import confirm_people_import
from app.services.import_.parser import NormalizedTransaction, ParsedInvestor, ParsedScheme, ParseResult
from app.services.import_.people import ParsedPerson, folio_key
from app.services.import_.schemas import ImportConfirmResponse, PersonConfirmation
from app.services.import_.service import start_import_session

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
    if db.query(Scheme).filter_by(amfi_code="900001").first() is None:
        db.add(Scheme(amfi_code="900001", isin="INF900A01010", name=SCHEME_NAME,
                      base_name="Alpha Flexi Cap Fund", amc_name=AMC,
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
