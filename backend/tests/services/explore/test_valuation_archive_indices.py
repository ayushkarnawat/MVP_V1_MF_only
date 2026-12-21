"""Regression for the 15 Dec 2026 staging alert: index_archive_unavailable reason=ValueError for
nifty_largemidcap_250 and nifty_smallcap_250 in every month.

The fixtures under tests/fixtures/nse_index_valuation/ are real niftyindices.com responses of the P/E
endpoint (getpepbHistoricaldataDBtoString) saved on 15 Dec 2026 for 21-30 Nov 2026.
"""
import json
from datetime import date, datetime, timezone
from decimal import Decimal as D
from pathlib import Path

import httpx
import pytest

from app.models.enums import BenchmarkIndex, BenchmarkReturnType
from app.models.reference import IndexPeMonthly
from app.services.analytics.stock_fundamentals_client import parse_index_ratios
from app.services.explore import valuation as v
from app.services.explore.valuation_archive import NseValuationArchive

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "nse_index_valuation"
MONTH = date(2026, 11, 1)
NOW = datetime(2026, 12, 21, tzinfo=timezone.utc)


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


# What the live endpoint answers, keyed by the request's name field (seen 15 Dec 2026). Any other name gets
# the endpoint's real answer for an unknown name: an empty list.
LIVE = {
    "NIFTY LARGEMID250": _fixture("pepb_nifty_largemid250_2026-11.json"),
    "NIFTY SMLCAP 250": _fixture("pepb_nifty_smlcap250_2026-11.json"),
    "Nifty Smallcap 250": _fixture("pepb_nifty_smallcap250_trading_name_2026-11.json"),
    "Nifty 100": _fixture("pepb_nifty_100_2026-11.json"),
}


def _transport(table, seen):
    def respond(request):
        info = json.loads(json.loads(request.content)["cinfo"])
        assert info["name"] == info["indexName"]
        seen.append(info["name"])
        return httpx.Response(200, text=table.get(info["name"], "[]"))
    return httpx.MockTransport(respond)


def _reader(db, table, seen):
    client = httpx.Client(transport=_transport(table, seen))
    return NseValuationArchive(db, client=client, today=NOW.date(), pace_seconds=D("0")), client


def test_largemidcap_250_echo_name_differs_from_request_name(db_session, caplog):
    seen = []
    reader, client = _reader(db_session, LIVE, seen)
    with client:
        assert reader.index_pe("nifty_largemidcap_250", MONTH) == (date(2026, 11, 30), D("23.81"))
    assert seen == ["NIFTY LARGEMID250"]
    assert "VALUATION_ALERT" not in caplog.text


def test_smallcap_250_uses_valuation_endpoint_name(db_session, caplog):
    seen = []
    reader, client = _reader(db_session, LIVE, seen)
    with client:
        assert reader.index_pe("nifty_smallcap_250", MONTH) == (date(2026, 11, 30), D("32.54"))
    assert seen[0] == "NIFTY SMLCAP 250"
    assert "VALUATION_ALERT" not in caplog.text


def test_falls_back_to_next_name_when_first_answers_empty(db_session, caplog):
    # If NSE ever aligns the P/E endpoint with the price endpoint's name, the reader still finds the data.
    seen = []
    table = {"Nifty Smallcap 250": _fixture("pepb_nifty_smlcap250_2026-11.json")}
    reader, client = _reader(db_session, table, seen)
    with client:
        assert reader.index_pe("nifty_smallcap_250", MONTH) == (date(2026, 11, 30), D("32.54"))
    assert seen == ["NIFTY SMLCAP 250", "Nifty Smallcap 250"]
    assert "VALUATION_ALERT" not in caplog.text


def test_all_names_empty_is_one_alert_and_none(db_session, caplog):
    seen = []
    reader, client = _reader(db_session, {}, seen)
    with client:
        assert reader.index_pe("nifty_smallcap_250", MONTH) is None
    assert caplog.text.count("VALUATION_ALERT index_archive_unavailable index=nifty_smallcap_250") == 1


def test_wrong_index_echo_still_rejected(db_session, caplog):
    seen = []
    reader, client = _reader(db_session, {"NIFTY LARGEMID250": LIVE["Nifty 100"]}, seen)
    with client:
        assert reader.index_pe("nifty_largemidcap_250", MONTH) is None
    assert "index_archive_unavailable index=nifty_largemidcap_250" in caplog.text


def test_parse_index_ratios_accepts_listed_echo_names():
    rows = parse_index_ratios(LIVE["NIFTY LARGEMID250"], BenchmarkIndex.NIFTY_LARGEMIDCAP_250,
                              date(2026, 11, 21), date(2026, 11, 30),
                              accepted_names=("NIFTY LARGEMID250", "NIFTY LargeMidcap 250"))
    assert (BenchmarkReturnType.PE, date(2026, 11, 30), D("23.81")) in rows


def test_parse_index_ratios_default_is_unchanged_for_the_daily_job():
    with pytest.raises(ValueError):
        parse_index_ratios(LIVE["NIFTY LARGEMID250"], BenchmarkIndex.NIFTY_LARGEMIDCAP_250,
                           date(2026, 11, 21), date(2026, 11, 30))
    rows = parse_index_ratios(LIVE["Nifty 100"], BenchmarkIndex.NIFTY_100, date(2026, 11, 21), date(2026, 11, 30))
    assert (BenchmarkReturnType.PE, date(2026, 11, 30), D("20.62")) in rows


@pytest.mark.parametrize("key", v.INDEX_KEYS)
def test_every_staged_index_has_a_valuation_name(key):
    from app.services.explore.valuation_archive import valuation_request_names
    assert valuation_request_names(BenchmarkIndex(key))


def test_stage_index_month_writes_the_two_indices_from_real_files(db_session):
    seen = []
    reader, client = _reader(db_session, LIVE, seen)
    with client:
        counts = v.stage_index_month(db_session, reader, MONTH, now=NOW, dry_run=False)
    db_session.flush()
    stored = {row.index_key: row.pe for row in db_session.query(IndexPeMonthly).all()}
    assert stored["nifty_largemidcap_250"] == D("23.81")
    assert stored["nifty_smallcap_250"] == D("32.54")
    # nifty_500 and nifty_midcap_150 have no fixture here, so they stay missing (not a crash).
    assert counts.files_missing == 2
    assert v.BLEND_KEY not in stored
