"""Synchronous NSE month-end archive, with explicit missing-file results."""
from __future__ import annotations

import gzip
import json
import logging
import time
import zlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Protocol
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkIndex, BenchmarkReturnType
from app.models.reference import StockMaster
from app.services.analytics.nse_indices_client import _TRADING_INDEX_NAME, _USER_AGENT
from app.services.analytics.stock_fundamentals_client import (
    INDEX_VALUATION_URL, PE_URL, SECURITY_URL, parse_index_ratios, parse_pe_csv, parse_security_master,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StockPeFile:
    as_of: date
    pe_by_isin: Mapping[str, Decimal | None]
    unmapped_symbols: int


class ValuationArchive(Protocol):
    def stock_pe_file(self, month: date) -> StockPeFile | None: ...

    def index_pe(self, index_key: str, month: date) -> tuple[date, Decimal] | None: ...


# niftyindices.com's P/E endpoint (getpepbHistoricaldataDBtoString) keys some indices by a different name
# from the price endpoint, and echoes yet another name back. Checked live on 15 Dec 2026 for Nov 2026 and
# Dec 2023 (the cause of every-month index_archive_unavailable alerts for these two indices):
#   LargeMidcap 250: request "NIFTY LARGEMID250" works but echoes "NIFTY LargeMidcap 250", which the old
#     exact-echo check rejected (ValueError "Wrong index valuation response").
#   Smallcap 250: the price name "Nifty Smallcap 250" returns [] (ValueError "Empty or unrecognized");
#     only "NIFTY SMLCAP 250" returns rows, echoing "Nifty Smallcap 250".
# Names are tried in order; the next one is tried only when a name answers with an empty list, so a
# future NSE rename back to the price name is still read. Every index's own names are accepted echoes.
_VALUATION_REQUEST_NAMES: dict[BenchmarkIndex, tuple[str, ...]] = {
    BenchmarkIndex.NIFTY_LARGEMIDCAP_250: ("NIFTY LARGEMID250", "NIFTY LargeMidcap 250"),
    BenchmarkIndex.NIFTY_SMALLCAP_250: ("NIFTY SMLCAP 250", "Nifty Smallcap 250"),
}
_VALUATION_ECHO_ALIASES: dict[BenchmarkIndex, tuple[str, ...]] = {
    BenchmarkIndex.NIFTY_LARGEMIDCAP_250: ("NIFTY LargeMidcap 250",),
    BenchmarkIndex.NIFTY_SMALLCAP_250: ("Nifty Smallcap 250",),
}


def valuation_request_names(index: BenchmarkIndex) -> tuple[str, ...]:
    return _VALUATION_REQUEST_NAMES.get(index, (_TRADING_INDEX_NAME[index],))


def _valuation_echo_names(index: BenchmarkIndex) -> tuple[str, ...]:
    return (*valuation_request_names(index), _TRADING_INDEX_NAME[index], *_VALUATION_ECHO_ALIASES.get(index, ()))


def _is_empty_list(text: str) -> bool:
    try:
        payload = json.loads(text)
    except ValueError:
        return False
    if isinstance(payload, dict) and "d" in payload:
        inner = payload["d"]
        if isinstance(inner, str):
            try:
                inner = json.loads(inner)
            except ValueError:
                return False
        payload = inner
    return payload == []


def _month_end(month: date) -> date:
    return date(month.year + month.month // 12, month.month % 12 + 1, 1) - timedelta(days=1)


class NseValuationArchive:
    def __init__(self, db: Session, *, client: httpx.Client | None = None,
                 today: date | None = None, pace_seconds: Decimal = Decimal("0.3")):
        self.db = db
        self.client = client or httpx.Client(
            headers={"User-Agent": _USER_AGENT}, follow_redirects=True, timeout=30,
        )
        self._owns_client = client is None
        self.today = today if today is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date()
        self.pace_seconds = Decimal(str(pace_seconds))
        self._symbols: dict[str, str] | None = None

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def _request(self, method: str, url: str, **kwargs) -> httpx.Response:
        if self.pace_seconds > 0:
            # Only the sleep API needs native fractional seconds; ratios stay Decimal.
            numerator, denominator = self.pace_seconds.as_integer_ratio()
            time.sleep(numerator / denominator)
        return self.client.request(method, url, **kwargs)

    def _dated_file(self, template: str, date_format: str, end: date) -> tuple[bytes, date]:
        for offset in range(7):
            when = end - timedelta(days=offset)
            response = self._request("GET", template.format(date=when.strftime(date_format)))
            if response.status_code == 404:
                continue
            response.raise_for_status()
            return response.content, when
        raise ValueError("No published file in the seven-date window")

    def _symbol_map(self) -> dict[str, str]:
        if self._symbols is None:
            self._symbols = {}
            try:
                data, _ = self._dated_file(SECURITY_URL, "%d%m%Y", self.today)
                self._symbols.update({symbol: isin for isin, symbol in parse_security_master(gzip.decompress(data)).items()})
            except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError, EOFError, zlib.error) as error:
                logger.warning("VALUATION_ALERT security_master_unavailable reason=%s", type(error).__name__)
            for isin, symbol in self.db.execute(select(StockMaster.isin, StockMaster.nse_symbol).where(
                StockMaster.nse_symbol.isnot(None),
            )):
                if symbol and symbol.strip():
                    self._symbols.setdefault(symbol.strip(), isin)
        return self._symbols

    def stock_pe_file(self, month: date) -> StockPeFile | None:
        try:
            data, when = self._dated_file(PE_URL, "%d%m%y", _month_end(month))
            prices = parse_pe_csv(data)
            symbols = self._symbol_map()
            mapped = {symbols[symbol]: pe for symbol, pe in prices.items() if symbol in symbols}
            return StockPeFile(when, mapped, sum(symbol not in symbols for symbol in prices))
        except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError, UnicodeError) as error:
            logger.warning("VALUATION_ALERT stock_archive_unavailable month=%s reason=%s",
                           month.strftime("%Y-%m"), type(error).__name__)
            return None

    def index_pe(self, index_key: str, month: date) -> tuple[date, Decimal] | None:
        try:
            index = BenchmarkIndex(index_key)
            end = _month_end(month)
            start = end - timedelta(days=9)
            for name in valuation_request_names(index):
                info = json.dumps(dict(name=name, indexName=name, startDate=start.strftime("%d-%b-%Y"),
                                       endDate=end.strftime("%d-%b-%Y")))
                response = self._request("POST", INDEX_VALUATION_URL, json={"cinfo": info})
                response.raise_for_status()
                if not _is_empty_list(response.text):
                    break
            # The last answer is parsed even when empty, so an all-empty run raises the same ValueError.
            rows = [(when, value) for kind, when, value in parse_index_ratios(
                response.text, index, start, end, accepted_names=_valuation_echo_names(index))
                if kind == BenchmarkReturnType.PE]
            if not rows:
                raise ValueError("No published P/E in the index window")
            return max(rows, key=lambda row: row[0])
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, OSError, UnicodeError) as error:
            logger.warning("VALUATION_ALERT index_archive_unavailable index=%s month=%s reason=%s",
                           index_key, month.strftime("%Y-%m"), type(error).__name__)
            return None
