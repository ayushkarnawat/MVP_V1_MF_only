"""Canonical decimal precision and direction for either import route."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

from app.core.decimal_utils import quantize_amount, quantize_units
from app.models.enums import TransactionType
from app.models.folio import normalise_folio_key
from app.services.import_.parser import NormalizedTransaction

TYPE_FAMILIES: tuple[frozenset[TransactionType], ...] = (
    frozenset({TransactionType.PURCHASE, TransactionType.PURCHASE_SIP, TransactionType.SWITCH_IN}),
    frozenset({TransactionType.REDEMPTION, TransactionType.SWITCH_OUT}),
)


class SourceUnavailable(Exception):
    """The adapter could not obtain a statement from its source."""


@dataclass(frozen=True)
class SourceRow:
    folio: str
    amc: str
    scheme_name: str
    isin: str | None
    amfi: str | None
    scheme_type: str | None
    txn_date: date
    txn_type: TransactionType
    description: str
    amount: Decimal | None
    units: Decimal | None
    nav: Decimal | None
    person_key: str | None = None
    balance: Decimal | None = None
    stamp_duty: Decimal | None = None
    amount_includes_stamp_duty: bool = False
    external_ref: str | None = None
    route: Literal["cas", "mfcentral"] = "cas"
    stt: Decimal | None = None
    tds: Decimal | None = None
    is_reversal: bool = False
    reverses_ref: str | None = None


def normalise_row(row: SourceRow) -> NormalizedTransaction:
    amount = None
    if row.amount is not None:
        duty = (row.stamp_duty or Decimal("0")) if row.amount_includes_stamp_duty else Decimal("0")
        amount = quantize_amount(abs(row.amount) - duty)
    return NormalizedTransaction(
        folio=normalise_folio_key(row.folio), amc=row.amc, scheme_name=row.scheme_name,
        isin=row.isin, amfi=row.amfi, scheme_type=row.scheme_type, txn_date=row.txn_date,
        txn_type=row.txn_type, description=row.description, amount=amount,
        units=quantize_units(abs(row.units)) if row.units is not None else None, nav=row.nav,
        person_key=row.person_key, balance=row.balance, stamp_duty=row.stamp_duty,
        external_ref=row.external_ref, route=row.route, stt=row.stt, tds=row.tds,
        is_reversal=row.is_reversal, reverses_ref=row.reverses_ref,
    )
