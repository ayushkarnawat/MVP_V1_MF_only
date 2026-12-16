"""DB-15 supplement: per-fund durations differ (the wire fixture uses 3.10 for every fund). Real rate_shock_move vs hand."""
import sys, os
from decimal import Decimal as D
sys.path.insert(0, os.getcwd())
from app.services.analytics.debt_scenario import rate_shock_move
funds = [("Liquid", 100000, "0.08"), ("Short duration", 150000, "1.90"), ("Corporate bond", 200000, "3.40"), ("Gilt long", 50000, "7.20")]
for pp in (D(1), D(2)):
    tot = D(0); v = sum(D(x[1]) for x in funds)
    for n, val, dur in funds:
        pct = rate_shock_move(D(dur), pp); rs = D(val)*pct/100; tot += rs
        print(f"+{pp}: {n:15} val={val} dur={dur} move={pct}% Rs {rs} (hand {-D(dur)*pp*D(val)/100})")
    wd = sum(D(x[1])*D(x[2]) for x in funds)/v
    print(f"+{pp}: TOTAL Rs {tot} = {tot/v*100:.4f}% ; value-weighted duration {wd:.4f} -> tile formula -(dur/100)*total*{pp} = {-(wd/100)*v*pp}")
