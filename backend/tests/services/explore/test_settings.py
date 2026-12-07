import importlib

from app.services.admin.settings_admin import SETTING_SPECS


def test_defaults_are_off():
    importlib.import_module("app.services.explore.settings")
    keys = ["score_visible", "gap_repair_done"] + [
        f"rank_visible.{page}" for page in ("home", "category", "screener", "compare", "fund_page")
    ]
    for key in keys:
        spec = SETTING_SPECS[f"explore.{key}"]
        assert spec.kind == "bool"
        assert spec.default is False
    depth = SETTING_SPECS["explore.backfill_min_depth"]
    assert (depth.kind, depth.min, depth.max, depth.default) == ("int", 1, 1000, 60)


def test_second_registration_does_not_raise():
    module = importlib.import_module("app.services.explore.settings")
    before = dict(SETTING_SPECS)
    importlib.reload(module)
    assert SETTING_SPECS == before
