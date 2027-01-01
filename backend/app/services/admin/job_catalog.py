from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Literal

from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import JobRegistry


@dataclass(frozen=True)
class ParamSpec:
    kind: Literal["int", "bool", "choice"]
    choices: tuple[str, ...] = ()
    min: int | None = None
    max: int | None = None


@dataclass(frozen=True)
class JobSpec:
    name: str
    group: str
    display_name: str
    schedule: str
    owner: str
    expected_minutes: int
    late_after_minutes: int
    argv: tuple[str, ...]
    dry_run_argv: tuple[str, ...] | None
    params: Mapping[str, ParamSpec]
    recorded: bool
    run_now: bool
    # Settings attribute that must be non-empty for the job to be scheduled. While it is empty the job is
    # catalogued as unrecorded (not watched for missed runs, not expected in the crontab) and its crontab
    # line stays commented out. Setting it flips the registry row to recorded on the next sync_registry
    # (any recorded job start, the watcher, or app startup), after which the Admin drift view reports the
    # job missing from the crontab until the commented line is restored.
    requires_setting: str | None = None
    internal_only: bool = False


def is_recorded(spec: JobSpec) -> bool:
    if not spec.recorded:
        return False
    if spec.requires_setting is None:
        return True
    return bool(str(getattr(settings, spec.requires_setting, "") or "").strip())


def _job(name: str, schedule: str, *argv: str, expected: int = 30, late: int = 15, display: str | None = None,
         requires_setting: str | None = None) -> JobSpec:
    cams = name == "close-stuck-cams-requests"
    news = name in {"news-refresh", "news-refresh-catchup"}
    return JobSpec(name, "nav-daily" if name.startswith("nav-daily") else name,
                   display or name.replace("-", " ").capitalize(), schedule, "ops", expected, late, (*argv, "--apply") if cams else tuple(argv),
                   tuple(argv) if cams else (*argv, "--dry-run") if news else None,
                   MappingProxyType({"hours": ParamSpec("int", min=1, max=168)} if news else {}), True,
                   name not in {"delete-expired-accounts-daily", "cas-file-expiry-daily", "auth-guard-cleanup", "backup", "host-stats", "analytics-recompute-family", "mira-model-stop", "mira-model-start", "mira-warm"},
                   requires_setting)


CATALOG: tuple[JobSpec, ...] = (
    _job('reg-watch-poll', '5 17 * * 5', 'scripts/jobs/reg_watch_poll.py'),
    replace(_job('reg-watch-weekly', '30 17 * * 5', 'scripts/jobs/reg_watch_poll.py', '--weekly'), run_now=False),
    replace(_job('pipeline-intake', '@manual', 'scripts/jobs/pipeline_intake.py', expected=10),
            internal_only=True, run_now=False,
            params=MappingProxyType({'intake_id': ParamSpec('int', min=1),
                                     'action': ParamSpec('choice', choices=('check', 'save'))})),
    # The owning lanes enable recording and run-now with their scripts and cron lines.
    _job("gold-rate-daily", "0 7 * * *", "scripts/jobs/refresh_metal_rates_daily.py", "--early"),
    _job("gold-rate-daily-retry", "30 10 * * *", "scripts/jobs/refresh_metal_rates_daily.py"),
    _job("sgb-notices-weekly", "0 7 * * 1", "scripts/jobs/load_sgb_notices.py"),
    replace(_job("price-index-quarterly", "0 7 1 1,4,7,10 *", "scripts/jobs/load_price_index.py"), recorded=False, run_now=False),
    replace(_job("pin-directory-monthly", "0 7 1 * *", "scripts/jobs/refresh_pin_directory_monthly.py"), run_now=False),
    _job("asset-reminders-daily", "0 8 * * *", "scripts/jobs/asset_reminders_daily.py"),
    _job("scorer-v2-monthly", "0 8 22 * *", "scripts/jobs/scorer_v2_monthly.py", expected=30, display="Scorer V2 monthly"),
    _job("partition-guard-yearly", "30 7 * 12 *", "scripts/jobs/partition_guard.py", expected=120),
    _job("classify-funds-daily", "20 6 * * *", "scripts/jobs/classify_funds_daily.py", expected=5),
    _job("peer-median-daily", "25 6 * * *", "scripts/jobs/peer_median_daily.py", expected=5),
    _job("tbill-series-daily", "10 6 * * *", "scripts/jobs/tbill_series_daily.py", expected=5),
    _job("journal-nightly", "30 2 * * *", "scripts/jobs/journal_nightly.py"),
    _job("tax-lot-reminders", "15 3 * * *", "scripts/tax_nightly.py"),
    _job("vault-inbox-worker", "* * * * *", "scripts/jobs/vault_inbox_worker.py", expected=1, late=5,
         requires_setting="vault_inbound_queue_url"),
    _job("vault-hourly", "10 * * * *", "scripts/jobs/vault_hourly.py", expected=5),
    _job("vault-rewrap-keys", "@manual", "scripts/jobs/vault_rewrap_keys.py"),
    _job("sebi-register-weekly", "0 2 * * 0", "scripts/jobs/sebi_register_weekly.py"),
    _job("directory-builder-monthly", "30 2 1 * *", "scripts/jobs/directory_builder_monthly.py"),
    _job("host-stats", "*/15 * * * *", "sh", "/opt/unifolio/deploy/leapswitch/scripts/host-stats.sh", expected=5),
    _job("close-stuck-cams-requests", "@manual", "scripts/close_stuck_cams_requests.py", expected=5),
    _job("notification-outbox", "*/5 * * * *", "scripts/jobs/send_notifications.py", expected=1, late=10),
    _job("notifications-purge-daily", "30 3 * * *", "scripts/jobs/purge_notifications.py", expected=5),
    _job("monthly-reminders", "0 10 * * *", "scripts/jobs/send_monthly_reminders.py", expected=10),
    _job("check-sources-daily", "0 3 * * *", "scripts/jobs/check_sources_daily.py"),
    _job("backup", "0 1 * * *", "/opt/unifolio/deploy/leapswitch/scripts/backup.sh"),
    _job("nav-daily", "0 6 * * *", "scripts/jobs/refresh_nav_daily.py"),
    _job("nav-daily-retry-1", "30 10 * * *", "scripts/jobs/refresh_nav_daily.py", "--held-only"),
    _job("nav-daily-retry-2", "0 14 * * *", "scripts/jobs/refresh_nav_daily.py", "--held-only", "--alert-if-behind"),
    _job("scheme-master-daily", "15 6 * * *", "scripts/jobs/refresh_scheme_master_daily.py"),
    _job("explore-nav-topup", "17 6 * * *", "scripts/jobs/explore_nav_topup.py", expected=30),
    _job("explore-metrics", "45 6 * * *", "scripts/jobs/explore_metrics.py", expected=90),
    _job("explore-freshness", "30 8 * * *", "scripts/jobs/explore_freshness_check.py", expected=60),
    _job("valuation-monthly", "15 7 21 * *", "scripts/jobs/valuation_monthly.py", expected=60),
    _job("benchmark-daily", "0 6 * * *", "scripts/jobs/refresh_benchmark_daily.py"),
    _job("ter-daily", "0 9 * * *", "scripts/jobs/refresh_ter_daily.py"),
    _job("fund-managers-monthly", "0 6 8-25 * *", "scripts/jobs/refresh_fund_managers_monthly.py"),
    _job("scheme-facts-extract", "0 3 * * 0", "scripts/jobs/scheme_facts_extract.py"),
    _job("portfolio-disclosures-daily", "45 5 1-25 * *", "scripts/jobs/refresh_portfolio_disclosures_daily.py"),
    _job("amc-arrivals-daily", "20 9 1-25 * *", "scripts/jobs/amc_arrivals_daily.py"),
    _job("stock-fundamentals-daily", "55 5 * * *", "scripts/jobs/refresh_stock_fundamentals_daily.py"),
    _job("market-cap-half-yearly", "45 5 1-15 1,7 *", "scripts/jobs/refresh_market_cap_half_yearly.py"),
    _job("aaum-quarterly", "30 9 * * 1", "scripts/jobs/refresh_aaum_quarterly.py"),
    _job("analytics-recompute-family", "@manual", "scripts/run_analytics_recompute.py"),
    _job("analytics-recompute-all", "30 6 * * *", "scripts/run_analytics_recompute.py", "--all"),
    _job("delete-expired-accounts-daily", "0 8 * * *", "scripts/jobs/delete_expired_accounts_daily.py"),
    _job("cas-file-expiry-daily", "0 19 * * *", "-m", "app.scripts.expire_cas_files"),
    _job("auth-guard-cleanup", "15 3 * * *", "-m", "app.scripts.clean_auth_guard"),
    _job("filings-book-value", "30 4 * * 0", "scripts/jobs/refresh_filings_book_value.py", expected=20),
    _job("nse-symbol-fill", "20 5 * * 0", "scripts/jobs/fill_nse_symbols.py"),
    _job("news-refresh", "15 7,10,13,16,19,22 * * *", "scripts/jobs/refresh_news.py", "--hours", "5"),
    _job("news-refresh-catchup", "30 23 * * *", "scripts/jobs/refresh_news.py", "--hours", "26"),
    _job("mira-world", "35 7,10,13,16,19,22 * * *", "-m", "app.scripts.mira_world"),
    _job("mira-nightly", "45 1 * * *", "-m", "app.scripts.mira_nightly", expected=80),
    _job("mira-world-night", "0 2 * * *", "-m", "app.scripts.mira_world"),
    _job("mira-briefings", "20 2 * * *", "-m", "app.scripts.mira_briefings"),
    _job("mira-briefings-prices", "40 7 * * *", "-m", "app.scripts.mira_briefings", expected=20),
    _job("mira-model-stop", "30 5 * * *", "/opt/unifolio/deploy/leapswitch/scripts/mira-model.sh", "stop", expected=1, late=10),
    _job("mira-model-start", "0 7 * * *", "/opt/unifolio/deploy/leapswitch/scripts/mira-model.sh", "start", expected=5, late=10),
    _job("mira-warm", "10 7 * * *", "-m", "app.scripts.mira_warm", expected=5, late=10),
    _job("mira-jobs-expire", "*/15 * * * *", "-m", "app.scripts.mira_jobs_expire", expected=1, late=20),
    _job("watch-missed-runs", "*/15 * * * *", "scripts/jobs/watch_missed_runs.py", expected=5, late=20, display="Missed-run watcher"),
    _job("degraded-digest-hourly", "10 * * * *", "scripts/jobs/degraded_digest.py", expected=5, display="Quietly failing parts email"),
    _job("admin-audit-verify-daily", "20 2 * * *", "scripts/jobs/verify_admin_audit.py", expected=5, display="Audit chain verification"),
)


def sync_registry(db: Session) -> int:
    changed = 0
    for spec in CATALOG:
        row = db.get(JobRegistry, spec.name)
        values = {key: getattr(spec, key) for key in ("group", "display_name", "schedule", "owner", "expected_minutes", "late_after_minutes")}
        values["recorded"] = is_recorded(spec)
        if row is None:
            db.add(JobRegistry(name=spec.name, **values))
            changed += 1
        elif any(getattr(row, key) != value for key, value in values.items()):
            for key, value in values.items():
                setattr(row, key, value)
            changed += 1
    db.flush()
    return changed
