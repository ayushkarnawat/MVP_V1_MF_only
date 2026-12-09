"""Replay of the 5 to 7 Dec 2026 source-check runs with the corrected registry and the new digest.

What the VM saw then (joblogs, 9 Dec capture): 5 Dec, 21 "Changed" blocks (daily sources); 6 Dec,
20 more (Sunday: the weekly fund-house sites, plus mfapi after a first-day blip); 7 Dec, a Monday
reminder of all 41. Here every source answers as verified on 9 Dec (laptop) or, for the known
blocks, as the VM answered; the four addresses the code still used after they moved stay failing
(STILL_REAL: their old forward/404 answers). The address fix of 9 Dec moved the code and those four
entries to the new addresses; test_after_the_address_fix_the_four_moved_sources_close replays that.
"""
from datetime import datetime, timezone
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from app.models.source_checks import SourceCheck
from app.services.source_watch.check import ProbeResult
from app.services.source_watch.mail import build_email
from app.services.source_watch.registry import REGISTRY, SourceKind
from app.services.source_watch.state import apply_results

H = SourceKind.HTML
RUNS = {  # 03:00 IST each day, as UTC
    "5 Dec": datetime(2026, 12, 4, 21, 30, tzinfo=timezone.utc),
    "6 Dec": datetime(2026, 12, 5, 21, 30, tzinfo=timezone.utc),
    "7 Dec": datetime(2026, 12, 6, 21, 30, tzinfo=timezone.utc),
    "8 Dec": datetime(2026, 12, 7, 21, 30, tzinfo=timezone.utc),
}
VM_BLOCKS = {
    "fund_house_www_growwmf_in": ProbeResult(403, "www.growwmf.in", H, (), None),
    "fund_house_www_angelonemf_com": ProbeResult(403, "www.angelonemf.com", H, (), None),
    "fund_house_www_bajajamc_com": ProbeResult(403, "www.bajajamc.com", H, (), None),
    "fund_house_mf_whiteoakamc_com": ProbeResult(403, "mf.whiteoakamc.com", H, (), None),
    "fund_house_cms_whiteoakamc_com": ProbeResult(403, "cms.whiteoakamc.com", H, (), None),
    "fund_house_www_trustmf_com": ProbeResult(406, "www.trustmf.com", H, (), None),
    "fund_house_www_kotakmf_com": ProbeResult(302, "validate.perfdrive.com", H, (), None),
    "fund_house_www_hdfcfund_com": ProbeResult(403, "www.hdfcfund.com", H, (), None),
    "fund_house_hdfcfund_com": ProbeResult(403, "hdfcfund.com", H, (), None),
    "fund_house_www_jmfinancialmf_com": ProbeResult(406, "www.jmfinancialmf.com", H, (), None),
}
STILL_REAL = {
    "gdelt_attribution": ProbeResult(301, "gdeltproject.org", None, (), None),
    "fund_house_invescomutualfund_com": ProbeResult(301, "www.invescomutualfund.com", None, (), None),
    "fund_house_www_zerodhafundhouse_com": ProbeResult(301, "www.zerodhacasefunds.com", None, (), None),
    "fund_house_www_ilfsinfrafund_com": ProbeResult(404, "www.ilfsinfrafund.com", H, (), None),
}
# The 41 sources and reasons of the 7 Dec Monday reminder (owner's list and the job log).
OLD_REASONS = {
    "nse_filings_list": "kind_changed:json", "nse_symbols": "kind_changed:csv", "stock_fundamentals": "kind_changed:csv",
    "amfi_ter": "kind_changed:json", "amfi_ter_month": "kind_changed:json", "amfi_market_cap": "kind_changed:pdf",
    "amfi_nav_all": "kind_changed:text", "mfapi": "kind_changed:json", "yahoo_crumb": "kind_changed:text",
    "nse_filings_legacy": "moved_to:www.nseindia.in", "gdelt_attribution": "moved_to:gdeltproject.org",
    "index_valuations": "status_302", "nse_indices": "status_302", "nse_tri": "status_302",
    "amfi_aaum": "status_400", "amfi_arn": "status_400", "wayback": "status_400",
    "nse_xbrl_in": "status_404", "yahoo_cookie": "status_404", "gdelt": "status_404",
    "sns_signing_cert": "status_404", "sns_signing_cert_china": "status_404",
    "fund_house_investorapi_mahindramanulife_com": "kind_changed:json",
    "fund_house_prod_dist_api_tatamfdev_com": "kind_changed:json",
    "fund_house_www_franklintempletonindia_com": "kind_changed:json",
    "fund_house_invescomutualfund_com": "moved_to:www.invescomutualfund.com",
    "fund_house_www_zerodhafundhouse_com": "moved_to:www.zerodhacasefunds.com",
    "fund_house_www_kotakmf_com": "moved_to:validate.perfdrive.com",
    "fund_house_www_axismf_com": "status_404", "fund_house_www_ilfsinfrafund_com": "status_404",
    "fund_house_mf_whiteoakamc_com": "status_403", "fund_house_cms_whiteoakamc_com": "status_403",
    "fund_house_vatseelabs_s3_kotakmf_com": "status_403", "fund_house_www_angelonemf_com": "status_403",
    "fund_house_www_bajajamc_com": "status_403", "fund_house_www_growwmf_in": "status_403",
    "fund_house_www_trustmf_com": "status_406", "fund_house_www_boimf_in": "status_500",
    "fund_house_navi_com": "status_301", "fund_house_www_monarchamc_in": "status_307",
    "fund_house_hdfcfund_com": "status_301",
}


def _answer(entry, label, blip, still_real):
    if entry.name in VM_BLOCKS:
        return VM_BLOCKS[entry.name]
    if entry.name in still_real:
        return still_real[entry.name]
    if blip and entry.name == "mfapi" and label == "5 Dec":  # the first-day blip on the VM
        return ProbeResult(None, None, None, (), "unreachable")
    host = entry.expected_host if "*" not in entry.expected_host else urlsplit(entry.url).hostname
    return ProbeResult(entry.expected_status, host, entry.kind, (), None)


def _due(now):
    sunday = now.astimezone(ZoneInfo("Asia/Kolkata")).weekday() == 6
    return [entry for entry in REGISTRY if entry.cadence == "daily" or sunday]


def _counts(message):
    if message is None:
        return None
    subject, body = message
    return subject, len([line for line in body.splitlines() if line.startswith("- ")])


def _replay(db, labels, *, blip=True, still_real=STILL_REAL):
    out = {}
    for label in labels:
        now = RUNS[label]
        results = {entry.name: _answer(entry, label, blip, still_real) for entry in _due(now)}
        out[label] = _counts(build_email(apply_results(db, results, now=now), now=now))
    return out


def test_old_reasons_cover_the_41_line_reminder():
    assert len(OLD_REASONS) == 41
    assert {entry.name for entry in REGISTRY} >= set(OLD_REASONS)


def test_fresh_replay_of_5_to_8_dec(db_session):
    out = _replay(db_session, ["5 Dec", "6 Dec", "7 Dec", "8 Dec"])
    assert out["5 Dec"] == ("Source check: 1 new problem (5 Dec 2026)", 1)
    assert out["6 Dec"] == ("Source check: 3 new problems (6 Dec 2026)", 3)
    assert out["7 Dec"] == ("Source check: weekly reminder, 4 open problems (7 Dec 2026)", 4)
    assert out["8 Dec"] is None


def test_first_runs_after_deploy_on_top_of_the_old_rows(db_session):
    # Staging already holds the 41 "changed" rows under the old registry; the first runs re-baseline.
    for name, reason in OLD_REASONS.items():
        db_session.add(SourceCheck(source_name=name, state="changed", reason=reason, failures_in_a_row=0,
                                   first_seen_at=RUNS["5 Dec"], last_checked_at=RUNS["5 Dec"], registry_fingerprint="0" * 64))
    db_session.flush()
    # Deploy before a Saturday run (daily only), then Sunday (weekly too), then Monday.
    out = _replay(db_session, ["5 Dec", "6 Dec", "7 Dec", "8 Dec"], blip=False)
    assert out["5 Dec"] == ("Source check: 21 fixed, 1 still open (5 Dec 2026)", 1)
    assert out["6 Dec"] == ("Source check: 16 fixed, 4 still open (6 Dec 2026)", 1)
    assert out["7 Dec"] == ("Source check: weekly reminder, 4 open problems (7 Dec 2026)", 4)
    assert out["8 Dec"] is None


def test_after_the_address_fix_the_four_moved_sources_close(db_session):
    # 9 Dec 2026 address fix: the code and the four entries now use the new addresses, which answer
    # as expected. On top of the old rows the first runs report them fixed and nothing stays open.
    # (The tests above keep the old forward/404 answers: they still read as problems.)
    for name, reason in OLD_REASONS.items():
        db_session.add(SourceCheck(source_name=name, state="changed", reason=reason, failures_in_a_row=0,
                                   first_seen_at=RUNS["5 Dec"], last_checked_at=RUNS["5 Dec"], registry_fingerprint="0" * 64))
    db_session.flush()
    out = _replay(db_session, ["5 Dec", "6 Dec", "7 Dec", "8 Dec"], blip=False, still_real={})
    # 22 = the 21 daily fixes above plus the GDELT credit link; 19 = 16 plus Invesco, IL&FS, Zerodha.
    assert out["5 Dec"] == ("Source check: all clear, 22 fixed (5 Dec 2026)", 1)
    assert out["6 Dec"] == ("Source check: all clear, 19 fixed (6 Dec 2026)", 1)
    assert out["7 Dec"] is None
    assert out["8 Dec"] is None


def test_every_known_block_and_real_problem_name_exists():
    names = {entry.name for entry in REGISTRY}
    assert set(VM_BLOCKS) <= names and set(STILL_REAL) <= names
    assert not set(VM_BLOCKS) & set(STILL_REAL)
