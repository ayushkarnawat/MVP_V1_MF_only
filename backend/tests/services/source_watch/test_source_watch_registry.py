import ast
import re
from dataclasses import replace
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from app.config import settings
from app.services.source_watch.registry import (
    IGNORED_HOSTS, REGISTRY, SourceKind, entry_for, fingerprint, resolved_url,
)

BACKEND = Path(__file__).resolve().parents[3]
APP_DIR = BACKEND / "app"
HOOK_SCRIPTS = (BACKEND / "scripts/jobs/refresh_news.py", BACKEND / "scripts/audit_pipelines/status.py")


def hosts_found_in_python_literals(root):
    hosts = set()
    for path in root.rglob("*.py"):
        if path == APP_DIR / "services/source_watch/registry.py":
            continue
        text = path.read_text(encoding="utf-8")
        hosts.update(host.lower() for host in re.findall(r"https?://([A-Za-z0-9.-]+)", text))
        # CDN and rewritten hosts are also used by the disclosure client.
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.keyword) and node.arg in ("cdn_domain", "rewrite_host"):
                hosts.update(n.value for n in ast.walk(node.value) if isinstance(n, ast.Constant) and isinstance(n.value, str))
    return hosts


def covered(host, listed):
    return any(fnmatchcase(host, pattern) for pattern in listed)


def test_every_outside_address_in_app_is_in_the_registry():
    hosts = hosts_found_in_python_literals(APP_DIR)
    listed = {entry.expected_host for entry in REGISTRY} | set(IGNORED_HOSTS)
    assert sorted(host for host in hosts if not covered(host, listed)) == []


def test_registry_test_fails_when_an_address_is_missing(tmp_path):
    (tmp_path / "new.py").write_text('URL = "https://new-source.example/x"', encoding="utf-8")
    assert hosts_found_in_python_literals(tmp_path) == {"new-source.example"}
    assert not covered("new-source.example", {entry.expected_host for entry in REGISTRY})


def test_every_entry_host_matches_its_url_and_is_used_in_the_code():
    hosts = hosts_found_in_python_literals(APP_DIR)
    for entry in REGISTRY:
        host = urlsplit(entry.url).hostname
        # A known permanent redirect (expected 3xx) names the host it is sent to instead.
        assert covered(host, {entry.expected_host}) or 300 <= entry.expected_status < 400, entry.name
        assert entry.url_setting or "*" in entry.expected_host or host in hosts or host in {
            "www.nseindia.com", "nsearchives.nseindia.in",
            "residex.nhbonline.org.in",  # watched by hand: no fetcher in code, the monthly index is read by a person
        }, entry.name


def test_every_hook_source_has_a_registry_entry():
    paths = [*APP_DIR.rglob("*.py"), *HOOK_SCRIPTS]
    sources = set()
    for path in paths:
        sources.update(re.findall(r'client_hooks\("([a-z_]+)"\)', path.read_text(encoding="utf-8")))
    assert sources <= {entry.name for entry in REGISTRY}


def test_names_are_unique_and_lowercase_snake():
    names = [entry.name for entry in REGISTRY]
    assert len(set(names)) == len(names)
    assert all(re.fullmatch(r"[a-z][a-z0-9_]*", name) for name in names)


def test_config_driven_addresses_follow_the_setting(monkeypatch):
    monkeypatch.setattr(settings, "nse_filings_base_url", "https://www.nseindia.example/")
    url = resolved_url(entry_for("nse_filings_list"))
    assert url.startswith("https://www.nseindia.example/api/integrated-filing-results?")
    assert "symbol=TCS" in url
    monkeypatch.setattr(settings, "nse_symbol_fill_url", "https://symbols.example/list.csv")
    assert resolved_url(entry_for("nse_symbols")) == "https://symbols.example/list.csv"


def test_user_facing_pages_are_daily_and_marked():
    entry = entry_for("cams_request_page")
    assert entry.users_sent_here and entry.cadence == "daily"


def test_fund_house_sites_are_weekly():
    entries = [entry for entry in REGISTRY if entry.used_by.startswith(("factsheets", "disclosures"))]
    assert entries and all(entry.cadence == "weekly" for entry in entries)


def test_core_sources_are_daily():
    for name in ("nse_filings_list", "amfi_aaum", "mfapi", "nse_indices", "stock_fundamentals", "gdelt", "wayback", "sns_signing_cert"):
        assert entry_for(name).cadence == "daily"
    assert entry_for("sns_signing_cert").expected_host == "sns.*.amazonaws.com"
    assert not covered("unrelated.amazonaws.com", {entry_for("sns_signing_cert").expected_host})


def test_json_fields_match_the_parsers():
    assert entry_for("nse_filings_list").json_keys == ("qe_Date", "consolidated", "xbrl")
    assert entry_for("mfapi").json_keys == ("meta", "data")
    assert entry_for("nse_indices").json_keys == ("HistoricalDate", "CLOSE", "INDEX_NAME")
    assert entry_for("nse_tri").json_keys == ("Date", "TotalReturnsIndex", "Index Name")
    assert entry_for("index_valuations").json_keys == ("Index Name", "DATE", "pe", "pb")


def test_ignored_hosts_each_carry_a_reason():
    assert all(len(reason) > 10 for reason in IGNORED_HOSTS.values())
    assert "api.mfapi.in" not in IGNORED_HOSTS


@pytest.mark.parametrize("change", [
    {"url": "https://new.example/x"}, {"expected_host": "new.example"},
    {"kind": SourceKind.PDF}, {"expected_status": 403}, {"json_keys": ("changed",)},
    {"cadence": "weekly"},
])
def test_fingerprint_changes_when_expected_fields_change(change):
    original = entry_for("mfapi")
    assert re.fullmatch(r"[a-f0-9]{64}", fingerprint(original))
    assert fingerprint(original) == fingerprint(replace(original))
    assert fingerprint(original) != fingerprint(replace(original, **change))


def test_fingerprint_tracks_config_driven_url(monkeypatch):
    entry = entry_for("nse_filings_list")
    before = fingerprint(entry)
    monkeypatch.setattr(settings, "nse_filings_base_url", "https://changed.example")
    assert fingerprint(entry) != before


def test_entry_for_unknown_name_is_refused():
    with pytest.raises(KeyError):
        entry_for("unknown")


# --- fix2-alerts audit, 9 Dec 2026 -----------------------------------------------------------
from app.services.source_watch.check import ProbeResult, diff  # noqa: E402

KNOWN_BLOCKED = {
    "fund_house_www_growwmf_in": "status_403", "fund_house_www_angelonemf_com": "status_403",
    "fund_house_www_bajajamc_com": "status_403", "fund_house_mf_whiteoakamc_com": "status_403",
    "fund_house_cms_whiteoakamc_com": "status_403", "fund_house_www_trustmf_com": "status_406",
    "fund_house_www_kotakmf_com": "moved_to:validate.perfdrive.com",
    "fund_house_www_hdfcfund_com": "status_403", "fund_house_hdfcfund_com": "status_403",
    "fund_house_www_jmfinancialmf_com": "status_406",
}


def test_known_blocks_are_recorded_with_a_note_and_their_usual_answer():
    blocked = {entry.name: entry for entry in REGISTRY if entry.known_block}
    assert set(blocked) == set(KNOWN_BLOCKED)
    for name, reason in KNOWN_BLOCKED.items():
        entry = blocked[name]
        assert len(entry.known_block) > 30 and reason in entry.block_reasons, name


def test_entries_without_a_known_block_have_no_block_reasons():
    assert all(entry.known_block or not entry.block_reasons for entry in REGISTRY)


def test_known_blocked_sites_keep_their_expected_status():
    # The two older blocks moved from expected_status=403/406 to block_reasons, so a lifted block
    # (a normal 200) is reported as good news instead of as a new problem.
    assert entry_for("fund_house_www_hdfcfund_com").block_reasons == ("status_403",)
    assert entry_for("fund_house_www_jmfinancialmf_com").block_reasons == ("status_406",)


# What each corrected entry answered from a laptop on 9 Dec 2026 (one request per source, polite
# pace), and what the VM answered for the known blocks on 5 to 7 Dec. Each must now be no change
# (None) or, for a known block, its recorded block reason.
H = SourceKind.HTML
VERIFIED_9_DEC = {
    "nse_filings_list": ProbeResult(200, "www.nseindia.in", SourceKind.JSON, (), None),
    "nse_filings_legacy": ProbeResult(301, "www.nseindia.in", None, (), None),
    "nse_xbrl_in": ProbeResult(404, "nsearchives.nseindia.in", H, (), None),
    "nse_symbols": ProbeResult(200, "nsearchives.nseindia.com", SourceKind.CSV, (), None),
    "stock_fundamentals": ProbeResult(200, "archives.nseindia.com", SourceKind.CSV, (), None),
    "index_valuations": ProbeResult(200, "www.niftyindices.com", SourceKind.JSON, (), None),
    "nse_indices": ProbeResult(200, "www.niftyindices.com", SourceKind.JSON, (), None),
    "nse_tri": ProbeResult(200, "www.niftyindices.com", SourceKind.JSON, (), None),
    "amfi_aaum": ProbeResult(200, "www.amfiindia.com", SourceKind.JSON, (), None),
    "amfi_ter": ProbeResult(200, "www.amfiindia.com", SourceKind.JSON, (), None),
    "amfi_ter_month": ProbeResult(200, "www.amfiindia.com", SourceKind.JSON, (), None),
    "amfi_arn": ProbeResult(200, "www.amfiindia.com", SourceKind.JSON, (), None),
    "amfi_market_cap": ProbeResult(200, "portal.amfiindia.com", SourceKind.PDF, (), None),
    "amfi_nav_all": ProbeResult(200, "portal.amfiindia.com", SourceKind.TEXT, (), None),
    "mfapi": ProbeResult(200, "api.mfapi.in", SourceKind.JSON, (), None),
    "yahoo_cookie": ProbeResult(404, "fc.yahoo.com", H, (), None),
    "yahoo_crumb": ProbeResult(200, "query2.finance.yahoo.com", SourceKind.TEXT, (), None),
    "gdelt": ProbeResult(200, "data.gdeltproject.org", SourceKind.TEXT, (), None),
    "wayback": ProbeResult(200, "web.archive.org", SourceKind.JSON, (), None),
    "sns_signing_cert": ProbeResult(404, "sns.us-east-1.amazonaws.com", None, (), None),
    "sns_signing_cert_china": ProbeResult(404, "sns.cn-north-1.amazonaws.com.cn", None, (), None),
    "fund_house_investorapi_mahindramanulife_com": ProbeResult(200, "investorapi.mahindramanulife.com", SourceKind.JSON, (), None),
    "fund_house_prod_dist_api_tatamfdev_com": ProbeResult(200, "prod-dist-api.tatamfdev.com", SourceKind.JSON, (), None),
    "fund_house_www_franklintempletonindia_com": ProbeResult(200, "www.franklintempletonindia.com", SourceKind.JSON, (), None),
    "fund_house_vatseelabs_s3_kotakmf_com": ProbeResult(403, "vatseelabs-s3.kotakmf.com", None, (), None),
    "fund_house_www_axismf_com": ProbeResult(200, "www.axismf.com", SourceKind.JSON, (), None),
    "fund_house_www_boimf_in": ProbeResult(200, "www.boimf.in", SourceKind.JSON, (), None),
    "fund_house_navi_com": ProbeResult(200, "navi.com", H, (), None),
    "fund_house_www_monarchamc_in": ProbeResult(200, "www.monarchamc.in", H, (), None),
    # Known blocks, as the VM sees them.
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

# The four addresses the code still used after they moved (9 Dec audit). The code and these
# entries now use the new addresses; this is what each new address answered from a laptop on
# 9 Dec 2026 (one request each). The old answers no longer match, so they are reported if seen.
OLD_ANSWERS = {
    "gdelt_attribution": ProbeResult(301, "gdeltproject.org", None, (), None),
    "fund_house_invescomutualfund_com": ProbeResult(301, "www.invescomutualfund.com", None, (), None),
    "fund_house_www_zerodhafundhouse_com": ProbeResult(301, "www.zerodhacasefunds.com", None, (), None),
    "fund_house_www_ilfsinfrafund_com": ProbeResult(404, "www.ilfsinfrafund.com", H, (), None),
}
MOVED_AND_FIXED = {
    "gdelt_attribution": ("https://gdeltproject.org/", ProbeResult(200, "gdeltproject.org", H, (), None)),
    "fund_house_invescomutualfund_com": ("https://www.invescomutualfund.com/literature-forms/factsheets",
                                         ProbeResult(200, "www.invescomutualfund.com", H, (), None)),
    "fund_house_www_zerodhafundhouse_com": ("https://www.zerodhacasefunds.com/resources/fund-documents",
                                            ProbeResult(200, "www.zerodhacasefunds.com", H, (), None)),
    "fund_house_www_ilfsinfrafund_com": ("https://www.ilfsinfrafund.com/other.html",
                                         ProbeResult(200, "www.ilfsinfrafund.com", H, (), None)),
}


@pytest.mark.parametrize("name", sorted(VERIFIED_9_DEC))
def test_audited_entry_matches_what_the_source_answers(name):
    entry = entry_for(name)
    reason = diff(entry, VERIFIED_9_DEC[name])
    assert reason is None or reason in entry.block_reasons, (name, reason)


@pytest.mark.parametrize("name", sorted(MOVED_AND_FIXED))
def test_moved_addresses_now_watch_the_new_address(name):
    url, answer = MOVED_AND_FIXED[name]
    entry = entry_for(name)
    assert entry.url == url and entry.expected_host == urlsplit(url).hostname
    assert diff(entry, answer) is None
    # The old answer (a forward or a 404) would now be reported, not silently accepted.
    assert diff(entry, OLD_ANSWERS[name]) is not None and not entry.known_block


def test_the_code_uses_the_same_new_addresses():
    from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS
    from app.services.news.copy import ABOUT_CREDIT_URL

    assert ABOUT_CREDIT_URL == MOVED_AND_FIXED["gdelt_attribution"][0]
    assert AMC_RESOLVERS["Invesco Mutual Fund"].landing_url == MOVED_AND_FIXED["fund_house_invescomutualfund_com"][0]
    assert AMC_RESOLVERS["Zerodha CASE Mutual Fund"].landing_url == MOVED_AND_FIXED["fund_house_www_zerodhafundhouse_com"][0]
    assert AMC_RESOLVERS["IL&FS Mutual Fund (IDF)"].landing_url == MOVED_AND_FIXED["fund_house_www_ilfsinfrafund_com"][0]


def test_no_code_or_watch_entry_uses_the_old_addresses():
    old = ("https://www.gdeltproject.org", "https://www.zerodhafundhouse.com",
           "https://invescomutualfund.com/literature-and-form", "ilfsinfrafund.com/other.php")
    paths = [*APP_DIR.rglob("*.py")]
    assert [(o, p.name) for p in paths for o in old if o in p.read_text(encoding="utf-8")] == []


def test_post_only_endpoints_are_probed_with_a_post():
    for name in ("index_valuations", "nse_indices", "nse_tri", "fund_house_www_axismf_com",
                 "fund_house_www_boimf_in", "fund_house_www_trustmf_com"):
        entry = entry_for(name)
        assert entry.method == "POST" and entry.body is not None, name
    assert all(entry.method == "GET" and entry.body is None for entry in REGISTRY
               if entry.name not in {"index_valuations", "nse_indices", "nse_tri", "fund_house_www_axismf_com",
                                     "fund_house_www_boimf_in", "fund_house_www_trustmf_com"})


def test_boi_answer_is_too_large_for_a_key_check():
    # Live on 9 Dec 2026 the BOI answer ran past the probe's 64 KiB read, so a key check reported
    # keys_missing:d on a healthy answer.
    assert entry_for("fund_house_www_boimf_in").json_keys == ()
