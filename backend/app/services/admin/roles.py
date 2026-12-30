PERMISSIONS: dict[str, frozenset[str]] = {
    "owner": frozenset({
        "today.view", "system.view", "jobs.view", "jobs.run", "results.rebuild", "pipelines.run",
        "dataquality.run", "settings.draft", "settings.approve", "taxrules.draft", "taxrules.activate", "taxrules.edit",
        "refdata.edit", "refdata.taxclass", "flags.edit_staging", "flags.edit_production", "users.support",
        "breakglass.grant", "privacy.manage", "admins.manage", "audit.view", "audit.export", "scorer.review", "radar.view", "radar.triage", "mira.view", "mira.manage",
    }),
    "ops": frozenset({
        "today.view", "system.view", "jobs.view", "jobs.run", "results.rebuild", "pipelines.run",
        "dataquality.run", "settings.draft", "taxrules.draft", "refdata.edit", "flags.edit_staging",
        "users.support", "breakglass.request", "radar.view", "mira.view",
    }),
    "support": frozenset({
        "today.view", "system.view", "jobs.view", "users.support", "breakglass.request", "privacy.manage", "radar.view", "mira.view",
    }),
    "reviewer": frozenset({"taxrules.approve", "refdata.taxclass"}),
}


def has_permission(role: str, permission: str) -> bool:
    return permission in PERMISSIONS.get(role, frozenset())
