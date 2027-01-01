"""The 22 invented broken inputs from rule-radar-evidence/break_files.py."""
import asyncio
import contextlib
import io
import logging
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx
from pytest import MonkeyPatch
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.models.contacts import IntermediaryRegister
from app.models.degraded import DegradedPart
from app.models.enums import PlanNameVariant
from app.models.metals import MetalRateAnchor
from app.models.reference import Scheme, SchemeTer

ROOT = Path(__file__).resolve().parents[3]
FIX = ROOT / "backend/tests/fixtures"
_shell = (ROOT / "deploy/leapswitch/scripts/run-job.sh").read_text(encoding="utf-8")
ATTENTION = re.compile("".join(re.findall(
    r"""^ATTENTION_PATTERN=(?:"\$ATTENTION_PATTERN")?'([^']*)'""", _shell, re.M
)))


@dataclass(frozen=True)
class Outcome:
    told: bool
    how: str


@dataclass(frozen=True)
class Case:
    job: str
    name: str
    run: Callable[[Session, MonkeyPatch], Outcome]


def _scheme(db: Session) -> Scheme:
    scheme = Scheme(id=uuid.uuid4(), amfi_code="100001", isin="INF100001",
                    name="Test Fund - Direct Plan - Growth", base_name="Test Fund",
                    amc_name="Test AMC", sebi_category="Equity Scheme - Flexi Cap Fund",
                    plan_name_variant=PlanNameVariant.DIRECT)
    db.add(scheme)
    db.commit()
    return scheme


def _run(db: Session, mp: MonkeyPatch, job, fn: Callable[[], object], handler) -> Outcome:
    from app.services.admin import degraded

    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    mp.setattr(job, "SessionLocal", factory)
    mp.setattr(degraded, "SessionLocal", factory)
    mp.setattr(degraded, "_last_written", {})
    recorded: list[tuple] = []
    original_record = degraded.record_degraded

    def record(*args, **kwargs):
        recorded.append(args)
        original_record(*args, **kwargs)

    mp.setattr(degraded, "record_degraded", record)
    original_init = httpx.AsyncClient.__init__

    def init(client, *args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        original_init(client, *args, **kwargs)

    mp.setattr(httpx.AsyncClient, "__init__", init)
    buf = io.StringIO()
    root = logging.getLogger()
    stream = logging.StreamHandler(buf)
    root.addHandler(stream)
    old_level = root.level
    root.setLevel(logging.INFO)
    code = 0
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                result = fn()
                code = result if isinstance(result, int) else 0
            except SystemExit as exc:
                code = exc.code or 0
            except Exception as exc:
                code = 1
                buf.write(f"\n{type(exc).__name__}: {exc}")
    finally:
        root.removeHandler(stream)
        root.setLevel(old_level)
    db.expire_all()
    lines = [line for line in buf.getvalue().splitlines() if ATTENTION.search(line)]
    parts = db.query(DegradedPart).count()
    return Outcome(bool(code or lines or parts or recorded),
                   f"exit={code}; attention={lines}; degraded={parts}; recorded={len(recorded)}; {buf.getvalue()}")


def _json(data, status=200):
    return httpx.Response(status, json=data)


def _aaum_handler(*, years="[1]{financial_year:string,id:int}\nApril 2026 - March 2027,1", periods=None, rows=None, status=200):
    periods = periods if periods is not None else {"financial_year": "x", "periods": [{"id": 1, "period": "October - December 2026"}]}
    rows = rows if rows is not None else [{"AMFI_Code": "100001", "AverageAumForTheMonth": {"ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas": "12.5"}}]

    def handler(request):
        query = request.url.params
        return _json({"data": rows if "periodId" in query else periods if "fyId" in query else years}, status)
    return handler


def _aaum(name, **kwargs):
    def run(db, mp):
        from scripts.jobs import refresh_aaum_quarterly as job

        class Today(date):
            @classmethod
            def today(cls): return date(2027, 1, 18)
        mp.setattr(job, "date", Today)
        _scheme(db)
        return _run(db, mp, job, job.main, _aaum_handler(**kwargs))
    return Case("aaum-quarterly", name, run)


BASE = {"NSDLSchemeCode": "S1", "Scheme_Name": "Test Fund", "TER_Date": "2026-12-20T00:00:00.000Z", "R_TER": "1.5", "D_TER": "0.6"}


def _renamed(row, old, new):
    row = dict(row)
    row[new] = row.pop(old)
    return row


def _ter(name, rows=None, months=None, status=200, excel=True):
    def run(db, mp):
        from app.services.analytics import amfi_ter_client as client
        from scripts.jobs import refresh_ter_daily as job
        from tests.services.analytics.ter_workbook import ter_workbook

        async def no_sleep(_): pass
        mp.setattr(client, "_sleep", no_sleep)
        scheme = _scheme(db)
        scheme.ter_scheme_code, scheme.ter_link_source = "S1", "exact_name"
        db.add(SchemeTer(scheme_id=scheme.id, reference_period=date(2026, 12, 1), ter_value=Decimal("0.6")))
        db.commit()

        def handler(request):
            if "Month" in request.url.params:
                if not excel:
                    return _json({"data": []})
                # A renamed column is a renamed title in the workbook's first line.
                sent = [BASE] if rows is None else rows
                titles = [client._COLUMNS.get(key, key) for key in sent[0]]
                day = lambda v: datetime.fromisoformat(v[:10]) if v[:4].isdigit() else v
                values = [[day(v) if k == "TER_Date" else v for k, v in row.items()] for row in sent]
                return httpx.Response(200, content=_book(titles, values))
            return _json([{"MonthNumber": "12-2026"}] if months is None else months, status)
        return _run(db, mp, job, lambda: job.main([]), handler)
    return Case("ter-daily", name, run)


def _book(titles, lines):
    import openpyxl
    book = openpyxl.Workbook()
    for line in (titles, *lines):
        book.active.append(line)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def _directory(name, broken=""):
    def run(db, mp):
        from app.services.contacts import directory_builder as builder
        from scripts.jobs import directory_builder_monthly as job
        mp.setattr(builder, "REQUEST_GAP_SECONDS", 0)
        irdai = (FIX / "contacts/irdai_gros.html").read_text(encoding="utf-8")
        amfi = (FIX / "contacts/amfi_member_alpha.html").read_text(encoding="utf-8")
        fields = "".join(f'<input name="{field}" value="v">' for field in ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION"))
        form = f'<form action="amfiMembers.aspx"><select name="{builder._DROPDOWN}"><option value="1">{re.search(r"Alpha[^<]*", amfi)[0].strip()}</option></select>{fields}</form>'
        if broken == "heading":
            irdai = re.sub(r"(?i)email\s*id of gro", "GRO e-mail", re.sub("<!--.*?-->", "", irdai))
        elif broken == "field":
            form = form.replace("__VIEWSTATEGENERATOR", "__VSG")
        elif broken == "empty":
            form = "<html></html>"
        db.add(IntermediaryRegister(reg_no="x", kind="rta", name="Test RTA", synced_at=datetime(2026, 1, 1, tzinfo=timezone.utc)))
        db.commit()
        return _run(db, mp, job, job.main, lambda r: httpx.Response(200, text=irdai if "irdai" in r.url.host else amfi if r.method == "POST" else form))
    return Case("directory-builder-monthly", name, run)


def _sgb(name, broken=""):
    def run(db, mp):
        from scripts.jobs import load_sgb_notices as job
        fields = "".join(f'<input type="hidden" name="{field}" value="v">' for field in ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION"))
        body = {"form": "<html>new site</html>",
                "link": f'<form>{fields}</form><a href="/press/123">Sovereign Gold Bond premature redemption price</a>',
                "title": f'<form>{fields}</form><a href="BS_PressReleaseDisplay.aspx?prid=123">SGB early exit price</a>',
                "": f'<form>{fields}</form><a href="BS_PressReleaseDisplay.aspx?prid=123">Sovereign Gold Bond premature redemption price</a>'}[broken]

        def handler(request):
            if not broken and "prid" in request.url.params:
                return httpx.Response(200, text=(FIX / "gre/rbi_notices/rbi_64174.html").read_text(encoding="utf-8"))
            return httpx.Response(200, text=body)
        # As cron runs it: no --from, so the list must still hold the last saved notice.
        db.add(MetalRateAnchor(anchor_date=date(2026, 12, 11), window_start=date(2026, 12, 8),
                               window_end=date(2026, 12, 10), metal="gold", price_per_g_999=Decimal("13000"),
                               kind="sgb_premature_redemption", source_url="https://example.invalid/64174"))
        db.commit()
        return _run(db, mp, job, lambda: job.main(["--to", "2026-12-20"]), handler)
    return Case("sgb-notices-weekly", name, run)


def _market_cap(name, good=False):
    def run(db, mp):
        from app.services.analytics import amfi_market_cap_client as client
        from scripts.jobs import refresh_market_cap_half_yearly as job
        refresh = client.refresh_market_cap

        async def dated(session):
            return await refresh(session, date(2026, 10, 14) if good else date(2027, 1, 2))
        mp.setattr(job, "refresh_market_cap", dated)
        if good:
            period = date(2026, 6, 30)
            mp.setattr(client, "recent_periods", lambda today: (period,))
            data = (FIX / "market_cap/2026-06-30.pdf").read_bytes()
            handler = lambda r: httpx.Response(200, content=data)
        else:
            handler = lambda r: httpx.Response(404)
        return _run(db, mp, job, job.main, handler)
    return Case("market-cap-half-yearly", name, run)


NAV = """Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date

Open Ended Schemes(Equity Scheme - Mid Cap Fund)

Invented Mutual Fund

100001;INF000000001;-;Invented Mid Cap Fund;Direct Plan;Growth Option;128.3011;05-Oct-2026
100002;INF000000002;-;Invented Mid Cap Fund;Regular Plan;Growth Option;108.5602;05-Oct-2026
"""


def _nav(name, *, categories=False, separator=False, classify=False):
    def run(db, mp):
        from app.services.analytics import scheme_master
        from scripts.jobs import refresh_scheme_master_daily as job, classify_funds_daily as classifier
        text = NAV
        mp.setattr(scheme_master, "MIN_ROWS", 5000 if separator else 1)
        if separator:
            text = NAV.split("100001;")[0] + "\n".join(
                f"{100000+i};INF{i:09d};-;Invented Fund {i};Direct Plan;Growth Option;100.0000;05-Oct-2026" for i in range(1, 5002))
            text = text.replace(";", "|")
        elif categories:
            text = text.replace("Equity Scheme - ", "Equity Schemes: ").replace("Debt Scheme - ", "Debt Schemes: ")

        def both():
            job.main()
            if classify:
                return classifier.run(db, today=date(2026, 12, 23))
        return _run(db, mp, job, both, lambda r: httpx.Response(200, text=text))
    return Case("classify-funds-daily" if classify else "scheme-master-daily", name, run)


CASES: list[Case] = [
    _aaum("AMFI_Code renamed", rows=[{"AMFICode": "100001", "AverageAumForTheMonth": {}}]),
    _aaum("value field renamed", rows=[{"AMFI_Code": "100001", "AverageAum": {}}]),
    _aaum("quarter label reworded", periods={"periods": [{"id": 1, "period": "Q3 FY 2026-27"}]}),
    _aaum("site answers 503", status=503),
    _aaum("years list now JSON objects w/o id order", years=[]),
    _ter("direct-plan column renamed", [_renamed(BASE, "D_TER", "D_TotalTER")]),
    _ter("direct-plan column emptied", [{**BASE, "D_TER": ""}]),
    _ter("scheme-code column renamed", [_renamed(BASE, "NSDLSchemeCode", "SchemeCode")]),
    _ter("date format changed", [{**BASE, "TER_Date": "20/12/2026"}]),
    _ter("empty month list", months=[]),
    _ter("month list answers 500", status=500),
    _ter("month label renamed", months=[{"Month": "12-2026"}]),
    _ter("download is not an Excel file", excel=False),
    _directory("IRDAI table heading reworded", "heading"),
    _directory("AMFI form field renamed", "field"),
    _directory("AMFI answers with an empty page", "empty"),
    _sgb("form fields gone", "form"),
    _sgb("link format changed", "link"),
    _sgb("title reworded", "title"),
    _market_cap("2 Jan 2027 address not added"),
    _nav("fund categories", categories=True, classify=True),
    _nav("separator changed", separator=True),
]
GOOD: list[Case] = [_aaum("good file"), _ter("good file"), _directory("good pages"),
                    _sgb("good file"), _market_cap("good file", True),
                    _nav("good file"), _nav("good categories", classify=True)]

READS_NOTHING_OUTSIDE: dict[str, str] = {
    "reg-watch-weekly": "Emails titles the watcher already saved.",
    "mira-world": "Groups news titles that are already saved.",
    "mira-world-night": "Groups news titles that are already saved.",
    "mira-nightly": "Uses saved chats, watches and reminders.",
    "mira-briefings": "Uses saved prices, holdings and news.",
    "mira-briefings-prices": "Uses saved prices, holdings and news.",
    "mira-model-stop": "Stops a container.",
    "mira-model-start": "Starts a container.",
    "mira-warm": "Asks our own model one made-up question.",
    "mira-jobs-expire": "Closes saved tasks nobody answered.",
    "amc-arrivals-daily": "Reads saved job results.",
    "asset-reminders-daily": "Uses saved assets and reminder rules.",
    "partition-guard-yearly": "Maintains database partitions.",
    "peer-median-daily": "Computes from local NAV rows.",
    "journal-nightly": "Uses saved household transactions.",
    "tax-lot-reminders": "Uses saved tax lots.",
    "vault-hourly": "Purges retained documents and ticks stored requests.",
    "vault-rewrap-keys": "Rewraps saved encryption keys.",
    "host-stats": "Reads local host metrics.",
    "close-stuck-cams-requests": "Updates saved CAMS requests.",
    "notification-outbox": "Sends stored messages.",
    "notifications-purge-daily": "Purges stored notifications.",
    "monthly-reminders": "Uses stored reminder preferences.",
    "backup": "Dumps the local database.",
    "explore-metrics": "Computes from stored prices and reference data.",
    "explore-freshness": "Checks stored metrics and price dates.",
    "delete-expired-accounts-daily": "Deletes saved accounts.",
    "cas-file-expiry-daily": "Expires retained PDFs without parsing them.",
    "auth-guard-cleanup": "Deletes old authentication guard records.",
    "watch-missed-runs": "Checks saved job executions.",
    "degraded-digest-hourly": "Emails saved degraded-part records.",
    "admin-audit-verify-daily": "Verifies the stored audit chain.",
    "vault-inbox-worker": "Stores documents people forward; reads no published file.",
    "scheme-facts-extract": "Uses factsheets the fund manager jobs already stored.",
    "analytics-recompute-family": "Computes from stored prices and holdings.",
    "analytics-recompute-all": "Computes from stored prices and holdings.",
}

ALREADY_ALERTS: dict[str, str] = {
    "reg-watch-poll": "tests/scripts/test_reg_watch_poll.py",
    "pipeline-intake": "tests/services/intake/test_run.py",
    "tbill-series-daily": "tests/services/analytics/test_tbill_series.py",
    "explore-nav-topup": "tests/services/explore/test_nav_topup.py",
    "gold-rate-daily": "tests/scripts/test_refresh_metal_rates_daily.py",
    "gold-rate-daily-retry": "tests/scripts/test_refresh_metal_rates_daily.py",
    "price-index-quarterly": "tests/scripts/test_load_price_index.py",
    "pin-directory-monthly": "tests/scripts/test_refresh_pin_directory_monthly.py",
    "scorer-v2-monthly": "tests/scripts/test_scorer_v2_monthly.py",
    "sebi-register-weekly": "tests/services/contacts/test_register_copy.py",
    "check-sources-daily": "tests/scripts/test_check_sources_daily.py",
    "nav-daily": "tests/scripts/test_refresh_nav_daily_flags.py",
    "nav-daily-retry-1": "tests/scripts/test_refresh_nav_daily_flags.py",
    "nav-daily-retry-2": "tests/scripts/test_refresh_nav_daily_flags.py",
    "valuation-monthly": "tests/scripts/test_valuation_monthly.py",
    "benchmark-daily": "tests/scripts/test_refresh_benchmark_daily_alerts.py",
    "fund-managers-monthly": "tests/scripts/test_refresh_fund_managers_monthly.py",
    "portfolio-disclosures-daily": "tests/scripts/test_refresh_portfolio_disclosures_daily.py",
    "stock-fundamentals-daily": "tests/scripts/test_stock_fundamentals_job.py",
    "filings-book-value": "tests/services/analytics/test_filings_book_value.py",
    "nse-symbol-fill": "tests/services/analytics/test_nse_symbol_fill.py",
    "news-refresh": "tests/scripts/test_refresh_news.py",
    "news-refresh-catchup": "tests/scripts/test_refresh_news.py",
}
