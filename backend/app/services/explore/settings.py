"""Explore settings registered through the Admin extension hook."""
from app.services.admin.settings_admin import SETTING_SPECS, SettingSpec, register_setting_spec

for key in (
    "score_visible", "rank_visible.home", "rank_visible.category", "rank_visible.screener",
    "rank_visible.compare", "rank_visible.fund_page", "gap_repair_done",
):
    if f"explore.{key}" not in SETTING_SPECS:
        register_setting_spec(f"explore.{key}", SettingSpec("bool", default=False))

if "explore.backfill_min_depth" not in SETTING_SPECS:
    register_setting_spec("explore.backfill_min_depth", SettingSpec("int", 1, 1000, 60))
