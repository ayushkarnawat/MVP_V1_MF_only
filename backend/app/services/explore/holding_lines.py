"""Shared classification and equity stock lines for retained disclosure months."""
import re
from collections.abc import Iterable
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AssetType
from app.models.reference import StockMaster
from app.services.analytics.disclosure_diff import (
    MasterEntry, RawLine, StockLine, clean_isin, collapse_lines,
)
from app.services.analytics.holdings_history import HoldingRow

AssetClass = Literal["equity", "debt", "cash", "other"]

# Archive rows have no asset_type, so a REIT/InvIT, a derivative or a fund unit (INF ISIN)
# would otherwise pass as a stock. Name and ISIN guard until the archive stores asset_type.
_NOT_STOCK = re.compile(r"\b(REIT|InvIT|Investment Trust|Infrastructure Trust|Futures?|Options?|ETF)\b", re.I)


def asset_class(row: HoldingRow) -> AssetClass:
    if row.asset_type is not None:
        if row.asset_type in {"equity_domestic", "equity_international"}:
            return "equity"
        if row.asset_type == "debt":
            return "debt"
        if row.asset_type == "cash_equivalent":
            return "cash"
        return "other"
    if row.instrument_kind in {"cash", "treps"}:
        return "cash"
    if row.instrument_kind is not None:
        return "debt"
    isin = clean_isin(row.isin)
    if isin is not None and not isin.startswith("INF") and not _NOT_STOCK.search(row.name or "") and row.weight_pct > 0:
        return "equity"
    return "other"


def equity_rows(rows: Iterable[HoldingRow]) -> list[HoldingRow]:
    return [row for row in rows if asset_class(row) == "equity"]


def stock_lines(db: Session, rows: Iterable[HoldingRow], *, use_master: bool = True) -> dict[str, StockLine]:
    rows = equity_rows(rows)
    isins = {isin for row in rows if (isin := clean_isin(row.isin)) is not None}
    master = {row.isin: MasterEntry(row.name, row.sector) for row in
              db.scalars(select(StockMaster).where(StockMaster.isin.in_(isins)))} if use_master and isins else {}
    return collapse_lines((RawLine(
        isin=row.isin, instrument_name=row.name, sector_raw=row.sector,
        asset_type=AssetType.EQUITY_INTERNATIONAL if row.asset_type == "equity_international"
        else AssetType.EQUITY_DOMESTIC, pct_to_nav=row.weight_pct,
    ) for row in rows), master, keep_suffix=True)
