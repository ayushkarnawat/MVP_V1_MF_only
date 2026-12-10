"""Fix round 2 (9 Dec 2026): stock-fundamentals-daily ended 'attention' on 5 of 5 days.

1. bse_file_unusable reason=ValueError: the job runs at 05:55 IST, before BSE publishes that day's file, and BSE
   answers an unpublished day with HTTP 200 and its HTML home page (checked live 9 Dec 2026 for 10 Dec and for
   Sunday 6 Dec), not a 404. The client now steps back to the newest published file, as the NSE files already do.
2. 21 per-ISIN pb_unavailable lines: fund units (INF... ISINs, e.g. ETFs that trade in NSE's EQ series) have no
   price-to-book at all, and a handful of stocks missing a P/B is normal. Only a large share alerts now.
"""
import gzip
import logging
from datetime import date
from decimal import Decimal

import httpx

from app.models.enums import AssetType
from app.models.reference import StockMaster
from tests.services.analytics.test_lookthrough import _batch, _scheme
from tests.services.analytics.test_stock_fundamentals_bse import BSE_CSV, ISIN, BSEHTTP, _seed_held
from tests.services.analytics.test_stock_fundamentals_client import FIXTURES, FixtureHTTP, TODAY, _refresh

HTML_HOME = b'<!DOCTYPE html><html lang="en"><head><title>LIVE Stock/Share Market | BSE SENSEX</title></head></html>'
YESTERDAY = date(2026, 10, 13)


class SoftMissingBSE(BSEHTTP):
    """Today's BSE address answers 200 with the home page; yesterday's has the real file."""

    def handler(self, request):
        if request.url.host == "www.bseindia.com":
            self.calls.append(request)
            if request.url.path.endswith("_20261014_F_0000.CSV"):
                return httpx.Response(200, content=HTML_HOME, headers={"content-type": "text/html; charset=utf-8"})
            if request.url.path.endswith("_20261013_F_0000.CSV"):
                return httpx.Response(200, content=BSE_CSV.replace(b"2026-10-14", b"2026-10-13"),
                                      headers={"content-type": "application/octet-stream"})
            return httpx.Response(200, content=HTML_HOME, headers={"content-type": "text/html; charset=utf-8"})
        return super().handler(request)


def test_bse_home_page_for_an_unpublished_day_steps_back_to_the_newest_file(db_session, caplog):
    caplog.set_level(logging.INFO)
    _seed_held(db_session)
    fake = SoftMissingBSE()

    result = _refresh(db_session, fake)

    assert result.success
    assert "bse_file_unusable" not in caplog.text
    row = db_session.get(StockMaster, ISIN)
    assert row.bse_scrip_code == "500001" and row.pb_ratio == Decimal("3")
    # The ratios are dated by the BSE close they were computed from, not by the run day.
    assert row.pb_as_of == row.pe_as_of == YESTERDAY
    bse_paths = [r.url.path for r in fake.calls if r.url.host == "www.bseindia.com"]
    assert [p.rsplit("_", 3)[-3] for p in bse_paths] == ["20261014", "20261013"]


class NeverPublishedBSE(BSEHTTP):
    def handler(self, request):
        if request.url.host == "www.bseindia.com":
            self.calls.append(request)
            return httpx.Response(200, content=HTML_HOME, headers={"content-type": "text/html"})
        return super().handler(request)


def test_a_week_without_any_bse_file_still_alerts_once(db_session, caplog):
    _seed_held(db_session)
    fake = NeverPublishedBSE()

    assert _refresh(db_session, fake).success

    assert caplog.text.count("STOCK_FUNDAMENTALS_ALERT bse_file_unusable reason=no_file_in_seven_days") == 1
    assert sum(r.url.host == "www.bseindia.com" for r in fake.calls) == 7


def test_a_real_bse_file_in_a_changed_format_still_alerts(db_session, caplog):
    _seed_held(db_session)
    fake = BSEHTTP(body=BSE_CSV.replace(b"ClsPric", b"ClosePrice", 1))

    _refresh(db_session, fake)

    assert "STOCK_FUNDAMENTALS_ALERT bse_file_unusable reason=ValueError" in caplog.text


# An ETF that trades in NSE's EQ series: a fund unit, so there is no book value and no P/B.
ETF_ISIN, ETF_SYMBOL = "INF204KB14I2", "NIFTYBEES"


class WithETF(FixtureHTTP):
    def handler(self, request):
        if "/content/cm/" in request.url.path and "12102026" in request.url.path:
            self.calls.append(request)
            text = (FIXTURES / "security_12102026.csv").read_text(encoding="utf-8")
            header = text.splitlines()[0].split(",")
            row = dict.fromkeys(header, "")
            row.update(FinInstrmId="99999", TckrSymb=ETF_SYMBOL, SctySrs="EQ", FinInstrmNm="NIPPON ETF NIFTY BEES", ISIN=ETF_ISIN)
            text = text.rstrip("\n") + "\n" + ",".join(row[h] for h in header) + "\n"
            return httpx.Response(200, content=gzip.compress(text.encode()))
        if "quoteSummary" in request.url.path and ETF_SYMBOL in request.url.path:
            self.calls.append(request)
            return httpx.Response(404)
        if request.url.host == "www.screener.in" and ETF_SYMBOL in request.url.path:
            self.calls.append(request)
            return httpx.Response(404)
        return super().handler(request)


def test_fund_units_are_not_asked_for_a_price_to_book_and_never_alert(db_session, caplog):
    _batch(db_session, _scheme(db_session), [("Nippon ETF Nifty BeES", ETF_ISIN, "5", AssetType.EQUITY_DOMESTIC)])
    db_session.commit()
    fake = WithETF()

    result = _refresh(db_session, fake)

    assert result.success and result.failed == 0
    assert "_ALERT" not in caplog.text
    row = db_session.get(StockMaster, ETF_ISIN)
    assert row.pb_ratio is None and "not applicable" in row.footnote
    assert not any(ETF_SYMBOL in r.url.path for r in fake.calls if "yahoo" in r.url.host or "screener" in r.url.host)


def test_a_few_stocks_without_a_price_to_book_make_one_count_line_and_no_alert(db_session, caplog):
    caplog.set_level(logging.INFO)
    # Two-stock fixture universe; one stock failing is 50 percent, so lift the share for this test only.
    from app.services.analytics import stock_fundamentals_client as client
    original = client._PB_UNAVAILABLE_ALERT_SHARE
    client._PB_UNAVAILABLE_ALERT_SHARE = Decimal("0.6")
    try:
        _refresh(db_session, FixtureHTTP(bad_yahoo=["ETERNAL"], bad_screener=True))
    finally:
        client._PB_UNAVAILABLE_ALERT_SHARE = original

    assert "_ALERT" not in caplog.text
    lines = [m for m in caplog.messages if "pb_unavailable" in m]
    assert lines == ["STOCK_FUNDAMENTALS pb_unavailable count=1 of 2 isins=INE758T01015"]


def test_a_large_share_without_a_price_to_book_alerts_once(db_session, caplog):
    _refresh(db_session, FixtureHTTP(bad_yahoo=["ETERNAL", "COFORGE"], bad_screener=True))

    assert caplog.text.count("STOCK_FUNDAMENTALS_ALERT pb_unavailable_many count=2 of 2") == 1
    assert "STOCK_FUNDAMENTALS_ALERT pb_unavailable isin=" not in caplog.text


# --- Independent review, 10 Dec 2026: a BSE file several days old is used, but said out loud. ---------------

class OldOnlyBSE(BSEHTTP):
    """Only the file from `days_back` calendar days before TODAY exists."""

    def __init__(self, days_back, **kwargs):
        super().__init__(**kwargs)
        self.wanted = (date(2026, 10, 14).toordinal() - days_back)

    def handler(self, request):
        if request.url.host == "www.bseindia.com":
            self.calls.append(request)
            day = date.fromordinal(self.wanted)
            if request.url.path.endswith(f"_{day:%Y%m%d}_F_0000.CSV"):
                return httpx.Response(200, content=BSE_CSV.replace(b"2026-10-14", day.isoformat().encode()),
                                      headers={"content-type": "application/octet-stream"})
            return httpx.Response(200, content=HTML_HOME, headers={"content-type": "text/html"})
        return super().handler(request)


def test_a_bse_file_more_than_three_days_old_is_used_but_alerts(db_session, caplog):
    caplog.set_level(logging.INFO)
    _seed_held(db_session)

    assert _refresh(db_session, OldOnlyBSE(4)).success

    assert "STOCK_FUNDAMENTALS_ALERT bse_file_stale file=2026-10-10 days=4" in caplog.text
    assert db_session.get(StockMaster, ISIN).pb_as_of == date(2026, 10, 10)


def test_a_weekend_old_bse_file_does_not_alert(db_session, caplog):
    caplog.set_level(logging.INFO)
    _seed_held(db_session)

    assert _refresh(db_session, OldOnlyBSE(3)).success

    assert "bse_file_stale" not in caplog.text
