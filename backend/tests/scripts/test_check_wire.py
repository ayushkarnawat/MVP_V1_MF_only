"""check_wire: the front end's API paths must exist in the route table (debt master plan, M5)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "check_wire", Path(__file__).resolve().parents[2] / "scripts" / "check_wire.py")
check_wire = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_wire)

ROUTES = ["/scenarios", "/scenarios/{scenario_id}/results", "/household/aggregate/holdings"]


def test_known_good_paths_pass():
    literals = {"/scenarios": ["a.ts"], "/scenarios/{p}/results": ["a.ts"], "/household/aggregate/{p}": ["b.ts"]}
    assert check_wire.find_unknown(literals, ROUTES) == []


def test_known_bad_path_fails():
    literals = {"/scenarios/{p}/result": ["a.ts"], "/admin/send-code": ["c.ts"]}
    bad = check_wire.find_unknown(literals, ROUTES)
    assert len(bad) == 2
    assert any("/admin/send-code" in line for line in bad)
    assert any("/scenarios/{p}/result " in line for line in bad)


def test_normalise_drops_query_builders_and_names_variables():
    assert check_wire.normalise("/scenarios/${id}/results${query}") == "/scenarios/{p}/results"
    assert check_wire.normalise("/scenarios?curated=true") == "/scenarios"


def test_real_front_end_matches_the_real_route_table():
    from app.main import app
    bad = check_wire.find_unknown(check_wire.scan(check_wire.front_end_files()), list(app.openapi()["paths"]))
    assert bad == []
