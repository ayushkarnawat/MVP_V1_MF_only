import pytest

from app.services.admin.roles import PERMISSIONS, has_permission


def test_matrix_matches_spec_table():
    assert PERMISSIONS == {
        "owner": frozenset({"today.view", "system.view", "jobs.view", "jobs.run", "results.rebuild",
                            "pipelines.run", "dataquality.run", "settings.draft", "settings.approve",
                            "taxrules.draft", "taxrules.activate", "taxrules.edit", "refdata.edit", "refdata.taxclass",
                            "flags.edit_staging", "flags.edit_production", "users.support", "breakglass.grant",
                            "privacy.manage", "admins.manage", "audit.view", "audit.export", "scorer.review", "radar.view", "radar.triage", "mira.view", "mira.manage"}),
        "ops": frozenset({"today.view", "system.view", "jobs.view", "jobs.run", "results.rebuild",
                          "pipelines.run", "dataquality.run", "settings.draft", "taxrules.draft", "refdata.edit",
                          "flags.edit_staging", "users.support", "breakglass.request", "radar.view", "mira.view"}),
        "support": frozenset({"today.view", "system.view", "jobs.view", "users.support", "breakglass.request", "privacy.manage", "radar.view", "mira.view"}),
        "reviewer": frozenset({"taxrules.approve", "refdata.taxclass"}),
    }


@pytest.mark.parametrize("role,permission,expected", [
    ("reviewer", "today.view", False), ("owner", "taxrules.approve", False),
    ("reviewer", "taxrules.approve", True), ("ops", "flags.edit_production", False),
    ("support", "privacy.manage", True), ("unknown", "today.view", False),
    ("owner", "unknown", False), ("Owner", "admins.manage", False),
    ("owner", "taxrules.edit", True), ("ops", "taxrules.edit", False), ("reviewer", "taxrules.edit", False),
    ("owner", "mira.view", True), ("owner", "mira.manage", True),
    ("ops", "mira.view", True), ("ops", "mira.manage", False),
    ("support", "mira.view", True), ("support", "mira.manage", False),
    ("reviewer", "mira.view", False), ("reviewer", "mira.manage", False),
])
def test_permissions_fail_closed(role, permission, expected):
    assert has_permission(role, permission) is expected
