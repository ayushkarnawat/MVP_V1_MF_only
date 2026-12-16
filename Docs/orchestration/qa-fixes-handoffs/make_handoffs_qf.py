"""Generate Codex handoffs and Antigravity packets for the QA fixes program from the plans.
Run from Docs/orchestration/qa-fixes-handoffs: python make_handoffs_qf.py"""
import re, subprocess, sys
from pathlib import Path

H = Path(__file__).resolve().parent
O = H.parent
PL = O.parent / "superpowers" / "plans"
BE = (PL / "2026-12-16-qa-fixes-backend-plan.md").read_text(encoding="utf-8")
FE = (PL / "2026-12-16-qa-fixes-frontend-packets-plan.md").read_text(encoding="utf-8")
BASE = "gold-dispersion-rc7 (1680b5cf, plus the contracts commit)"

def task(text, tid):
    m = re.search(rf"^### Task {re.escape(tid)}:.*?(?=^### Task |^## Lane |^## Self-review|\Z)", text, re.S | re.M)
    assert m, tid
    return m.group(0).strip()

CODEX = {
 "c1-run1": ("C1", "batch/q-c1-scorer-be", r"C:\Users\Dell\lanes\unifolio-q-c1", ["C1-1","C1-2","C1-3","C1-4","C1-5","C1-6"], "Scorer fixes: plan label, cost fallback, admin reasons, V1 gating, rank precision, not-scored reasons"),
 "c1-run2": ("C1", "batch/q-c1-scorer-be", r"C:\Users\Dell\lanes\unifolio-q-c1", ["C1-7"], "Scorer insight-line reminder email and the admin_reminders migration"),
 "c2-run1": ("C2", "batch/q-c2-money-be", r"C:\Users\Dell\lanes\unifolio-q-c2", ["C2-1","C2-2","C2-4","C2-5","C2-6","C2-8"], "One wealth function, real estate fields, gold estimate, XIRR hint, duplicate flag, small fixes"),
 "c2-run2": ("C2", "batch/q-c2-money-be", r"C:\Users\Dell\lanes\unifolio-q-c2", ["C2-3","C2-7"], "PASS 2: gold sentence and rate freshness, stamp duty (needs staging data answers)"),
 "c3-run1": ("C3", "batch/q-c3-mf-explore-be", r"C:\Users\Dell\lanes\unifolio-q-c3", ["C3-1","C3-2","C3-3","C3-4","C3-6","C3-7","C3-9"], "Overlap clamp, returns base, contact suggestions, debt tiles, Explore fit and ELSS, admin fixes"),
 "c3-run2": ("C3", "batch/q-c3-mf-explore-be", r"C:\Users\Dell\lanes\unifolio-q-c3", ["C3-5","C3-8"], "PASS 2: tax report failure and news links (need the manager's server checks)"),
}
AG = {
 "a1-run1": ("A1", "batch/q-a1-scorer-ui", r"C:\Users\Dell\ag-q-a1", ["A1-1","A1-2","A1-3","A1-4"], "Score card, not-scored states, disclaimer, fund-page layout"),
 "a2-run1": ("A2", "batch/q-a2-home-gold-ui", r"C:\Users\Dell\ag-q-a2", ["A2-1","A2-2","A2-6"], "Consent screen, Home headline and wealth bar, Data sources page"),
 "a2-run2": ("A2", "batch/q-a2-home-gold-ui", r"C:\Users\Dell\ag-q-a2", ["A2-3","A2-4","A2-5"], "Gold page, Real Estate page, Add property form"),
 "a3-run1": ("A3", "batch/q-a3-mf-pages-ui", r"C:\Users\Dell\ag-q-a3", ["A3-1","A3-2","A3-3","A3-4"], "What-If, Journal, two-decimal numbers, Profile Documents"),
 "a3-run2": ("A3", "batch/q-a3-mf-pages-ui", r"C:\Users\Dell\ag-q-a3", ["A3-5","A3-6"], "Contacts suggestions, debt empty states, tax report dialog (after A1 is merged)"),
 "a4-run1": ("A4", "batch/q-a4-nav-explore-ui", r"C:\Users\Dell\ag-q-a4", ["A4-1","A4-2","A4-4"], "Add data overlay, arrow and badges, news tab and percentile line"),
 "a4-run2": ("A4", "batch/q-a4-nav-explore-ui", r"C:\Users\Dell\ag-q-a4", ["A4-3","A4-5","A4-6"], "Explore fit card, SIP calculator, counts and admin fixes (after A2 run 1 is merged)"),
}
MOCK = {"A1-2":[1],"A1-3":[13,2],"A2-1":[3],"A2-2":[12,14],"A2-5":[11],"A3-1":[8],"A3-2":[7],"A3-4":[9],"A3-5":[10],"A4-1":[6],"A4-4":[4],"A4-5":[5]}
FIX = {"A1":"contract-a-score-card.json and contract-a-not-scored-index.json","A2":"contract-b-wealth.json (Home) and contract-d-gold-stamp.json (Gold, property)","A3":"contract-c-contacts.json (Contacts)","A4":"none (existing endpoints)"}

def ref(n):
    return subprocess.run([sys.executable, str(O/"qa-fixes-mockups"/"packet_ref_qf.py"), str(n)], capture_output=True, text=True, encoding="utf-8", cwd=O/"qa-fixes-mockups", env={**__import__("os").environ, "PYTHONIOENCODING":"utf-8"}).stdout

for key,(lane,br,folder,tasks,title) in CODEX.items():
    body = f"""# Handoff {key}: {title}

**Worker:** Codex (backend only). **Folder:** `{folder}`. **Branch:** `{br}`. **Base:** `{BASE}`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** {", ".join(tasks)}.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

""" + "\n\n".join(task(BE,t) for t in tasks) + """

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
"""
    (H/f"{key}.md").write_text(body, encoding="utf-8")

for key,(lane,br,folder,tasks,title) in AG.items():
    parts=[]
    mocks=[]
    for t in tasks:
        parts.append(task(FE,t))
        for m in MOCK.get(t,[]):
            if m not in mocks: mocks.append(m)
    body = f"""# Packet {key}: {title}

**Worker:** Antigravity (frontend only). **Folder to open:** `{folder}`. **Branch:** `{br}`. **Base:** `{BASE}`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** {FIX[lane]} in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** {", ".join(tasks)}.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

""" + ("\n\n".join(ref(m) for m in mocks) if mocks else "No mockup for these tasks; follow the task text and the existing screens.") + """

## Tasks (tests are written by you with file tools, then Claude runs them)

""" + "\n\n".join(parts) + """

---
**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
"""
    (O/"qa-fixes-packets"/f"{key}.md").write_text(body, encoding="utf-8")
print("handoffs", len(CODEX), "packets", len(AG))
