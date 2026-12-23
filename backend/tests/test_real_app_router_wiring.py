"""Wiring checks against the REAL app (`app.main.app`), not a hand-built one.

Each router's own tests mount it on a throwaway FastAPI app, so a router that main.py never
includes passes every test and still answers 404 in production. That happened at mf-rc with
contacts, folio_health, freshness and reminders. These tests close that gap.
"""

import importlib
import pkgutil
from collections import Counter

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from starlette.routing import Match

import app.api as api_package
from app import main

# Modules that define an APIRouter but are intentionally NOT included with app.include_router.
INTENTIONALLY_UNMOUNTED = {
    # Mounted only in development through register_dev_routes(app, settings.environment).
    "app.api.dev_health",
}


def _router_modules():
    for info in pkgutil.walk_packages(api_package.__path__, prefix="app.api."):
        module = importlib.import_module(info.name)
        # Only routers the module itself defines (their endpoints live in it), not imported ones.
        own = [(name, value) for name, value in vars(module).items() if isinstance(value, APIRouter)
               and any(getattr(route, "endpoint", None) is not None and route.endpoint.__module__ == info.name for route in value.routes)]
        if own:
            yield info.name, own


def _real_routes():
    """Flatten the real app's routes. FastAPI 0.141 keeps an included router as one
    `_IncludedRouter` entry (pointing at `original_router`) instead of copying its routes."""
    included, flat = set(), []
    pending = list(main.app.routes)
    while pending:
        route = pending.pop()
        original = getattr(route, "original_router", None)
        if original is not None:
            included.add(id(original))
            pending.extend(original.routes)
        else:
            flat.append(route)
    return included, flat


def _signatures(routes):
    return {(method, route.path) for route in routes for method in (getattr(route, "methods", None) or ())}


def test_every_api_router_is_included_in_the_real_app():
    included, flat = _real_routes()
    mounted = _signatures(flat)
    missing = []
    for module_name, routers in _router_modules():
        if module_name in INTENTIONALLY_UNMOUNTED:
            continue
        for router_name, router in routers:
            # Older FastAPI copies routes on include_router, so also accept every (method, path) being present.
            if id(router) not in included and not _signatures(router.routes) <= mounted:
                missing.append(f"{module_name}.{router_name}")
    assert not missing, f"Routers defined but not included in app.main.app: {missing}"


def test_no_two_real_routes_share_a_method_and_path():
    # A clash means the later router's handler is silently unreachable.
    _, flat = _real_routes()
    pairs = Counter((method, route.path) for route in flat for method in (getattr(route, "methods", None) or ()))
    assert not [pair for pair, count in pairs.items() if count > 1]


@pytest.mark.parametrize('prefix', ['/admin/api/pipelines', '/admin/api/collector'])
def test_pipeline_and_collector_routes_are_in_the_real_app(prefix):
    _, flat = _real_routes()
    mounted = _signatures(flat)
    assert {('GET', prefix + '/due'), ('POST', prefix + '/intakes'),
            ('GET', prefix + '/intakes/{id}'), ('POST', prefix + '/intakes/{id}/files'),
            ('DELETE', prefix + '/intakes/{id}/files/{sha}'),
            ('POST', prefix + '/intakes/{id}/cancel')} <= mounted


@pytest.mark.parametrize("method,path", [
    ("GET", "/contacts"),
    ("GET", "/contacts/suggestions"),
    ("GET", "/escalation-directory"),
    ("GET", "/folio-health"),
    ("GET", "/freshness"),
    ("GET", "/reminders/settings"),
    ("GET", "/vault/documents"),
    ("GET", "/journal/notes"),
    ("GET", "/journal/types"),
    ("GET", "/what-if/funds"),
    ("GET", "/tax-gains/years"),
    ("GET", "/household/aggregate/tax-gains"),
    ("GET", "/notifications"),
])
def test_customer_path_family_is_routed_in_the_real_app(method, path):
    scope = {"type": "http", "method": method, "path": path, "root_path": "", "query_string": b"", "headers": []}
    _, flat = _real_routes()
    assert any(route.matches(scope)[0] == Match.FULL for route in flat), f"{method} {path} has no route"
    # No lifespan (no `with`): only routing and auth run. Unauthenticated, so 401/403/422 are expected; 404 means unrouted.
    client = TestClient(main.app)
    response = client.request(method, path)
    assert response.status_code != 404, f"{method} {path} -> 404 {response.text}"
