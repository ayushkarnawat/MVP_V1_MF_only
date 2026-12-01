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
        assert covered(host, {entry.expected_host}), entry.name
        assert entry.url_setting or "*" in entry.expected_host or host in hosts or host in {
            "www.nseindia.com", "nsearchives.nseindia.in",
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


def test_known_blocked_sites_keep_their_expected_status():
    assert next(entry for entry in REGISTRY if entry.expected_host == "hdfcfund.com").expected_status == 403
    assert next(entry for entry in REGISTRY if entry.expected_host == "www.jmfinancialmf.com").expected_status == 406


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
