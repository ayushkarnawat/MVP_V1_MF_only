# bash lab_setup.sh <this folder as /mnt/... path>; needs ~/lt-harness/base/backend (git archive HEAD backend)
L="$1"; H=~/lt-harness; cd $H; mkdir -p run; bash "$L/pgstart.sh" 2>&1 | tail -1
rm -rf be; cp -r base/backend be; cp "$L"/*.py be/; cd be
python3 - <<'P'
p='app/services/dashboard/portfolio_schemas.py'; s=open(p).read(); a='class PortfolioSummaryResponse(Envelope):\n    members: list[MemberOut] | None\n'; assert a in s
s=s.replace(a,a+'    member_totals: list[dict[str, str]] | None = None\n'); open(p,'w').write(s)
p='app/api/portfolio.py'; s=open(p).read(); a='''    return PortfolioSummaryResponse(
        **(_envelope(ctx, inputs, now_ist) | summary.__dict__), members=await _members(db, user, ctx, now_ist.date()),
    )'''; assert a in s
s=s.replace(a,'''    shown = await _members(db, user, ctx, now_ist.date())
    from decimal import Decimal
    from app.services.dashboard.portfolio_summary import quantize_amount
    t = {m.id: Decimal("0.00") for m in shown or []}
    for r in inputs.holdings:
        if str(r.household_member_id) in t and not r.nav_unavailable and r.current_value is not None:
            t[str(r.household_member_id)] += quantize_amount(Decimal(r.current_value))
    return PortfolioSummaryResponse(
        **(_envelope(ctx, inputs, now_ist) | summary.__dict__), members=shown,
        member_totals=[{"id": k, "value": str(v)} for k, v in t.items()] if shown is not None else None,
    )'''); open(p,'w').write(s)
p='app/services/dashboard/snapshots.py'; s=open(p).read(); a='or any(r.is_partial for r in rows)):'; assert a in s
s=s.replace(a,'or _partial(db, rows)):').replace('async def get_snapshots(','''def _partial(db, rows):
    import os
    bad = [r for r in rows if r.is_partial]
    if not bad or "6" not in os.environ.get("LAB", "").split(","):
        return bool(bad)
    if any(r.computed_at.date() < datetime.now(timezone.utc).date() for r in bad):
        return True
    from sqlalchemy import func
    need = {}
    for r in bad:
        for x in r.missing_scheme_ids or []:
            need[uuid.UUID(x)] = max(need.get(uuid.UUID(x), r.snapshot_month), r.snapshot_month)
    first = dict(db.query(NavHistory.scheme_id, func.min(NavHistory.date)).filter(NavHistory.scheme_id.in_(need), NavHistory.nav >= 0).group_by(NavHistory.scheme_id).all())
    return any(k in first and first[k] <= m for k, m in need.items())


async def get_snapshots(''',1); open(p,'w').write(s)
P
export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt
~/cr-venv/bin/python seed.py 2>&1 | tail -3; ~/cr-venv/bin/python idx.py 2>&1 | tail -1
