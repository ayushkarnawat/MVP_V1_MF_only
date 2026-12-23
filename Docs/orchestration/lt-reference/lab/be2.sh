S=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad
cd ~/lt-harness; rm -rf backend2; cp -r backend backend2; cp $S/v6/h_after2.py $S/v6/idx.py backend2/; cd backend2
python3 - <<'P'
p='app/services/dashboard/portfolio_schemas.py'; s=open(p).read(); a='class PortfolioSummaryResponse(Envelope):\n    members: list[MemberOut] | None\n'; assert a in s; s=s.replace(a,a+'    member_totals: list[dict[str, str]] | None = None\n'); open(p,'w').write(s)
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
s=s.replace(a,'or any(r.is_partial and r.computed_at.date() < date.today() for r in rows)):'); open(p,'w').write(s)
P
grep -n "^from datetime\|computed_at" app/services/dashboard/snapshots.py app/models/snapshot.py | head
export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt; ~/cr-venv/bin/python idx.py
