"""Today adapters for the merged admin modules; pipelines awaits its owner."""
from app.services.admin import today as view
from app.services.admin import quality, privacy, sources_admin, mfc_admin, email_admin, system
from app.services.contacts.directory_queue import list_queue


def _line(kind, text, area, tone="warn"):
    return view.NeedLine(kind_label=kind, tone=tone, text=text,
                         link_label="Review →", link="/admin/" + area)


def _sources(db, now):
    rows = sources_admin.rows(db, view="all")
    changed = sum(r.state == "changed" for r in rows)
    return view.TodayContribution(view.TodayTile(key="sources", label="Outside sources",
        value=str(changed), tone="warn" if changed else "pos", note="Changed sources"),
        [_line("Outside sources", f"{changed} sources changed", "sources")] if changed else [], [])


def _quality(db, now):
    counts = quality.tiles(db, now)
    total = counts.source_differences + counts.units_differ + counts.held_folios + counts.stuck_cams_requests
    return view.TodayContribution(view.TodayTile(key="quality", label="Data quality", value=str(total),
        tone="warn" if total else "pos", note=f"{counts.held_folios} held folios"),
        [_line("Data quality", f"{total} items need review", "quality")] if total else [], [])


def _privacy(db, now):
    rows = [r for r in privacy.rows(db) if r.status not in {"done", "rejected"}]
    overdue = sum(view._utc(r.due_at) < now for r in rows)
    return view.TodayContribution(None, [_line("Privacy", f"{len(rows)} open requests, {overdue} overdue",
        "privacy", "neg" if overdue else "warn")] if rows else [], [])


def _reference(db, now):
    count = len(list_queue(db))
    return view.TodayContribution(None, [_line("Reference data", f"{count} entries need review", "reference")] if count else [], [])


def _mfc(db, now):
    row = mfc_admin.page(db, now)
    warning = row.limit > 0 and row.used * 100 >= row.limit * 90
    return view.TodayContribution(view.TodayTile(key="mfcentral", label="MF Central hits",
        value=f"{row.used} of {row.limit}", tone="warn" if warning else "neutral",
        note=f"{row.pct}% used"),
        [_line("MF Central", f"{row.pct}% of the quota used", "mf-central")] if warning else [], [])


def _email(db, now):
    row = email_admin.tiles(db, now)
    return view.TodayContribution(view.TodayTile(key="email", label="Emails sent, 30 days", value=str(row.sent),
        tone="warn" if row.bounced else "neutral", note=f"{row.bounced_pct}% bounced"),
        [_line("Email", f"{row.bounced} emails bounced", "email")] if row.bounced else [], [])


def _system(db, now):
    row = system.snapshot(db, now)
    lines = [_line("System", text, "system") for alert, text in (
        (row.backup.alert, "Backup needs attention"), (row.disk.alert, "Disk needs attention"),
        (row.memory.alert, "Memory needs attention"), (bool(row.secrets.missing),
            # Names only (never values), so the owner knows which server settings to add.
            "Required settings are missing: " + ", ".join(row.secrets.missing)),
        (not row.cron.matches or row.cron.stale, "Schedules need attention")) if alert]
    return view.TodayContribution(None, lines, [])


def register_providers():
    from app.services.admin.today_debt import register_provider
    from app.services.admin.scorer_v2_admin import register_provider as register_scorer_v2
    from app.services.admin.degraded import register_provider as register_degraded
    register_provider()
    register_scorer_v2()
    register_degraded()
    for order, (key, provider) in enumerate((("sources", _sources), ("quality", _quality),
        ("privacy", _privacy), ("reference", _reference), ("mfcentral", _mfc),
        ("email", _email), ("system", _system)), 1):
        if key not in view._PROVIDERS:
            view.register_today_provider(key, order * 10, provider)
