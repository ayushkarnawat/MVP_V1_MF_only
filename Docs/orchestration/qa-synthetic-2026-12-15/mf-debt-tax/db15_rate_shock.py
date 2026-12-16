"""DB-15: +1% / +2% rate shock per fund on the repo's synthetic debt-wire household (real scenario engine),
then independent hand check: move% = -modified_duration * pp ; rupees = sleeve * move% / 100.
Run from <worktree>/backend:  python db15_rate_shock.py"""
import sys, os
from decimal import Decimal as D
sys.path.insert(0, os.getcwd())
from tests.api.debt_fixture import build_debt_fixture, SCENARIO_IDS
from app.db.session import get_db
from app.models.reference import Scenario
from app.services.analytics.scenario_engine import get_scenario_result_for_household
rt = build_debt_fixture()
try:
    db = next(rt.client.app.dependency_overrides[get_db]())
    sc = db.get(Scenario, SCENARIO_IDS['rate'])
    ids = [rt.household.asha_id, rt.household.dev_id]
    for pp in (D('1'), D('2')):
        r = get_scenario_result_for_household(db, sc, ids, rate_pp=pp)
        print(f"=== rate +{pp} pp (rate_change_pp={r.rate_change_pp})")
        tot_hand = D(0)
        for row in r.debt_rows:
            dur = D(row.modified_duration) if row.modified_duration is not None else None
            hand_pct = (-dur * pp) if dur is not None else None
            hand_rs = (D(row.value) * hand_pct / 100) if hand_pct is not None else None
            ok = hand_pct is not None and abs(hand_pct - D(row.move_pct)) < D('0.01') and abs(hand_rs - D(row.move_rupees)) < D('1.0')
            if hand_rs is not None and row.basis == 'duration': tot_hand += hand_rs
            print(f"{row.name[:34]:34} val={row.value:>10} dur={row.modified_duration} basis={row.basis} app={row.move_pct}%/{row.move_rupees} hand={hand_pct}%/{hand_rs and hand_rs.quantize(D('0.01'))} {'OK' if ok else 'DIFF'}")
        t = r.debt_total
        print(f"TOTAL value={t.value} app move={t.move_pct}% Rs {t.move_rupees}; hand sum Rs {tot_hand.quantize(D('0.01'))}")
finally:
    rt.close()
