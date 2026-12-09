# Scorer V2 — resume from here

## UPDATE 2026-12-09 — read this first

**Build finished 9 Dec (night):** Scorer V2 is built, reviewed (Opus R2, findings fixed) and FROZEN as tag `sv2-rc` = `56265869b949f7f7f04a29ecf36502bd38cd71c9` (Alembic 0084, monthly job on the 22nd). The V1 retirement (migration 0085, back and front end) is prepared as tag `sv2-retire-rc` = `76a0db91fce96f798928dbb3f6e9ec73e97ca38d` and is deployed by the manager's Claude as step 14 of the guide, only after the staging checks pass. Staging guide and manager prompt: `Docs/orchestration/2026-12-09-staging-deploy-guide-scorer-v2.md`. Nothing deployed yet. Known: last full backend run was stopped at 36% by the owner's decision; one front-end cleanup-hang test (FundScoreSection) is open. Next: the manager's staging run and deploy record, then the owner's QA.

**The plans before Scorer V2 are built; Explore built the scorer's groundwork. The scorer itself is not started.**
MF new features are on staging (`mf-rc`); debt and Explore are built on the integration branch `batch/x4`
(tag `explore-rc`, to be re-cut; not merged to `leapswitch-redesign`, not deployed). What the code now
contains, what is not built and three small points to settle at the start of Phase 3 are in
`2026-12-03-scorer-v2-decisions-and-resolutions.md` **section 14**; the build plan page has a status
box at its top. No decision changed. **Next:** Phase 3 (pipeline, monthly job, QA hold), then Admin,
re-pointing the old surfaces, the PDF section, and the release that deletes V1.

**Execution status 9 Dec (late):** waves 0 and 1 are merged into `batch/sv2` (worktree `C:/Users/Dell/lanes/unifolio-sv2`); the lane board is `Docs/orchestration/2026-12-09-sv2-lane-board.md` and the history is in `delegation-log.md`. Nothing is deployed; staging is one combined deploy by the manager's Claude after the whole build.

**Implementation plans written 9 Dec (not started):** `Docs/superpowers/plans/2026-12-09-scorer-v2-master-plan.md` (gates, waves, budget rules), `…-backend-plan.md` (Codex, SB-1 to SB-17), `…-frontend-packets-plan.md` (mockups first, then Antigravity cards SF-1 to SF-6).

## UPDATE 2026-12-03 — read this first

**The spec is locked.** Everything settled is in
`2026-12-03-scorer-v2-decisions-and-resolutions.md` (this folder); the build plan page
`2026-12-01-scorer-v2-reconciliation-and-build-plan.html` was updated to match.

- **Weights corrected by Pratik (3 Dec):** the PDF's weights summed to 90%. Sortino is now
  15% and P/E 10%. The worked example's order barely moves; Nippon is 77.7 (Good, rank 2).
- **All 10 owner decisions made:** out-of-scope funds "Not scored yet"; V2's metric
  definitions everywhere (one library); fund level only, shown again wherever any older
  score was ever visible; IDCW via Growth twin; QA hold reviewed by the owner in Admin plus
  an email alert; Pratik's band words plus counsel; Sectoral one pool flagged (the 255-fund
  reclassifier is dropped, so the 22 Oct item 8 question below is closed); one dated 91-day
  T-bill series; one peer rule everywhere (6, flag 6 to 9, never merge); **replace V1 at
  once and delete all older scorer code in the same release.**
- **Pratik:** all 16 questions closed (the last four from his own spec text); an optional
  FYI note is drafted in the build plan page but is not sent (owner, 3 Dec). Nothing waits
  on him.
- **Second pass (3 Dec):** Explore builds the scorer's foundations and score display, switched
  off until V2's first month; PDF "Fund scores" section, Home band-drop card and band-change
  Insight approved; copy list approved (decisions file, section 12).
- **Other plans aligned 3 Dec:** Explore v3, debt funds (and its CA open items), P1-0b and MF
  Central. The built MF new features and Admin AD-2 plans are unchanged. Intern summary:
  `2026-12-03-scorer-v2-change-note-for-intern.md`.
- **Phase 0 staging counts: done 3 Dec** (decisions file, section 13): 9 of 11 categories score
  in both plans (Multi Cap flagged as a small peer group); Contra and Dividend Yield are under 6
  full-history funds and show "Not scored"; 128 schemes need a price gap repair (a gate before
  Explore's J2); 111 have no holdings file, so P/E is neutral and flagged. Every remaining step
  has a plan and a rule for each outcome (section 13.2). **Scorer V2 planning is closed.**
- **Next:** the debt plan (T-bill series), then Explore (scorer foundations, J1 and the gap
  repair), then Scorer V2.

## UPDATE 2026-12-01 (superseded in part by 3 Dec above)

**Scorer V2 restarted on a new spec.** Pratik (technical/financial co-founder) sent
`Unifolio_Fund_Score_v2_Developer_Specification_2026-11.pdf` (now in this folder). It
calls the 11-component `Updated_and_Approved_…md` design "Version 1.0" and replaces it
with **7 metrics in 5 buckets**, diversified-equity categories only, Direct and Regular
scored separately, missing component = 50 + flag, never merge categories, monthly run.

**Current plan and status: `2026-12-01-scorer-v2-reconciliation-and-build-plan.html`**
(this folder). It has the verdict, the spec transcribed, an arithmetic check (all 25 example
rows reproduce), the code-fit matrix, MF Central/CAS impact (none on the formula), roadmap
fit (build after the MF new features program and Explore), 16 questions for Pratik, 10
owner decisions, architecture, UI and build phases.

What this means for the history below:
- The item 8 Sectoral/Thematic (A)/(B) question no longer blocks V2.0 (sectoral/thematic is
  out of scope). It is still open for Explore's Sectoral pool.
- Annex items 1–13 are settled or moot (status table in the HTML, "Every October question, now").
- Tasks 10 and 11 are now planned in the HTML; task 12 (`jugaad-data`) is not needed for V2.0.
- The benchmark-coverage research (hybrid, gold, international, corporate bond) is parked
  for a later version, not wasted.
- The PE/PB feasibility doc's paste-ready snippet is stale: `valuation.py` now uses
  `VALUATION_MIN_COVERAGE = 0.60` and reads factsheet P/E first; V2 needs a computed-only
  monthly fund P/E.

**Next step: Phase 0.** Pratik answers P1–P16, the owner decides O1–O10, plus four staging
checks. No code yet. Build order: MF new features program → Explore → Scorer V2.

---

## 22 Oct state (historical)

**Status: ON HOLD since 2026-10-22, at Ayush's explicit request.** Not abandoned, not
deprioritized for a technical reason — there were too many non-trivial judgment calls
stacking up at once alongside other priorities, and he wants to make them with a clear
head in a dedicated session, not squeezed in. Zero code has been written for Scorer V2;
everything so far is planning/research docs, all now in this folder.

**If you are a future Claude/Codex session picking this back up: read this entire file
before reading anything else in this folder or touching any related code.** It tells you
exactly where the conversation stopped and what's genuinely decided vs. still open.

## What's in this folder

| File | What it is | Status |
|---|---|---|
| `Updated_and_Approved_Unifolio_Fund_Scoring_Methodology.md` | The approved spec: 11 weighted components across 7 buckets, percentile-ranked within SEBI category peers | Approved, final — do not re-litigate the weights/components themselves without a new explicit decision |
| `Scorer-v2-Calculation-Annex-Open-Questions.md` | The master open-questions tracker — Section A (judgment calls) items 1-9 all resolved; item 8 has one sub-decision still open (see below); Section B (items 10-12) and Section C (item 13) **not started** | In progress, paused mid-item-8 |
| `scorer-v2-pe-pb-feasibility-findings.md` | Valuation (PE/PB) component — fully closed 2026-10-21, paste-ready implementation code included | Closed, no action needed |
| `scorer-v2-benchmark-coverage-expansion-research.md` | Benchmark coverage for all 7 SEBI categories, the 4 risk-metric formulas (Down/Up Capture, Information Ratio), backend architecture for new benchmark data (`external_series_history` table) | Closed, no action needed |

Also relevant, not moved here (shared/repo-wide, not scorer-specific):
- `Docs/data-resources-reference.md` — repo-wide external data source index; check before researching any new data source from scratch.
- `DEFERRED_FEATURES.md` — has a Scorer V2 entry (points back here) and a separate, **general, not-scorer-specific** entry titled "Added 2026-10-22 (category-alias data bug — `scheme_universe.py`)" that surfaced during this planning work but affects the *live* V1 scorer and three other live features too. Worth fixing independently of whether/when Scorer V2 resumes.
- `backend/app/services/analytics/scheme_universe.py` — read, not touched. `canonical_category()`, `get_category_peers()`, `_CATEGORY_ALIASES`.

## The task list this work was tracked against (12 items)

1-7, 9: done. 8: in progress (see below). 10, 11, 12: not started.

1. Inventory every scorer-methodology doc (v1 and v2) — done.
2. Extract every scorer-related decision from `decisions.md` — done.
3. Extract every scorer-related deferred/open item from `DEFERRED_FEATURES.md`/`session.md` — done.
4. Compile master open-questions list — done, this is the annex doc.
5. Confirm valuation data substrate isn't a blocker — done.
6. Valuation (PE/PB) aggregator feasibility — done, fully closed, see the feasibility doc.
7. Architecture for the 4 net-new risk metrics — done, see the benchmark research doc.
8. **Resolve every open judgment call with Ayush — paused mid-way, see below.**
9. Re-review the entire approved methodology doc from scratch with Ayush — done.
10. Brainstorm/design the Scorer V2 frontend/UI rebuild — **not started.**
11. Brainstorm the data/compute architecture (precompute vs. on-demand, schema change) — **not started.**
12. Evaluate `jugaad-data` for broader NSE/stock-data needs beyond Scorer V2 — **not started.**

## Exactly where item 8 stopped

Items 1-7 and 9 of the annex doc's Section A are fully resolved and should not be
re-opened without new information. Item 8 (minimum peer-set widening) is resolved **except
for one live, unresolved sub-question** that surfaced on a closing re-audit and was still
being discussed when the pause happened:

**The open question:** fixing the Sectoral/Thematic category split (SEBI's 26-Feb-2026
circular split what used to be one "Sectoral/Thematic" category into two — "Sectoral
Fund" and "Thematic Fund" — but 174 of 255 live funds haven't been relabeled by their AMCs
yet, so a simple alias-table fix can't separate them) requires a **holdings-based
reclassifier** — new logic, not a data fix, since there's no field in AMFI's feed that
says which of the 174 legacy-labeled funds is actually single-sector vs. multi-sector
thematic.

Ayush already decided **yes, build the full reclassifier for all 255 funds** (not the
cheaper partial options of only fixing the 81 already-relabeled funds, or leaving all 255
as one combined bucket). What's still undecided is **scope**: `canonical_category()` and
`get_category_peers()` (the functions this reclassifier would have to change) are shared
infrastructure, already used today by **five live things**, not just the future Scorer V2:

- `scorer.py` — the live V1 scorer, in production
- `category_ranking.py` — a live analytics feature
- `fund_ranking.py` — a live analytics feature
- `scenario_engine.py` — the scenario-testing feature
- `amfi_factsheet_client.py` — factsheet matching

Two real options were on the table, each with genuine trade-offs, when the session paused:
- **(A) Fix it at the shared source** (`canonical_category()` itself) — correct for all
  5 features, since the 4 other live features are *also* currently treating pure-sector
  and cross-sector-thematic funds as peers, just unnoticed. Risk: regression-testing 4
  already-shipped, already-trusted live features because of a change motivated by a
  feature (Scorer V2) that isn't even live yet.
- **(B) Scope the reclassifier as a Scorer-V2-only override**, leaving the shared function
  and the 4 other live features untouched. Risk: creates two disagreeing sources of truth
  — category ranking could show a fund as "Sectoral/Thematic" while Scorer V2 shows it as
  "Thematic Fund," visible to a user looking at both screens.

**Pick up by asking Ayush which of (A) or (B) he wants**, then finish writing that
decision into the annex doc's item 8 (it currently documents both options with pros/cons
but no final pick), and only then move to Section B.

A related, separately-made decision (not blocked on the above): Solution-Oriented
Schemes (Children's Fund, Retirement Fund) stay **in scope** for Scorer V2 — they're
scored for existing, already-invested users even though the same Feb-2026 circular froze
new subscriptions into them. This lands them permanently in item 8's "low-confidence, no
merge" bucket rather than the "widen the peer set" bucket, since they'll never grow past
15 funds organically. This part is fully decided and written into the doc already.

## Section B and C — genuinely not started

Items 10-12 of the annex doc (proposed defaults, needs a sanity check before accepting)
and item 13 (a soft note) have not been discussed with Ayush at all this cycle. Don't
assume anything about them; read them fresh in the annex doc and start the same
one-by-one judgment-call conversation used for Section A.

## Standing rules that applied throughout this planning pass — keep applying them

- **Verify, don't recall.** The single biggest correction mid-session was a regulatory
  claim (SEBI's Contra/Value exclusivity rule) that turned out to be 8-months-stale
  because it came from trained-knowledge recall instead of a live check. Any claim about
  current SEBI rules, AMFI data shape, or similar external facts needs a live check before
  it goes in the doc as settled.
- **No implementation yet.** Per the project's standing instruction (`CLAUDE.md`), Scorer
  V2 build work is deferred to a dedicated future session. Fully-finalized, paste-ready
  code/spec text is fine to write directly into these docs (the feasibility doc already
  does this for Valuation); don't execute against or edit any backend file.
- **No defaults on real judgment calls.** Every open question in the annex doc that
  involves a genuine trade-off (scope, accuracy-vs-speed, product-scope) must go to Ayush
  explicitly, with real options and honest pros/cons, not a quiet pick.
- **Confirm-and-recheck before closing an item.** Items don't get marked "resolved" until
  a closing re-audit pass finds nothing left open — this caught two real mechanical bugs
  (the debt-duration merge logic) and the Contra/Value retraction above, on top of the
  Sectoral/Thematic and Solution-Oriented findings.
