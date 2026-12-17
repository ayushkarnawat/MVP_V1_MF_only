# -*- coding: utf-8 -*-
"""Round-2 plan + lane packets. Run: python make_r2.py  (from this folder)."""
import subprocess, sys
from pathlib import Path
from tasks_r2 import T, RUNS, LANE
H = Path(__file__).resolve().parent; O = H.parent
PLAN = O.parent / "superpowers" / "plans" / "2026-12-17-qa-round2-fixes-plan.md"
BASE = "qa-fixes-rc1 (8492aff0) plus the round-2 PIN commit 940c5f56, branch release/qa-fixes-2"
ART = "Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html"
CX = "Docs/orchestration/2026-12-16-qf-common-rules-codex.md"
AG = "Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md"

def ref(n):
    return subprocess.run([sys.executable, str(O/"qa-fixes2-mockups"/"packet_ref_qf.py"), str(n)], capture_output=True, text=True, encoding="utf-8", cwd=O/"qa-fixes2-mockups").stdout.strip()

def task_md(k, full=False):
    d = T[k]; fe = d["lane"].startswith("A")
    s = f"### Task {k} ({d['item']}): {d['title']}\n\n**Files:**\n" + "".join(f"- {f}\n" for f in d["files"])
    s += f"\n**Interfaces:** {d['ifc']}\n\n"
    if d["copy"]: s += f"**New wording (owner-approved unless marked TODO(copy)):** {d['copy']}\n\n"
    s += f"- [ ] **Step 1: Write the failing tests** (exact names):\n" + "".join(f"  - `{x}`\n" for x in d["tests"])
    s += f"- [ ] **Step 2: Run them and see each fail for the stated reason** " + ("(Claude runs Vitest; you cannot, say so in the report).\n" if fe else "(`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).\n")
    s += f"- [ ] **Step 3: Implement.** {d['impl']}\n- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.\n- [ ] **Step 5: Claude commits** (you never run git).\n"
    if d["mock"] and full:
        for n in d["mock"]: s += f"\n#### Mockup {n} (build the After panel; Before is context)\n{ref(n)}\n"
    return s + "\n"

# ---------- the plan ----------
plan = f"""# QA Round-2 Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans. Execution here is Claude (orchestrator) with Codex (back end) and Antigravity (front end) lanes; each lane gets a packet generated from this plan (`Docs/orchestration/qa-fixes2-handoffs/`).

**Goal:** Fix what QA round 2 found on staging (build `qa-fixes-rc1`): the failing family Analytics PDF, the Add data and Add Investment flow, scorer table flags and rank, expense-ratio consistency, news and watchlist links, gold and property small items, and leftover clean-up.

**Architecture:** Four lanes off `release/qa-fixes-2`: C1 and C2 (Codex, `backend/**`) and A1 and A2 (Antigravity, `frontend/**`), with disjoint files; Claude merges, runs the API and front-end checks, and screenshots against the mockups. Every back-end change is additive (the old link `ls-staging` shares the API).

**Tech Stack:** FastAPI + SQLAlchemy (Python 3.14 venv), Alembic (no new migration this round; head stays `0099`), React 19 + TypeScript + Vitest, Playwright print pipeline.

**Spec:** `{ART}` (22 items R2-1 to R2-22, 12 mockups) and `Docs/orchestration/2026-12-17-qa-round2-report.md` (evidence B1 to B7).

## Global Constraints
- Base: {BASE}. Alembic head `0099`; this round adds no migration.
- Additive API changes only; no field removed, renamed or changed in meaning. Money is whole-rupee integers on contracts; decimals travel as strings.
- Copy: only strings listed under a task's wording line; `TODO(copy)` marks proposed wording awaiting owner approval. No em dashes in user text, no emoji, no advice wording.
- Look: calm and premium, one accent colour, existing tokens only (see `qa-fixes2-mockups/token-map.md`); desktop 1280 and 1440 px; mobile out of scope.
- Workers never run git; Codex runs no API/TestClient or Postgres tests (listed for Claude); Antigravity runs no shell at all.
- Off limits (manager-owned): holdings-history backfill, rankings rebuild, Tax D3/D4, Vault consent withdrawal, Caddy/CSP (R2-22), staging data loads (PIN file R2-10), the old link `ls-staging`.
- No stamp-duty or tax rate is ever guessed; tax engine waits for the CA.

## Review Focus (not covered by a task's own happy-path tests)
1. A family with 7 members and 28 print sections: the export must finish or name the stuck section within 60 s (tests: C1-1, A1-2).
2. An old API that lacks the new optional fields (`link_kind`, `not_ranked_reason`, `expense_ratio_value`): the screens must behave exactly as today (tests: A2-2, A2-3, A2-4).
3. A fund with no expense ratio at all, or only a stale one: no invented value, no percentile (test: C2-2).
4. Back button and refresh on the full import page for Add data and Add Investment (tests: A1-1).
5. A watchlist with 0, 1, 3 and 4 ticked funds (test: A2-5).

## File structure (who owns what; no file appears in two lanes)
- C1: `services/export/render.py`, `services/reports/tax_doc.py`, valuation append service, `services/dashboard/{{instrument_allocation,household_wealth}}.py`.
- C2: `scripts/jobs/refresh_ter_daily.py`, `services/fund_page/summary.py`, Explore key numbers and `report_card.py`, `services/explore/fund_updates.py`, insights builder, `services/analytics/scorer_v2/{{held_funds,pipeline}}.py`.
- A1: shell nav (`ImportProvider`, `AddDataMenu`, `MutualFundsFrame`, `InvestmentsClassRows`), `print/**`, tax copy files, `profile-v2/lib/profileNav.ts`, `HoldingsViewSwitch`, contacts copy, small copy files named in A1-5.
- A2: held-fund page, `features/fund-scores/**`, `features/explore/**` (ContextNumber, ReportCard, UpdatesList, Watchlist*), `features/gold/{{GoldDashboardPage,PastHoldingsTab}}`.
- Manager (prompts, not lanes): PIN load (R2-10), TER reload and rankings rebuild (R2-6), diagnosis for R2-14, CSP header (R2-22).

## Runs and order
Run 1 of each lane starts at once (4 lanes). Then: Claude merges into `release/qa-fixes-2`, runs checks, sends a fix run per lane, then a front-end/back-end integration pass, the adversarial review gate, tag `qa-fixes-rc2`, staging guide for the manager, QA round 3.
Held until the manager's diagnosis returns: R2-14 (chain estimated cost and the month line). Not built in run 1.

## Tasks
"""
for k in T: plan += task_md(k)
plan += """## Self-review
- Spec coverage: R2-1 (C1-1, A1-2), R2-2 (C1-2, A1-3), R2-3 (not built in run 1: waits for an owner pick of option A or B; default A will be a run-2 task), R2-4 (A1-1), R2-5 (A2-1), R2-6 (C2-1 plus manager reload), R2-7 (C2-5, A2-2), R2-8 (C2-2, A2-3), R2-9 (A2-2 removes the last user of the old Strong/Poor helper if any; else tidy in run 2), R2-10 (manager), R2-11 (calendar pickers: run 2, needs the shared DatePicker from round 1), R2-12 (C1-3), R2-13 (C1-4, A2 reads fields only), R2-14 (held), R2-15 (A2-6), R2-16 (A1-4), R2-17 (C2-3, A2-4), R2-18 (A2-5), R2-19 (A1-5), R2-20 (A1-6), R2-21 (C2-4; other parts run 2), R2-22 (manager).
- Types: `link_kind`, `not_ranked_reason`, `expense_ratio_value`, `expense_ratio_as_of` are named identically in the producing and consuming tasks.
"""
PLAN.write_text(plan, encoding="utf-8")

# ---------- packets ----------
for key, (lane, ids, title) in RUNS.items():
    br, folder = LANE[lane]; fe = lane.startswith("A"); ids = ids.split()
    p = f"# {'Packet' if fe else 'Handoff'} {key}: {title}\n\n"
    p += f"**Worker:** {'Antigravity (frontend only)' if fe else 'Codex (backend only)'}. **Folder to open:** `{folder}`. **Branch:** `{br}` (new, cut from `release/qa-fixes-2`). **Base:** {BASE}.\n"
    p += f"**Read in order:** `{AG if fe else CX}`, then `Docs/orchestration/ui-common-rules-{'antigravity' if fe else 'codex'}.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ). Where the standing rules say no new wording, this packet's wording lines win.\n"
    p += f"**Spec:** `{ART}` (item ids are in each task header; it wins over the task text) and `Docs/orchestration/2026-12-17-qa-round2-report.md` section B for the evidence.\n"
    p += f"**Never touch:** {'`backend/**`' if fe else '`frontend/**`'}, any file listed under another lane, the Off limits list in the plan.\n"
    p += f"**Task queue (in this order):** {', '.join(ids)}.\nLine numbers were read on the base; `git grep -n` is not available to you, so search by symbol and report if the code differs from the task.\n"
    p += "**Do not stop for small drift.** If the code differs a little from a task (a constant, a helper's format, a missing example file), follow what the code already does, list it under decisions and carry on. Stop a task only if it needs a file outside its Files list or contradicts the spec in a way that changes behaviour.\n"
    if not fe: p += "**Run tests like this** (the shared temp folder is locked for your sandbox): from `backend/`, `python -m pytest <file> -q -p no:cacheprovider --basetemp=.pytest-tmp`. Delete nothing; leave `.pytest-tmp` for Claude.\n"
    if fe: p += f"**Mockups:** open the files named under each mockup (`Docs/orchestration/qa-fixes2-mockups/mk-N.html`, `mk-N.png` light, `mk-N.dark.png` dark). The After panel is the build target.\n"
    p += "\n## Tasks\n\n" + "".join(task_md(k, full=True) for k in ids)
    p += "\n## Report format\n" + ("`CODEX REPORT: <key>`: status per task, files changed, tests (red-first, green), response example for every endpoint field you changed, decisions, API/Postgres tests under `For Claude to run`, open questions.\n" if not fe else "Per task DONE/BLOCKED, files changed, test files written, disagreements with the mockup, `TODO(copy)` list, what you could not check.\n")
    (H / f"{key}.md").write_text(p, encoding="utf-8")
    print(key, len(p))
print("plan", len(plan))
