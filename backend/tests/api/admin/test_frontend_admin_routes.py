"""Every admin API path the admin frontend calls must exist in the real backend app.

Paths are read from frontend/src/admin/**/*.ts(x) (non-test) `adminFetch(...)` calls;
`${...}` becomes a wildcard segment and query strings are dropped. Calls the scan
cannot read (paths built by a helper, raw fetch calls) are listed in EXTRA below and
must be kept in step with the frontend by hand.
"""
import re
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parents[4] / "frontend" / "src" / "admin"

# Kept in step by hand: helper-built or raw-fetch calls the scan below cannot read.
EXTRA = {
    ("GET", "/tax-rules"),                              # taxRulesApi fetchTaxRules (?tax_year=)
    ("GET", "/tax-rules/{p}/{p}/case-suite"),           # taxRulesApi versionPath(id)
    ("POST", "/tax-rules/{p}/{p}/approve"),
    ("POST", "/tax-rules/{p}/{p}/send-back"),
    ("GET", "/privacy/{p}/export.zip"),                 # privacyApi raw fetch
}
# Known gaps, reported to the owner (no backend route exists yet). Remove an entry
# once its route is built; the test fails if an entry here starts to exist.
KNOWN_MISSING = {
    ("POST", "/email/suppressions"),   # no "add a suppression" route; GET only
    # Pipelines is deliberately unbuilt (AdminApp shows UnbuiltModulePage and
    # test_admin_modules_wiring asserts no /pipelines route); its API file stays.
    ("GET", "/pipelines/due"),
    ("GET", "/pipelines/intake/{p}"),
    ("POST", "/pipelines/intake/{p}/choose"),
    ("POST", "/pipelines/intake/{p}/commit"),
    ("POST", "/pipelines/intake/{p}/dry-run"),
    ("POST", "/pipelines/intake/{p}/reject"),
    ("POST", "/pipelines/intake/{p}/undo"),
}

CALL = re.compile(r"adminFetch(?:<[^>]*>)?\(\s*(`[^`]*`|\"[^\"]*\")([^;]*)")
METHOD = re.compile(r"method:\s*\"([A-Z]+)\"")


def _normalise(raw: str) -> str | None:
    path = raw[1:-1] if raw[-1] == raw[0] else raw[1:]
    if not path.startswith("/"):
        return None
    path = re.sub(r"\$\{[^}]*\}", "{p}", path)
    path = re.sub(r"\$\{.*$", "", path)            # an unclosed nested template: a query suffix
    path = path.split("?", 1)[0]
    path = re.sub(r"(?<=[^/]){p}$", "", path)     # `${query}` glued to a segment is a query string
    return path


def frontend_calls() -> set[tuple[str, str]]:
    calls = set()
    for file in FRONTEND.rglob("*.ts*"):
        if re.search(r"\.test\.tsx?$", file.name):
            continue
        text = file.read_text(encoding="utf-8")
        for match in CALL.finditer(text):
            path = _normalise(match.group(1))
            if path is None or ".." in path.split("/"):
                continue
            method = METHOD.search(match.group(2))  # the call's options, up to the statement's ";"
            calls.add((method.group(1) if method else "GET", path))
    return calls | EXTRA


def backend_routes() -> set[tuple[str, str]]:
    # The OpenAPI path table (as test_admin_modules_wiring uses): this FastAPI version
    # nests included routers, so app.routes is not a flat list of paths.
    from app.main import app
    return {(method.upper(), path[len("/admin/api"):])
            for path, operations in app.openapi()["paths"].items() if path.startswith("/admin/api/")
            for method in operations}


def _matches(front: str, back: str) -> bool:
    a, b = front.strip("/").split("/"), back.strip("/").split("/")
    return len(a) == len(b) and all(x == "{p}" or (y.startswith("{") and y.endswith("}")) or x == y for x, y in zip(a, b))


def _exists(call, routes) -> bool:
    method, path = call
    return any(m == method and _matches(path, p) for m, p in routes)


def test_the_scan_finds_the_admin_calls():
    calls = frontend_calls()
    assert ("GET", "/email/tiles") in calls and ("POST", "/content/{p}/publish") in calls
    assert ("POST", "/users/{p}/breakglass/{p}/approve") in calls
    assert len(calls) > 40


def test_every_admin_frontend_call_has_a_backend_route():
    routes = backend_routes()
    missing = sorted(call for call in frontend_calls() if not _exists(call, routes) and call not in KNOWN_MISSING)
    assert missing == []


@pytest.mark.parametrize("call", sorted(KNOWN_MISSING))
def test_known_missing_routes_are_still_missing(call):
    assert not _exists(call, backend_routes()), f"{call} now exists: remove it from KNOWN_MISSING"
