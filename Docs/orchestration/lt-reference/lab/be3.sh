D=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad; cd ~/lt-harness; cp $D/h_real2.py $D/v6/{cap3,pdf}.py .; cp $D/v6/h_after2.py backend2/
python3 - <<'P'
p='backend2/app/services/dashboard/snapshots.py'; s=open(p).read(); a='or any(r.is_partial and r.computed_at.date() < date.today() for r in rows)):'; assert a in s
s=s.replace(a,'or any(r.is_partial and r.computed_at.date() < date.today() for r in rows) or _price_arrived(db, rows)):')
s=s.replace('async def get_snapshots(','''def _price_arrived(db, rows):
    """Has a price that an incomplete month was missing been saved since? One question to our own database."""
    need = {}
    for r in rows:
        for sid in r.missing_scheme_ids or []:
            need[sid] = max(need.get(sid, r.snapshot_month), r.snapshot_month)
    if not need:
        return False
    from sqlalchemy import func
    first = dict(db.query(NavHistory.scheme_id, func.min(NavHistory.date)).filter(NavHistory.scheme_id.in_([uuid.UUID(x) for x in need]), NavHistory.nav >= 0).group_by(NavHistory.scheme_id).all())
    return any(uuid.UUID(k) in first and first[uuid.UUID(k)] <= m for k, m in need.items())


async def get_snapshots(''',1); open(p,'w').write(s)
P
P=~/cr-venv/bin/python
(timeout 45 $P cap3.py d 2>&1 | tail -3 & timeout 55 $P cap3.py l 2>&1 | tail -3 & for k in now after; do timeout 58 $P pdf.py 142 $k overlap-common-holdings 2>&1 | tail -3 | cut -c1-260; done & wait)
