# P1-a: Add Family Member (A) and Overview with the Portfolio Synopsis (01) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first (`2026-12-01-mf-new-features-master-plan.md`, `2026-12-01-mf-cross-plan-contracts.md`, `2026-12-01-mf-antigravity-packet-standard.md`). This plan runs the orchestrator and workers strategy: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the UI from very detailed packets.**

**Goal:** Two things on top of the shared source layer. (A) A person can be added by hand (name and relationship only), is pushed straight on to their statement, and stays visibly "No statements yet" until one arrives, with the persistent nudge and the MF Central slot hidden behind its flag. (01) Today's Overview gets one added band, "At a glance" (Spread, Mix, Members over What's big, What's small), plus a small NAV-date chip on the Total value tile; nothing else on the Overview changes.

**Architecture:** No migration. Back end: three additive response fields (`created_at`, `has_statements` on household members, `flags` on `/auth/me`), one new service `services/freshness.py` (contract names), one additive `synopsis` block on the existing portfolio-insights route (computed only on request, so Home's existing callers keep their speed), and a narrow change in people resolution so a manual member is matched by the later statement. Front end: a neutral `components/members/` folder for the Add member dialog (props only, so Profile and the shell picker both use it), Family Members regions in `features/profile-v2/`, and a `SynopsisBand` in `features/mutual-funds/overview/` fed by the insight route. "No statements yet" is computed from confirmed imports, never stored.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, pytest; React 19, TypeScript, Vitest (`fireEvent` only), Tailwind tokens, lucide-react. No new dependency.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` as committed in `cbcf5189`, section 4 items **A** (Add family member, manual) and **01** (Overview with the portfolio synopsis), including the "Layout after your 1 Dec review". Mockup sets (authoritative, see the packet standard): `A` states 1 to 6, `AM` states 1 to 9, `OV` states 1 to 12 (the redrawn "At a glance" card; sets `SO` and `01` are superseded history and never implemented).

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to this plan, copied from the spec:

- A: name and relationship only; **no PAN in the dialog** (Q19). Relationship chips in the mockup order: Spouse, Child, Parent, Sibling, Other ("Other" asks "Describe the relationship"). A name matching an existing member **warns and still allows** adding ("Add anyway"); an empty name blocks. "Make this person Head of Family" stays deferred. The nudge: "Remind me in 3 days" hides the card for 3 days and **cannot be dismissed for good** while the member has no data; after 7 days one in-app reminder and the monthly email (10th) list them under "Not added yet" (the reminder and email belong to P1-b). The first route a member uses becomes their default Update route (P1-b reads it).
- 01: one band **under the strip**, after it nothing moves: strip, value graph, SIPs, Mutual Funds table, Sold funds, AMC Allocation, Family Members, Quick Insights stay exactly as today. The only change to an existing part is the **"NAV 25 Nov" chip on the Total value tile**. The strip's one-line sentence moves into the band's Spread zone. "pp" is never used; differences are written with %.
- Unique funds are **distinct by ISIN** (a scheme in 3 folios counts once); folios are a new count; **joint folios belong to one member today, so nothing is counted twice and family total = sum of members** (for money and folios; unique funds in the family is not the sum, a fund held by two members counts once).
- The small-holding line is the setting `overview.small_holding_pct` (2); "under" means strictly below. Meanings sit in place under each number, so there is **no "how is this worked out" pop-up**; the data still carries `method`, `source` and `as_of` on every figure. The only pop-up is the full "Funds under 2%" list.
- Freshness settings `freshness.amber_days` 30, `freshness.red_days` 35; the amber line shows only when a member is outdated (more than 35 days). MF Central text and buttons appear **only while the flag `mfcentral` is on**.
- Standard line on new screens: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks." (the band is on an existing page that already carries the page's own lines; no extra line is added to the band; flagged as new-string question N1 below).

## Review Focus

1. **A fund counted twice in the band:** a scheme in 3 folios, two scheme rows with one ISIN, or a fund held by two members shown as 2 funds, and joint folios or family totals that do not equal the sum of the members. [Task PA-10]
2. **A small-holding line that moves or is hard-coded:** the 2% must come from `overview.small_holding_pct`; exactly 2.00% is not "under"; a one-fund portfolio has nothing under it. [Task PA-10]
3. **A figure with no method, source or as_of**, or a band that reads a CAS-only field so an MF Central-only member renders blank zones. [Tasks PA-10, PA-11]
4. **"No statements yet" stored or out of step with freshness:** the state must be computed from confirmed imports (CAS or MF Central), flip the moment a statement is confirmed, and agree with `member_freshness().status == "no_statements"`. [Tasks PA-1, PA-9]
5. **A later statement creating a second person** instead of matching the hand-added member (CAS path and MF Central path), or silently attaching to the wrong one when two members share a name. [Task PA-8]

## Waits for

- **Wave 1 (A, Tasks PA-0 to PA-7):** nothing but today's code. Starts with the wave-1 lanes (AG-1; the back-end tasks run on whichever Codex lane is free after Codex-5's P1-c1 task).
- **Wave 2 (01 and the people-matching and freshness tasks, PA-8 to PA-15):** P1-0a merged (`services/settings.py`: `get_setting`, `flag_enabled`) and P1-0b merged (`services/import_/coverage.py`: `coverage_for_member`; the MF Central import path). Also the debt plan's classifier gate (master Task M2 step 4): if its P0 has merged, `mix_for_band` (PA-11) calls the classifier; if not, it keeps today's rules behind the same function and the debt plan's Q35 stays the owner's decision. This plan never picks a debt answer.
- P1-b extends `services/freshness.py` after PA-9; P2-b1 (X) owns the section ids (PA-15 only declares the print need).

## Branches and folders

Integration branch `batch/p1-a` cut from `mf-candidate`; back-end lane `batch/p1-a-be`; red-test lane `batch/p1-a-rt`; Antigravity clone `C:\Users\Dell\ag-p1-a` with branches `ag/p1-a-<screen>` merged into `batch/p1-a`. Worktrees `C:\Users\Dell\lanes\unifolio-p1-a[-be|-rt]`. Lane name for the check script: `p1-a` (Claude adds the `case` line, master Task M1). Every worker prompt carries above its code block: worker, project folder to open, branch, new or reuse.

## File Structure

| File | Create / Modify | Responsibility |
|---|---|---|
| `backend/app/services/dashboard/schemas.py` | Modify (`HouseholdMemberResponse`, line 21) | Additive `created_at`, `has_statements`. |
| `backend/app/services/dashboard/household_members.py` | Modify (`member_to_response`, line 109; new `statement_member_ids`) | Fill the two fields; one grouped query for the list. |
| `backend/app/api/dashboard.py` | Modify (lines 99 to 141) | Pass the computed set to `member_to_response`. |
| `backend/app/services/auth/schemas.py`, `backend/app/api/auth.py` | Modify (`MeResponse` line 240, `_me_response` line 685) | Additive `flags: dict[str, bool]` (question C6). |
| `backend/app/services/freshness.py` | Create | `member_freshness`, `members_added_without_statements` (contract names). |
| `backend/app/services/import_/manual_members.py` | Create | `find_manual_member(members, person)`: the manual-member match rule. |
| `backend/app/services/import_/people_resolution.py`, `confirm_people.py` | Modify (one call each, after P1-0b; both files named in the ownership map or adjacent to it) | Use `find_manual_member`. |
| `backend/app/services/dashboard/synopsis.py`, `synopsis_schemas.py` | Create | Pure band computations and their Pydantic shapes. |
| `backend/app/services/dashboard/portfolio_insights_schemas.py`, `backend/app/api/portfolio_insights.py` | Modify | Optional `synopsis` on the response; `?include=synopsis`. (The master plan names `services/analytics/portfolio_insights.py`; the live files are these, conflict C2.) |
| `backend/tests/...` | Create/Modify | Listed per task. |
| `frontend/src/components/members/{AddMemberDialog.tsx,addMemberCopy.ts,NewPersonStepBar.tsx,MfCentralFetchDialog.tsx}` | Create | Props-only UI shared by Profile and the shell picker (no feature import). |
| `frontend/src/features/auth/types.ts` | Modify | `HouseholdMember.created_at`, `has_statements`; `MeResponse.flags`. |
| `frontend/src/lib/featureFlags.ts` | Create | `flagEnabled(me, key)`. |
| `frontend/src/features/profile-v2/lib/{duplicateName.ts,noStatementsNudge.ts,addedLabel.ts}` | Create | Name check, 3-day snooze, "Added ..." label. |
| `frontend/src/features/profile-v2/components/{FamilyStrip.tsx,MemberCard.tsx}`, `pages/FamilyPage.tsx` | Modify | Tile, chip and button, nudge card, dialog wiring. |
| `frontend/src/features/profile-v2/components/NoStatementsCard.tsx` | Create | The persistent nudge card. |
| `frontend/src/shell/nav/{MemberPickerDialog.tsx,ImportProvider.tsx}` | Modify (Claude) | "+ Add a new person" row and the carry-on flow. |
| `frontend/src/features/mutual-funds/overview/{synopsisCopy.ts,synopsisLogic.ts,SynopsisBand.tsx,WeightLadder.tsx,SmallFundsPanel.tsx,NoStatementsPrompt.tsx}` | Create | Copy, pure helpers, band, ladder, panel, member prompt. Six source files, so `guards.test.ts` goes **70 to 76** (Claude, at merge). |
| `frontend/src/features/mutual-funds/overview/{OverviewPage.tsx,SummaryStrip.tsx}` (+ tests, `__baselines__/summaryText.json`) | Modify | Band after the strip; NAV chip; strip sentence no longer passed. |
| `frontend/src/features/mutual-funds/{api.ts,types.ts}`, `fixtures/synopsis.ts` | Modify / Create | `getPortfolioSynopsis`, types, fixtures (one per state). |
| `frontend/src/lib/pageSections.ts` | Modify (Claude, declares the need only) | First entry of `overview`: id `overview-at-a-glance`, title "Portfolio at a glance". |

## Task list

| Id | What | Builder | Size | Gate |
|---|---|---|---|---|
| PA-0 | Branches, folders, baseline, drift check | Claude | 0.25 d | |
| PA-1 | Member response: `created_at`, `has_statements`; duplicates allowed | Codex-BE | 0.5 d | G1 |
| PA-1b | `flags` on `/auth/me` (drop if P1-0a already ships it) | Codex-BE | 0.25 d | G1 |
| PA-2 | A foundation: dialog copy, name check, nudge helpers, types, fixtures, red tests | Codex-RT | 0.5 d | |
| PA-3 | A screen 1: tile, Add member dialog, errors, success step, toast (A 1 to 5, AM 1) | Antigravity | 1 d | G2, M3 |
| PA-4 | A screen 2 foundation: nudge card, chip, row, MF Central dialog red tests | Codex-RT | 0.5 d | |
| PA-5 | A screen 2: Family Members no-statements regions (AM 2, 3, 5, 9) | Antigravity | 1 d | G2, M3 |
| PA-6 | A screen 3 foundation and step bar (A 6, AM 7, AM 8) red tests | Codex-RT | 0.25 d | |
| PA-6b | A screen 3: step bar and carry-on header | Antigravity | 0.5 d | G2, M3 |
| PA-7 | Shell wiring: picker row, carry-on flow, strip tile route, guard counts | Claude | 0.5 d | |
| PA-8 | People match: manual member found by a later CAS or MF Central statement | Codex-BE | 0.75 d | G1 |
| PA-9 | `services/freshness.py` | Codex-BE | 0.5 d | G1 |
| PA-10 | Synopsis computations (pure) | Codex-BE | 1 d | G1 |
| PA-11 | Look-through fields, source line, stale members, route wiring | Codex-BE | 1 d | G1 |
| PA-12 | Band foundation: types, copy, logic, api, 12 fixtures, red tests, baselines | Codex-RT | 1 d | |
| PA-13 | Band screen (OV 1 to 10) | Antigravity | 3 d | G2, M3 |
| PA-14 | NAV chip, member prompt, page wiring (OV 11, 12) | Antigravity | 0.5 d | G2, M3 |
| PA-15 | Declare section id, guard counts, export print need, integration review, fidelity gate | Claude | 0.5 d | G3 |

A totals about 4 days and 01 about 6 to 7 days, inside the spec sizes (3 to 4 d and 5 to 7 d).

---

## Task PA-0: Branches and baseline (Claude)

- [ ] **Step 1:** cut `batch/p1-a` from `mf-candidate`; create the lanes above; run `wave-fe-check.sh p1-a types` on the untouched lane.
- [ ] **Step 2:** record baselines: `pytest tests/services/dashboard tests/services/import_/test_people_resolution.py tests/api/test_portfolio_insights_routes.py` and `wave-fe-check.sh p1-a test features/mutual-funds features/profile-v2 shell/nav`; note drift from this plan (the file paths in the File Structure table were verified on 1 Dec).

## Task PA-1: Member response: created_at, has_statements (Codex-BE, wave 1)

**Files:** Modify `backend/app/services/dashboard/schemas.py`, `household_members.py`, `backend/app/api/dashboard.py`. Test: `backend/tests/services/dashboard/test_household_members.py`, `backend/tests/api/test_dashboard_routes.py`.

**Interfaces:**
- Consumes: `create_household_member(db, user_id, name, relationship, relationship_other_label=None) -> HouseholdMember` (origin MANUAL for non-self); `Import` rows with `status == ImportStatus.CONFIRMED` (the same rule as `aggregate._has_data`).
- Produces: `HouseholdMemberResponse.created_at: datetime | None = None`, `HouseholdMemberResponse.has_statements: bool = True`; `statement_member_ids(db: Session, user_id: uuid.UUID) -> set[uuid.UUID]` (one query: members of the user having a confirmed import); `member_to_response(m, user=None, *, has_statements: bool | None = None)`; when `None` it asks the database for that one member. Both ways in: an import of any source is an `Import` row, so CAS-only, MF Central-only and mixed members all read the same; only confirmed ones count.

- [ ] **Step 1: Write failing tests** (names and assertions):
```python
def test_manual_member_is_listed_with_no_statements_and_a_created_at(db_session):
    user = _user(db_session)
    m = create_household_member(db_session, user.id, "Arjun Sharma", Relationship.CHILD)
    out = member_to_response(m, user, has_statements=False)
    assert (out.origin, out.has_statements, out.created_at) == ("manual", False, m.created_at)

def test_has_statements_is_computed_from_confirmed_imports_not_stored(db_session):
    assert not hasattr(HouseholdMember, "has_statements")
    _add_import(db_session, member, ImportStatus.PENDING)
    assert member.id not in statement_member_ids(db_session, user.id)
    _add_import(db_session, member, ImportStatus.CONFIRMED)
    assert member.id in statement_member_ids(db_session, user.id)

def test_a_duplicate_name_is_allowed_not_blocked(db_session):
    a = create_household_member(db_session, user.id, "Priya Sharma", Relationship.SPOUSE)
    b = create_household_member(db_session, user.id, "Priya Sharma", Relationship.SIBLING)
    assert a.id != b.id

def test_list_route_has_statements_matches_member_status_has_data(client):  # api file
    # three members, one confirmed import: [m["has_statements"]] == [s.has_data for s in get_member_statuses(...)]

def test_manual_member_with_no_folios_can_be_removed(client):  # DELETE /household-members/{id}/portfolio?remove_member=true -> 200, member gone
def test_second_self_is_still_409_and_blank_name_still_422(client): # existing behaviour pinned
```
- [ ] **Step 2: Run** `cd backend && pytest tests/services/dashboard/test_household_members.py tests/api/test_dashboard_routes.py -v`. Expected: FAIL (`TypeError: member_to_response() got an unexpected keyword argument 'has_statements'`; `ImportError: statement_member_ids`). Codex reports BLOCKED for the `client` tests; Claude runs them.
- [ ] **Step 3: Implement** as in Interfaces. The list route calls `statement_member_ids` once and passes the flag per member (no per-member query); the create and profile routes pass `has_statements=False` and the database answer respectively.
- [ ] **Step 4: Run** the same files. Expected: PASS (Claude runs the API ones).
- [ ] **Step 5: Commit** `git add backend/app/services/dashboard/schemas.py backend/app/services/dashboard/household_members.py backend/app/api/dashboard.py backend/tests/services/dashboard/test_household_members.py backend/tests/api/test_dashboard_routes.py` and `git commit -m "feat(a): household member response carries created_at and a computed has_statements"`.

## Task PA-1b: flags on /auth/me (Codex-BE, wave 1; conflict C6)

**Files:** Modify `backend/app/services/auth/schemas.py` (`MeResponse`), `backend/app/api/auth.py` (`_me_response`). Test: `backend/tests/api/test_auth_me.py`. **Skip this task if P1-0a already ships a public flag read; the front end only needs `flagEnabled(me, "mfcentral")`.**

**Interfaces:** Consumes `flag_enabled(db, key, *, account_id=None) -> bool` (P1-0a; until it merges the field is `{}`). Produces `MeResponse.flags: dict[str, bool] = {}` with the keys `mfcentral` only (never a list of every flag).

- [ ] **Step 1: Failing tests:** `test_me_flags_has_mfcentral_false_by_default`; `test_me_flags_true_for_an_allow_listed_account_only`; `test_me_flags_never_lists_other_flags` (keys == `{"mfcentral"}`).
- [ ] **Step 2: Run** `cd backend && pytest tests/api/test_auth_me.py -v -k flags`. Expected: FAIL (`KeyError: 'flags'`).
- [ ] **Step 3: Implement.** **Step 4: Run.** Expected: PASS (Claude runs).
- [ ] **Step 5: Commit** the three paths above plus the test file, message `feat(a): /auth/me reports the mfcentral flag`.

## Task PA-2: A foundation (Codex-RT, wave 1)

**Files:** Create `frontend/src/components/members/addMemberCopy.ts`; `frontend/src/features/profile-v2/lib/{duplicateName.ts,noStatementsNudge.ts,addedLabel.ts}` with tests; `frontend/src/lib/featureFlags.ts` (+ test); `frontend/src/features/profile-v2/fixtures/addMember.ts` (not scanned); red tests `frontend/src/components/members/AddMemberDialog.test.tsx`. Modify `frontend/src/features/auth/types.ts` (`created_at: string | null`, `has_statements: boolean` on `HouseholdMember`; `flags?: Record<string, boolean>` on `MeResponse`).

**Interfaces (Produces):**
```ts
export type AddMemberRelationship = "spouse" | "child" | "parent" | "sibling" | "other";
export function sameNameAs(existingNames: readonly string[], typed: string): string | null; // the existing name, or null
export const SNOOZE_DAYS = 3;
export function isSnoozed(memberId: string, now: Date): boolean;      // localStorage in try/catch; false when storage is unavailable
export function snooze(memberId: string, now: Date): void;
export function addedLabel(createdAt: string | null, now: Date): string | null;
export function pronouns(): { subject: "they"; possessive: "their" };  // question C9
export function flagEnabled(me: { flags?: Record<string, boolean> } | null, key: string): boolean;
```
- `sameNameAs`: case-insensitive, whitespace collapsed, ignores punctuation; "priya  sharma." matches "Priya Sharma"; an empty typed value returns `null`.
- `addedLabel`: under one hour "Added just now"; same IST day "Added today" (new); the day before "Added yesterday" (new); 2 or more days "Added N days ago"; `null` input gives `null`.

**Strings (`addMemberCopy.ts`, verbatim from `A` 2 to 5 and `AM` 1):** "Add family member"; "Track their investments alongside yours. You can add their statement now or later."; "Full name"; "e.g. Arjun Sharma"; "Relationship to you"; chips "Spouse", "Child", "Parent", "Sibling", "Other"; "Describe the relationship"; "e.g. Cousin"; "Enter a relationship so we can label this member."; "A member called {name} already exists. Add anyway only if this is a different person."; "No PAN or contact details needed now. We match this person automatically when their statement arrives."; "Cancel"; "Add member"; "Add anyway"; "{first} added to your family." with the link "Add {his} statement" (the mock's "Add his statement" becomes "Add their statement"); success step: "{first} is now in your family"; "Add her statement now so her funds count in the family totals. It takes about 5 minutes." (becomes "Add their statement now so their funds count in the family totals. It takes about 5 minutes."); "Add {first}'s statement"; "Request a CAS from CAMS, or upload one you already have"; "Fetch from MF Central"; "Needs {first}'s PAN and the mobile or email on her folios · one OTP" (becomes "... on their folios ..."); "Shown only when MF Central is live" (a design tag, never rendered in production; see N2); "You can also do this later from Profile › Family Members."; "Later".

- [ ] **Step 1: Write failing tests.** `duplicateName.test.ts`: `matches_ignoring_case_spaces_and_dots`, `empty_is_not_a_match`, `a_different_surname_is_not_a_match`. `noStatementsNudge.test.ts`: `snooze_hides_for_exactly_three_days` (now+3d minus 1 s is snoozed, now+3d is not), `snooze_is_per_member`, `a_throwing_storage_means_not_snoozed_and_no_crash`. `addedLabel.test.ts`: the five labels above. `featureFlags.test.ts`: `false_when_me_is_null_or_flag_missing`, `true_only_when_the_value_is_true`. `AddMemberDialog.test.tsx` (red, fixtures from `fixtures/addMember.ts`): `shows_every_string_of_the_empty_state_verbatim` (A 2), `add_member_is_disabled_until_name_and_relationship` (`mf-a-submit` has `disabled`), `name_in_focus_on_open`, `a_matching_name_shows_the_warning_and_the_primary_button_reads_Add_anyway_and_still_submits` (A 4), `other_requires_a_label_and_shows_the_error_text`, `success_step_lists_add_statement_then_later_and_no_mf_central_row_when_the_flag_is_off`, `success_step_shows_the_mf_central_row_when_the_flag_is_on`, `carry_on_mode_skips_the_success_step_and_calls_onCreated`, `escape_closes`, `no_pan_field_exists` (no input with name or label containing "PAN").
- [ ] **Step 2: Run** `wsl.exe -d Ubuntu -- bash "<ROOT>/Docs/orchestration/wave-fe-check.sh" p1-a test components/members features/profile-v2/lib lib/featureFlags.test.ts`. Expected: FAIL (`Failed to resolve import "./addMemberCopy"`).
- [ ] **Step 3: Implement** the helpers and the copy file (the component itself is PA-3). Commit the red test lane. Fixtures: members Rahul, Priya, Asha and Arjun (invented), one named fixture per state: `emptyDialog`, `filledDialog`, `duplicateWarning`, `otherNeedsLabel`, `successFlagOff`, `successFlagOn`.
- [ ] **Step 4: Run** the helper tests. Expected: PASS; the component test stays red until PA-3.
- [ ] **Step 5: Commit** `git add frontend/src/components/members/addMemberCopy.ts frontend/src/components/members/AddMemberDialog.test.tsx frontend/src/features/profile-v2/lib frontend/src/features/profile-v2/fixtures/addMember.ts frontend/src/lib/featureFlags.ts frontend/src/lib/featureFlags.test.ts frontend/src/features/auth/types.ts` then `git commit -m "test(a): add family member foundation and red tests"`.

## Task PA-3: Antigravity card, screen 1: tile, dialog, errors, success step

**Reference:** `A` states 1, 3, 4, 5 and `AM` state 1 (`A/01-profile-tile`, `A/02-dialog-empty`, `A/03-dialog-filled`, `A/04-dialog-errors`, `A/05-added-no-statements-yet`, `AM/01-added-push-to-add-statement`; `.html`, `.png`, `.dark.png`, `.tree.json`). The mockup wins; the live Family page is built differently from the mock's page chrome (conflict C3), so this card builds only the regions named here inside the live page. **Route:** `/profile/family`.

**Component tree and files:** `components/members/AddMemberDialog.tsx` (props `{isOpen, existingNames, mfCentralOn, firstNameFor, onCreate(name, relationship, otherLabel?) => Promise<{id; name}>, onAddStatement(id), onFetchMfCentral?(id), onLater(), onClose(), carryOn?}`); `FamilyStrip.tsx` (the tile); `FamilyPage.tsx` (wiring, toast).

**Region list (top to bottom), read from the reference markup:**
- **Strip tile (A 1):** replaces the dashed "Add statement" tile. Same `width:110px; padding:8px; border-radius:12px; gap:6px; text-align:center`; the dashed circle (`.av.dashv`, 52px) with a lucide user-plus icon; name line `sm b6` "Add family member"; caption `xs mu` "Name and relation". Opens the dialog. testid `mf-a-add-tile` (the old `add-statement-tile` id goes; its tests are replaced in the red lane).
- **Dialog card (`.dlg`):** header row `fb` with `h2` "Add family member", sub `sm mu` margin-top 4 "Track their investments alongside yours. You can add their statement now or later.", close X at the right; field "Full name" (label `lbl`, input `inp`, placeholder "e.g. Arjun Sharma"; warning state `inp wn` with hint `hint w`); "Relationship to you" chips `chip k-m` `padding:6px 14px; font-size:13px`, selected chip `k-pos` with `outline:1.5px solid var(--ac)`; for Other: field "Describe the relationship" (error state `inp err`, hint `hint e`); info banner `ban b-i` with the "No PAN or contact details needed now..." line; footer `f` right-aligned: Cancel (`btn q`), primary (`btn`) "Add member" (disabled until both fields) or "Add anyway" in the duplicate state.
- **Toast (A 5):** bottom `toast` "{First} added to your family." and link "Add their statement"; the new member shows in the strip as `{First}` / `Child · no data` and the highlighted row `background:var(--posbg)` (the row itself is PA-5).
- **Success step (AM 1):** the dialog turns into: 56px check tile (`tile-ic`, `--posbg`/`--pos`), `h2` "{First} is now in your family", `sm bd` line; then a column of rows (`padding:12px 14px; border-radius:12px`): row 1 `border:1.5px solid var(--ac); background:var(--posbg)` "Add {First}'s statement" with its `xs mu` sub line and a chevron; row 2 `border:1px solid var(--ibd)` "Fetch from MF Central" (**not rendered at all when the flag is off**); footer `fb`: `xs mu` "You can also do this later from Profile › Family Members." and the text button `btn q` "Later".

**States table:**

| State | Trigger | Strings that show |
|---|---|---|
| Empty (A 2) | tile click | header, empty fields, disabled "Add member", banner |
| Filled (A 3) | fixture `filledDialog` | "Arjun Sharma", chip Child selected, "Add member" enabled |
| Duplicate and Other error (A 4) | fixture `duplicateWarning` | warning hint, "Describe the relationship" with error, "Add anyway" |
| Added (A 5) | create resolves in profile | toast, strip `{First}`, row highlight |
| Success, flag off / on (AM 1) | create resolves | success step without / with the MF Central row |

**Test ids:** `mf-a-add-tile`, `mf-a-dialog`, `mf-a-name`, `mf-a-name-warn`, `mf-a-rel-chip` (each, `data-value`), `mf-a-other-label`, `mf-a-other-error`, `mf-a-banner`, `mf-a-cancel`, `mf-a-submit`, `mf-a-toast`, `mf-a-toast-action`, `mf-a-success`, `mf-am-success-add`, `mf-am-success-mfc`, `mf-am-success-later`. Buttons carry `data-clickable` and `data-effect` (open, close, submit, navigate).

**New strings (not in any mockup; owner to confirm):** "Added today", "Added yesterday" (PA-2), "their/them" wording (C9), the create failure line "Could not add this person. Please try again." (`role="alert"`), the sr-only dialog title is "Add family member".

**Allowed files:** `components/members/AddMemberDialog.tsx`, `components/members/AddMemberDialog.module.css` (tokens only), `features/profile-v2/components/FamilyStrip.tsx`, `features/profile-v2/pages/FamilyPage.tsx`. **Forbidden:** everything else, the red tests, `backend/**`, the shell. **Fidelity gate:** master Task M3 against the five reference states at 1440, 1280 and 1536, light and dark.

- [ ] **Step 1:** shows the red tests of PA-2 failing; **Step 2:** builds until `wave-fe-check.sh p1-a test components/members features/profile-v2` passes; **Step 3:** `types` and `lint`; **Step 4:** report block.

## Task PA-4: Screen 2 foundation (Codex-RT, wave 1)

**Files:** Create `features/profile-v2/components/NoStatementsCard.test.tsx`, `MemberCard.noStatements.test.tsx`, `components/members/MfCentralFetchDialog.test.tsx`, `features/profile-v2/fixtures/noStatements.ts`; copy additions in `addMemberCopy.ts`.

**Strings, verbatim (`AM` 2, 3, 5, 9):** card title "{First} has no statements yet"; body "Until her statement is in, the family totals leave her out. It takes about 5 minutes: request it from CAMS, or upload one you already have." (written with "their"); buttons "Add {First}'s statement", "Fetch from MF Central" (flag only), "Remind me in 3 days"; footnote "This card stays until {First} has a statement. "Remind me" hides it for 3 days; it can't be dismissed for good while she has no data." (with "they"); at 7 or more days: title "{First} still has no statements (added {N} days ago)", body "Her funds are missing from the family totals and every analytics page. We'll also list her in the monthly email on the 10th.", footnote "Reminders: once now in the app, then in the monthly email only."; row chip "No statements yet", sub "Added just now" or "Added {N} days ago", money cell "—", row button "Add {First}'s statement" and, flag on, a chip "MF Central"; MF Central dialog (`AM` 5): "Fetch {First}'s data from MF Central", "One OTP on MF Central's own screen. We never see the OTP.", "{First}'s PAN", "Needed because {First} has no statement yet, so we don't have their PAN. Saved encrypted, used only to match their folios.", "Where should MF Central send the OTP?", "Mobile", "Email", "Use the one registered on {First}'s folios. MF Central accepts one of them, not both.", "Mobile linked to their folios", "If their folios use different numbers, fetch again with the other one.", "Each fetch uses one of our yearly MF Central requests, so a member can be fetched once a day.", "Cancel", "Continue to MF Central".

- [ ] **Step 1: Red tests.** `NoStatementsCard`: `shows_title_body_and_two_buttons_when_flag_off`, `shows_the_mf_central_button_second_when_flag_on`, `remind_me_snoozes_three_days_and_hides_the_card`, `the_card_has_no_dismiss_control` (no X, no "Don't show again"), `after_seven_days_the_second_title_and_footnote_show`, `reappears_when_snooze_has_passed`. `MemberCard.noStatements`: `chip_and_added_label_show_only_when_has_statements_is_false`, `no_chip_for_a_member_with_statements`, `add_statement_button_calls_openImport_with_the_member_id`, `no_rupee_text_in_the_card` (the profile-v2 guard "no money"). `MfCentralFetchDialog`: `typing_a_pan_never_renders_it_back_unmasked`, `channel_switch_swaps_the_contact_label`, `continue_disabled_until_pan_and_contact_are_present`, `the_component_file_has_no_color_literal`.
- [ ] **Step 2: Run** `wsl.exe -d Ubuntu -- bash "<ROOT>/Docs/orchestration/wave-fe-check.sh" p1-a test features/profile-v2 components/members`. Expected: FAIL (module not found).
- [ ] **Step 3:** write the copy additions and fixtures (`noStatementsFresh`, `noStatementsDay7`, `flagOn`, `snoozed`). **Step 4:** confirm the red set fails and the existing set still passes. **Step 5: Commit** the test, fixture and copy paths with `test(a): no statements yet foundation and red tests`.

## Task PA-5: Antigravity card, screen 2: Family Members no statements yet

**Reference:** `AM` 2, 3, 5, 9 (`AM/02-family-members-no-statements-yet`, `AM/03-same-mf-central-flag-on`, `AM/05-mf-central-for-asha-flag-on`, `AM/09-still-nothing-after-7-days`) and the row of `A/05`. **Route** `/profile/family`. `AM` 4 ("Add Asha's statement" dialog): the live flow opens the import page with the member chosen, which already offers the two routes (conflict C4), so no dialog is built; the buttons call `openImport(member.id)`.

**Component tree:** `NoStatementsCard.tsx` (props `{member, firstName, days, flagOn, onAdd, onFetch?, onRemind}`), `MemberCard.tsx` (chip, added label, button, MF Central chip), `components/members/MfCentralFetchDialog.tsx` (props `{member, firstName, onClose, onContinue(channel, contact, panValue)}`; the typed value lives in a variable named `panValue` and is never rendered back), `FamilyPage.tsx` (placement: the card sits directly above the members list, below the strip).

**Regions:** card `cd` with `margin-top:16px; border:1.5px solid var(--wbd); background:var(--wbg)`; icon tile `tile-ic k-w` 44x44 radius 12; `h3` title; `sm bd` body margin-top 4; buttons row `gap:10px; margin-top:14px; flex-wrap` (`btn` primary with icon, `btn q`); footnote `xs mu; margin-top:12px; padding-top:10px; border-top:1px solid var(--wbd)`. MF Central dialog: rows as `AM/05` (PAN field showing `ABCPS••••K` style mask in the fixture only; mobile `+91 98•••••210`).

**States:** day 0 flag off (AM 2); day 0 flag on (AM 3); day 7 (AM 9); snoozed (card absent); MF Central dialog open (AM 5, flag on only). **Test ids:** `mf-am-card`, `mf-am-card-add`, `mf-am-card-mfc`, `mf-am-card-remind`, `mf-am-card-note`, `mf-am-chip`, `mf-am-added-label`, `mf-am-row-add`, `mf-am-row-mfc`, `mf-am-mfc`, `mf-am-mfc-pan`, `mf-am-mfc-channel-mobile`, `mf-am-mfc-channel-email`, `mf-am-mfc-contact`, `mf-am-mfc-cancel`, `mf-am-mfc-continue`.

**New strings:** the mock draws a table (Member, Relation, Data, MF value) that the live page does not have (C3): this task adds only the chip, the added label and the button inside each member card; **no money cell** (the profile-v2 guard forbids money formatting). **Allowed:** `NoStatementsCard.tsx`, `MemberCard.tsx`, `FamilyPage.tsx`, `components/members/MfCentralFetchDialog.tsx`. **Forbidden:** the rest. **Both ways in:** the card text offers CAMS first; the MF Central button renders only when `flagEnabled(me, "mfcentral")`; a member who has statements from either source shows no card.

- [ ] **Steps 1 to 4** as PA-3, with `wave-fe-check.sh p1-a test features/profile-v2 components/members`.

## Task PA-6: Screen 3 foundation (Codex-RT, wave 1)

**Files:** Create `components/members/NewPersonStepBar.test.tsx`, `shell/nav/MemberPickerDialog.newPerson.test.tsx`, `shell/nav/ImportProvider.newPerson.test.tsx`; copy in `addMemberCopy.ts`.

**Strings (`A` 6, `AM` 7, 8, verbatim):** picker row "Add a new person" with sub "Name and relation, then straight on to their statement" (AM 7; A 6 words it "Add them to your family, then upload their statement"; AM 7 is the later drawing, used); rows read "{relationship} · statement up to {d Mon}" or "{relationship} · no statements yet"; step bar "Who", "Add person", "Their statement" (steps 1 and 2 done with a check, step 3 current "3"); header "{First} is added. Now {his} statement" (with "their"); sub "{Full name} · {Relationship}. You came from Add data, so we carry on to the upload."; dropzone "Drop {First}'s CAS PDF here" and "or request one from CAMS" (link); footer "Skip for now and {First} stays on Family Members with a reminder." and the button "Skip".

- [ ] **Step 1: Red tests:** `picker_ends_with_the_add_a_new_person_row`, `the_row_opens_the_dialog_in_carry_on_mode`, `after_add_member_the_import_route_opens_for_the_new_member_id`, `step_bar_marks_two_done_and_one_current`, `skip_leaves_the_person_on_family_members_and_clears_the_carry_on_state`, `a_member_with_no_statements_reads_no_statements_yet_in_the_picker`.
- [ ] **Step 2: Run** `... p1-a test shell/nav components/members`. Expected: FAIL. **Steps 3 to 5** as PA-4.

## Task PA-6b: Antigravity card, screen 3: step bar and carry-on header

**Reference:** `AM/08-new-person-then-upload`; the picker rows of `AM/07` and `A/06` are Claude's (PA-7). **Files allowed:** `components/members/NewPersonStepBar.tsx` only. **Region:** `.step` pills joined by `span.mu; width:24px; border-top:1.5px solid var(--bi)`; done step `step dn` with a 12px check, current `step on` with `<i>3</i>`; then `fb` header `h2` and `sm mu` sub with the close X; below the existing upload dropzone (not built here) the footer `fb` with `xs mu` and `btn q` "Skip". **Test ids:** `mf-am-steps`, `mf-am-step` (each, `data-state` done or current), `mf-am-skip`. Fidelity gate as PA-3 against `AM/08`.

## Task PA-7: Shell wiring (Claude)

**Files:** Modify `frontend/src/shell/nav/MemberPickerDialog.tsx`, `ImportProvider.tsx`; `frontend/src/features/profile-v2/pages/FamilyPage.tsx` (merge only).

- [ ] **Step 1:** merge the three Antigravity branches; run the PA-2, PA-4, PA-6 red files. **Step 2:** edit the picker (last row "Add a new person", opens `AddMemberDialog` with `carryOn`; on creation `navigate(paths.import(newId), { state: { origin, newPerson: true } })`); the import route reads `state.newPerson` to show `NewPersonStepBar` in its header slot (`ImportHeaderContext.memberChip`). Keep the live title "Whose data are you adding?" and the Continue flow for existing people (C4). **Step 3:** run `... p1-a test shell/nav features/profile-v2 components/members`, `types`, `lint`. Commit `git add` those paths, `feat(a): add a new person from Add data`.

## Task PA-8: People match for a hand-added member (Codex-BE, wave 2; blocked on C1)

**Files:** Create `backend/app/services/import_/manual_members.py`; Modify `people_resolution.py` (`plan_people`, after the `classify_detected_pan` block at line 160) and `confirm_people.py` (`_resolve_member`, line 500, same rule). Test: `backend/tests/services/import_/test_manual_member_match.py` (imports the helpers `_user`, `_member`, `_start`, `_family`, `_everyone`, `_confirm` from `tests/services/import_/test_confirm_people.py`).

**Interfaces:** Consumes `ParsedPerson`, `compare_names`, `find_name_only_member`, `has_no_pan`, `classify_detected_pan`, `store_detected_pan`. Produces `find_manual_member(members: list[HouseholdMember], person: ParsedPerson) -> HouseholdMember | None`: exactly one member with `origin == MemberOrigin.MANUAL`, no PAN of any kind, not Self, and an **exact** name match; none or two or more gives `None` (never guess). **Both ways in:** the CAS path and the MF Central path both build `ParsedPerson` and call `plan_people`; the tests run both with `source` parametrized, building the person the way P1-0b's MF Central adapter does (Claude checks the adapter name at the P1-0b merge; if it does not use `plan_people`, this task adds the same one-line call there).

- [ ] **Step 1: Write failing tests.**
```python
@pytest.mark.parametrize("source", ["cas", "mfcentral"])
def test_statement_person_with_pan_matches_the_manual_member_by_exact_name(db_session, source):
    manual = _manual(db_session, user, "Asha Sharma")             # origin MANUAL, no PAN
    plans = plan_people(db_session, user.id, [_person("p1", "ASHA SHARMA", "ABCPS1234K", source=source)], None)
    assert (plans[0].status, plans[0].member_id, plans[0].matched_by_name) == ("existing_member", manual.id, True)
    assert plans[0].same_person_member_id is None

@pytest.mark.parametrize("source", ["cas", "mfcentral"])
def test_confirm_fills_the_pan_and_creates_no_second_person(db_session, source):
    # before: 2 members; confirm one statement whose person is "ASHA SHARMA" with a PAN
    # after: still 2 members, manual.detected_pan_hash == hash_pan(pan), manual.origin still MANUAL, one Import row for manual

def test_a_variant_name_still_asks_instead_of_attaching(db_session):   # today's staging-QA 5B: status "new", same_person_member_id == manual.id
def test_two_manual_members_with_one_name_never_attach(db_session):    # status "new", same_person_member_id is None
def test_a_manual_member_that_already_has_a_pan_is_not_matched_by_name(db_session)
def test_preselected_manual_member_claims_the_statement_pan(db_session):  # Add data for Asha: claim_pan_for_member ties the PAN to her; a different statement PAN raises PanMismatchForMemberError
def test_a_name_only_statement_still_attaches_to_the_manual_member(db_session):  # existing behaviour, unchanged
```
- [ ] **Step 2: Run** `cd backend && pytest tests/services/import_/test_manual_member_match.py tests/services/import_/test_people_resolution.py -v`. Expected: FAIL (`ModuleNotFoundError: app.services.import_.manual_members`). Codex writes the tests and runs the pure ones; the confirm tests are BLOCKED for Claude.
- [ ] **Step 3: Implement** `find_manual_member`; call it in `plan_people` for a person **with** a PAN whose `classify_detected_pan` is `"new"`, before the `same`/`find_name_only_member` ask; mirror it in `_resolve_member`. **If the owner answers C1 with "keep asking"**, only the first two tests change (they assert `same_person_member_id == manual.id`) and the task adds no rule.
- [ ] **Step 4: Run** the two files. Expected: PASS (Claude runs the confirm ones).
- [ ] **Step 5: Commit** `git add backend/app/services/import_/manual_members.py backend/app/services/import_/people_resolution.py backend/app/services/import_/confirm_people.py backend/tests/services/import_/test_manual_member_match.py` and `git commit -m "feat(a): a later statement matches the hand-added member"`.

## Task PA-9: services/freshness.py (Codex-BE, wave 2)

**Files:** Create `backend/app/services/freshness.py`; Test `backend/tests/services/test_freshness.py`.

**Interfaces:** Consumes `coverage_for_member(db, member_id) -> list[MemberCoverageView]` (P1-0b: `source`, `first_date`, `covered_to`, `last_import_id`, `folios_seen`), `get_setting(db, key, default, *, on=None)`. Produces exactly the contract:
```python
@dataclass(frozen=True)
class MemberFreshness:
    status: Literal["up_to_date", "due_soon", "outdated", "no_statements"]
    days: int | None; last_date: date | None; source: str | None; next_due: date | None

def member_freshness(db: Session, member_id: uuid.UUID, now: datetime) -> MemberFreshness
```
and the new cross-plan function (flagged, consumed by P1-b's reminder):
```python
@dataclass(frozen=True)
class NoStatementMember:
    member_id: uuid.UUID; name: str; added_on: date; days: int
def members_added_without_statements(db: Session, *, user_id: uuid.UUID, older_than_days: int, now: datetime) -> list[NoStatementMember]
```
Rules: `last_date` is the newest `covered_to` across the member's coverage rows; `source` is that row's source (a tie names `cas`, the richer source); `days` is IST calendar days from `last_date` to `now`; status `up_to_date` for `days <= freshness.amber_days`, `due_soon` for `amber_days < days <= freshness.red_days`, `outdated` above `red_days`, `no_statements` when there is no coverage row (computed, nothing stored); `next_due = last_date + (amber_days + 1) days` (the first day it reads due soon; my definition, P1-b to confirm) and `None` for `no_statements`.

- [ ] **Step 1: Write failing tests:** `test_boundaries_30_is_up_to_date_31_and_35_due_soon_36_outdated` (parametrized; conflict C7), `test_no_coverage_is_no_statements_with_none_fields`, `test_newest_source_wins_cas_31_oct_vs_mfcentral_28_nov_names_mfcentral`, `test_same_date_tie_names_cas`, `test_cas_only_mfcentral_only_and_mixed_members` (three members, three expectations), `test_thresholds_come_from_settings_not_code` (change both settings, same dates, new status), `test_ist_day_boundary` (now 2026-11-30 19:00 UTC is 1 Dec IST), `test_no_statements_agrees_with_has_statements` (for a member with and without a confirmed import, `member_freshness(...).status == "no_statements"` iff `member.id not in statement_member_ids(...)`), `test_members_added_without_statements_lists_only_those_older_than_n_days_with_no_import`, `test_a_member_who_gets_a_statement_leaves_the_list`.
- [ ] **Step 2: Run** `cd backend && pytest tests/services/test_freshness.py -v`. Expected: FAIL (`ModuleNotFoundError: app.services.freshness`).
- [ ] **Step 3: Implement.** **Step 4: Run.** Expected: PASS. **Step 5: Commit** `git add backend/app/services/freshness.py backend/tests/services/test_freshness.py`, message `feat(01): member freshness service`.

## Task PA-10: Synopsis computations (Codex-BE, wave 2)

**Files:** Create `backend/app/services/dashboard/synopsis.py`, `synopsis_schemas.py`; Test `backend/tests/services/dashboard/test_synopsis.py`.

**Interfaces:** Consumes `HoldingRow` (`scheme_id`, `scheme_name`, `amc_name`, `household_member_id`, `household_member_name`, `current_value`, `nav_unavailable`, `units_held`, `folios[].folio_id`), a `isin_by_scheme: Mapping[str, str | None]` loaded by one query on `Scheme.isin`, `get_setting(db, "overview.small_holding_pct", Decimal("2"))`. Produces (all money and percentages `Decimal`, percentages with 4 places, like `_pct` in `portfolio_insights.py`):
```python
def fund_key(scheme_id: str, isin_by_scheme: Mapping[str, str | None]) -> str          # the ISIN, or f"scheme:{scheme_id}" when none
def build_funds(counted: Sequence[HoldingRow], values: Sequence[Decimal], isin_by_scheme) -> list[FundAgg]
def count_figures(counted, funds) -> CountFigures                                       # unique_funds, folio_count, fund_house_count, member_count
def top_amcs(funds, total, n=3) -> list[RankedOut]                                      # name, value, pct, bar_pct (0..100 of the first)
def largest_fund(funds, total, held_members: dict) -> LargestFundOut | None             # fund_name, pct, value, member_names, folio_count, is_only_fund
def small_holdings(funds, total, line_pct: Decimal) -> SmallHoldingsOut                 # items strictly below the line, weights desc, smallest
def member_shares(values_by_member: Mapping[str, tuple[str, Decimal]], selected: str | None) -> list[MemberShareOut]
def mix_for_band(summary: AssetAllocationSummary) -> AssetMixOut                        # the debt seam (PA-11)
class FigureBasis(HomeModel): method: str; source: Literal["holdings", "disclosures"]; as_of: date | None   # on every figure
```
`FundAgg` groups the counted rows by `fund_key`; its name is the name of the scheme row with the largest value in the group (ties by name then scheme id, like `compute_portfolio_insights`). A no-NAV fund is excluded from every value, share and count, exactly as the existing insights (register C88). Folios are the distinct `folio_id` over slices with units above zero.

- [ ] **Step 1: Write failing tests:**
```python
def test_one_scheme_in_three_folios_counts_as_one_fund_and_three_folios():
    c = count_figures(rows_three_folios_one_scheme, funds)
    assert (c.unique_funds.value, c.folio_count.value) == (1, 3)

def test_two_scheme_rows_with_one_isin_count_once_and_null_isins_count_by_scheme():
def test_a_fund_held_by_two_members_is_one_fund_but_both_members_hold_folios():   # family unique_funds 9 where 6+4+1 members' funds are 11
def test_family_money_and_folios_equal_the_sum_of_the_members():                  # aggregate total == sum(member totals); folio_count equal; unique_funds <= sum
def test_joint_folio_belongs_to_one_member_and_is_not_counted_twice():
def test_small_line_exactly_two_percent_is_not_under():                           # 2.0000 excluded, 1.9999 included
def test_small_line_comes_from_the_setting_not_code():                            # set 3 -> a 2.5% fund is small
def test_one_fund_portfolio_has_nothing_under_the_line_and_is_only_fund():        # is_only_fund True, items == []
def test_all_funds_below_line_is_listed_largest_first_and_totals_add_up():
def test_weights_are_all_funds_descending_and_smallest_is_the_last():
def test_no_nav_fund_is_left_out_of_every_count():
def test_ties_break_by_name_then_scheme_id():
def test_top_amcs_bar_pct_is_100_for_the_first_and_proportional_after():           # 34/22/15 -> 100, 65, 44
def test_member_shares_sum_to_100_within_rounding_and_mark_the_selected_member():
def test_every_figure_carries_method_source_and_as_of():                           # iterate the model fields
def test_member_with_no_priced_funds_is_not_listed_in_member_shares():
```
- [ ] **Step 2: Run** `cd backend && pytest tests/services/dashboard/test_synopsis.py -v`. Expected: FAIL (`ModuleNotFoundError: app.services.dashboard.synopsis`).
- [ ] **Step 3: Implement** the functions above (no I/O beyond the injected ISIN map and the setting). **Step 4: Run.** Expected: PASS. **Step 5: Commit** `git add backend/app/services/dashboard/synopsis.py backend/app/services/dashboard/synopsis_schemas.py backend/tests/services/dashboard/test_synopsis.py`, message `feat(01): synopsis computations`.

## Task PA-11: Look-through fields, source line, stale members, route wiring (Codex-BE, wave 2)

**Files:** Modify `backend/app/services/dashboard/portfolio_insights_schemas.py` (`PortfolioInsightsResponse.synopsis: SynopsisOut | None = None`), `backend/app/api/portfolio_insights.py` (`_insights(..., include_synopsis)`), `synopsis.py`. Test: `backend/tests/api/test_portfolio_insights_routes.py` (extend), `backend/tests/services/dashboard/test_synopsis_sources.py`.

**Interfaces:** Consumes `compute_asset_allocation(db, member_ids) -> AssetAllocationSummary` (default variant `as_disclosed`, the one the Allocation tab shows first, so the band and the tab agree), `compute_stock_holdings(db, member_ids) -> StockHoldingsSummary` (`rows[:3]`, `coverage.covered_value_pct`, `coverage.not_published_yet`, `hide_headlines`), `member_freshness`. Produces the route change: `GET /household/aggregate/portfolio-insights?include=synopsis` and `GET /household-members/{id}/portfolio-insights?include=synopsis` add `synopsis: SynopsisOut`; without the parameter the response is **byte-for-byte today's** (Home keeps its speed). `SynopsisOut` fields: `unique_funds`, `folio_count`, `fund_house_count`, `member_count` (each `CountFigure`), `top_amcs[3]`, `top_stocks` (`items[3]`, `coverage_pct`, `coverage_low: bool` (below `HEADLINE_MIN_COVERAGE` 50 percent is hidden by the existing rule; the band's amber line shows when coverage is below 100 percent and some funds are unpublished), `unpublished_fund_count`, or `None` when the member holds no equity look-through), `largest_fund`, `asset_mix` (classes in the order equity, debt, gold, others with `real_estate` folded into Others, zero classes omitted), `member_shares` (always the **whole household**, even in a member view, with `selected_member_id`), `small_holdings`, `sources: list[SourceGroupOut(source, member_names, as_of)]`, `stale: list[StaleMemberOut(member_id, name, days, last_date)]` (only `outdated` members). `mix_for_band(summary)` is the named seam the debt plan's classifier replaces; today it returns the `as_disclosed` variant. **Both ways in:** `sources` groups members by `member_freshness().source`, so a CAS-only member, an MF Central-only member and a mixed family each read right; a member with no statements is in none of the lists.

- [ ] **Step 1: Write failing tests:** `test_without_include_the_response_is_unchanged` (keys equal the old fixture `insights_family.json`), `test_include_synopsis_adds_the_block_for_aggregate_and_member`, `test_member_view_shares_cover_the_whole_household_and_mark_the_selected_one`, `test_member_shares_equal_between_scopes` (aggregate shares == member-scope shares), `test_asset_mix_matches_the_allocation_route_default_variant` (the band and the tab show the same numbers), `test_real_estate_folds_into_others_and_zero_classes_are_omitted`, `test_top_stocks_are_three_with_coverage_and_none_when_no_equity` (a liquid-fund-only member: `top_stocks is None`, `largest_fund.is_only_fund`), `test_low_coverage_sets_coverage_low_and_the_unpublished_count`, `test_sources_group_cas_only_mfcentral_only_and_mixed_members`, `test_stale_lists_only_members_over_35_days_with_days_and_last_date`, `test_a_member_with_no_statements_is_in_no_list_and_has_no_synopsis_of_their_own` (member view returns `synopsis is None` and `empty` true), `test_synopsis_runs_a_fixed_number_of_queries_for_3_and_40_funds`, `test_synopsis_never_reads_price_history` (the per-fund NAV history function is patched to fail the test).
- [ ] **Step 2: Run** `cd backend && pytest tests/api/test_portfolio_insights_routes.py tests/services/dashboard/test_synopsis_sources.py -v`. Expected: FAIL (`KeyError: 'synopsis'`). Codex reports BLOCKED on the route tests; Claude runs them.
- [ ] **Step 3: Implement.** **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `git add backend/app/services/dashboard/portfolio_insights_schemas.py backend/app/services/dashboard/synopsis.py backend/app/api/portfolio_insights.py backend/tests/api/test_portfolio_insights_routes.py backend/tests/services/dashboard/test_synopsis_sources.py`, message `feat(01): synopsis block on the insights route`.

## Task PA-12: Band foundation (Codex-RT, wave 2)

**Files:** Create `frontend/src/features/mutual-funds/overview/{synopsisCopy.ts,synopsisLogic.ts}` (+ tests), `frontend/src/features/mutual-funds/fixtures/synopsis.ts`, red tests `SynopsisBand.test.tsx`, `WeightLadder.test.tsx`, `SmallFundsPanel.test.tsx`, `NoStatementsPrompt.test.tsx`, `SummaryStrip.navChip.test.tsx`; Modify `frontend/src/features/mutual-funds/types.ts` (`SynopsisOut` mirror), `api.ts` (`getPortfolioSynopsis(scope, signal) -> Promise<SynopsisResponse>` on `mfPath(scope, "portfolio-insights?include=synopsis")`), `overview/__baselines__/summaryText.json` (a new state `nav_chip`; the existing states do not pass the new prop and stay as they are).

**Interfaces (Produces, `synopsisLogic.ts`, no float calls):**
```ts
export function sourceLine(groups: SourceGroup[], scopeIsMember: boolean): string;
export function ladderHeightPx(pct: string, maxPct: string): number;    // 4 + 40 * pct / max, one decimal, from the mock: 23.1 -> 44.0, 1.8 -> 7.1
export function ladderLinePx(linePct: string, maxPct: string): number;   // same formula; the 2% line sits at 7.5
export function smallLine(s: SmallHoldings, scopeName: string): SmallLineView;   // "3 funds under 2%" | none-line with the smallest | one-fund line
export function navChip(holdings: HoldingRow[]): string | null;         // "NAV 25 Nov" from the oldest current_nav_date of valued rows
export function staleLine(stale: StaleMember[]): StaleView | null;
export function trimPercent(value: string): string;                      // 7.0 -> "7%", 6.1 -> "6.1%", 33.0 stays "33.0%" via formatPercent digits when asked
```
**Strings (`synopsisCopy.ts`, verbatim from `OV` 1 to 12):** "At a glance"; "New"; "Spread"; "funds" (singular "fund"); "Counted once, even if in several folios" (singular "Held in 1 folio"); "folios" (singular "folio"); "Your accounts with fund houses"; "fund houses" ("fund house"); "The companies running them"; "{n}% in Direct plans · ₹{amount} in SIPs this month" and "{n}% in Direct plans · no SIPs running"; "Mix"; "Allocation →"; "Equity", "Debt", "Gold", "Others"; "What your funds hold, by asset class"; "Members"; "Share of the family"; "Who holds how much of the family's money"; "{First} holds {n}% of the family's mutual funds"; "What's big"; "Largest fund"; "{n}%" with "of your portfolio" or "of {First}'s portfolio"; "{amount} · {Names}, {n} folios" ("1 folio"); "Top fund houses"; "All {n} ↓"; "Top stocks"; "Holdings →"; "Through your funds · covers {n}% of equity"; amber "Covers only {n}% of equity this month: {k} funds have not published their holdings yet"; "What's small"; "2%" (the line label, from the setting); "Each bar is one fund, largest first"; "{k} funds under 2%" and "· {amount} together, {n}% of your portfolio"; "· {First}"; "For information only"; "+{k} more"; "Funds under 2% of your portfolio"; table heads "Fund", "Member", "Value", "Share"; footer "{k} of {n} funds"; "For information only. A small holding is not good or bad in itself; the 2% line is the same for everyone."; "Show them in the funds table ↓"; none lines "None of {First}'s {n} funds is under 2%." and "Smallest: {Fund}, {n}%"; "With one fund, nothing is under 2%."; "Your only fund" with "{amount} · all of {First}'s mutual funds" and "A liquid fund holds short-term money-market papers, not shares, so there are no top stocks to show. Fund house: {House}."; source lines "From your CAS statements up to {d Mon yyyy}", "From MF Central, fetched {d Mon yyyy}", "{Names}: CAS up to {d Mon} · {Names}: MF Central, {d Mon}"; stale "{First}'s data is {n} days old" with "(statement up to {d Mon yyyy}), so her part of these numbers may be out of date." (with "their") and "Update {First}'s data →"; member prompt "{First} has no statements yet", "Add a CAS statement for {First} and their funds, spread and allocation appear here. Until then they are left out of the family totals.", "Upload {First}'s CAS", "Request it from CAMS", "Fetch from MF Central appears here once that service is live." (rendered only while the flag is off; with the flag on it is a third button "Fetch from MF Central"); chip "NAV {d Mon}" with title "Valued at the NAV of {d Mon yyyy}". "pp" appears nowhere; a test greps the copy file for it.

- [ ] **Step 1: Write failing tests (names):** `synopsisLogic.test.ts`: `ladder_height_matches_the_mock_values` (23.1 gives 44.0, 17.7 gives 34.6, 1.8 gives 7.1, 0.9 gives 5.6, the 2% line gives 7.5), `source_line_single_cas`, `source_line_single_mfcentral_has_fetched_word`, `source_line_mixed_groups_names_with_and`, `small_line_three_two_listed_plus_one_more`, `small_line_none_names_the_smallest`, `small_line_one_fund`, `nav_chip_uses_the_oldest_valued_nav_date_and_is_null_without_one`, `trim_percent`, `stale_line_one_member_and_two_members` (the two-member wording is new, N3), `copy_has_no_pp`. Component red tests assert every string above by exact match, every test id below, the states table, and: `no_how_is_this_worked_out_control_exists`, `only_the_all_n_link_scrolls_to_overview-amc-allocation`, `holdings_link_goes_to_the_holdings_tab`, `allocation_link_goes_to_the_allocation_tab`, `mix_has_no_gold_row_when_gold_is_zero` (OV 3 shows two classes), `members_zone_is_titled_Share_of_the_family_in_a_member_view_and_fades_the_others` (opacity .25 bar, `.55` rows), `amber_stale_line_is_absent_when_nobody_is_outdated`, `source_hidden_mf_central_slot_follows_the_flag`, `loading_renders_the_skeleton_shape_not_the_band`, `a_failed_synopsis_hides_the_band_and_leaves_the_page_untouched`, `strip_has_the_nav_chip_only_when_given_a_date_and_nothing_else_in_it_changes` (all existing text baselines equal).
- [ ] **Step 2: Run** `wsl.exe -d Ubuntu -- bash "<ROOT>/Docs/orchestration/wave-fe-check.sh" p1-a test features/mutual-funds/overview`. Expected: FAIL (`Failed to resolve import "./synopsisLogic"`).
- [ ] **Step 3:** write helpers, copy, types, API function and the fixtures: one named fixture per state: `familyView` (OV 1), `fullList` (OV 2), `onePriya` (OV 3), `casAndMfCentral` (OV 4), `priyaMfCentralOnly` (OV 5), `staleAsha` (OV 6), `lowCoverage` (OV 7), `noSmallRahul` (OV 8), `singleFundAsha` (OV 9), `loading` (OV 10), `meeraNoStatements` (OV 11); invented data only. **Step 4:** the helper tests pass, the component tests stay red until PA-13/14. **Step 5: Commit** the paths created or modified here, `test(01): synopsis band foundation and red tests`.

## Task PA-13: Antigravity card: the At a glance band (OV 1 to 10)

**Reference:** set `OV`, states 1 to 10 (`OV/01-family-view` ... `OV/10-loading`; the markup of the band region is embedded in the packet appendix, trimmed from `OV/01`). **Route** `/portfolio/mutual-funds` (Overview). The Overview's design is not touched: the card is added in its own space right after the strip.

**Component tree and files:** `overview/SynopsisBand.tsx` (props `{data: SynopsisOut | null, status, scopeName, isMemberScope, flagOn, onRetry}`; zones as local components), `overview/WeightLadder.tsx` (props `{weights: string[], linePct: string}`), `overview/SmallFundsPanel.tsx` (props `{items, total, fundCount, onClose, onShow}`).

**Regions, top to bottom (values read from `OV/01`):**
- Card: `.cd` with `padding:0; margin-bottom:16px; overflow:hidden`, root id `overview-at-a-glance`, testid `mf-01-band`.
- Header `fb` `padding:12px 20px; border-bottom:1px solid var(--ln)`: left `h3` "At a glance", the `new` pill "New", `sm mu` scope name; right `xs mu` the source line.
- Top row `display:grid; grid-template-columns:1.35fr 1fr 1fr`; each zone `padding:16px 20px 18px; min-width:0`, zones 2 and 3 `border-left:1px solid var(--ln)`; zone head `fb` `margin-bottom:12px` with the `eyebrow` title and an optional `xs lnk`.
  - **Spread:** three columns `repeat(3,1fr); gap:14px`; each number `mid` 24px with the unit `sm b6` and the meaning `xs mu; margin-top:3px; line-height:1.4`; the folios unit carries a `new` pill at 9px; line below `sm bd; margin-top:14px`.
  - **Mix:** bar `display:flex; height:12px; border-radius:6px; overflow:hidden; gap:2px; margin-bottom:12px` with one `i` per class (`--c1` equity, `--c3` debt, `--c6` gold, `--c5` others); legend grid `1fr 1fr; gap:6px 16px`, each `f sm` with an 8px dot, label `bd`, value `b.num` right; caption `xs mu; margin-top:10px`.
  - **Members:** same bar with `--c3`, `--c7`, `--c5`; rows `flex column; gap:6px`; in a member view the other members' bar segments are `opacity:.25` and their rows `opacity:.55`, the selected label `b6`.
- Bottom row `grid-template-columns:2.35fr 1fr; border-top:1px solid var(--ln)`.
  - **What's big:** grid `1.05fr 1fr 1fr; gap:28px`: Largest fund (`xs mu b6` label, `h2` name `line-height:1.25`, `mid num` 22px percentage with `sm bd` "of your portfolio", `xs mu` line); Top fund houses and Top stocks, each a header `fb` (`xs mu b6` title, `xs lnk` link) over a column `gap:9px` of rows: `fb sm` with `mu num` rank `width:14px` and a `b.num` value, then a 4px track `background:var(--hov); border-radius:2px; margin-left:14px` with the fill (`--c3` houses, `--c2` stocks; width = `bar_pct`); the stocks caption `xs mu` (or amber `xs wrn b6` with the triangle icon in OV 7). Single-fund variant (OV 9): grid `1fr 1.4fr; gap:24px`.
  - **What's small:** ladder container `position:relative; height:46px; display:flex; align-items:flex-end; gap:4px; border-bottom:1px solid var(--bi); padding-right:24px`; bars `flex:1; max-width:20px; height = 4 + 40*pct/max px; border-radius:3px 3px 0 0; background:var(--c3)`, `opacity:.85` at or above the line and `.35` below; dashed line `border-top:1.5px dashed var(--tm)` at `bottom:7.5px` with the `xs mu b6` label at `right:0; bottom:9.5px`; caption; then `sm` "{k} funds under 2%" (`b`) with the muted rest; two rows `fb sm; padding:5px 0; border-bottom:1px solid var(--ln)`; footer `fb xs` "For information only" and the `lnk` "+{k} more" (opens the panel).
- Amber stale line (OV 6): `f sm; gap:8px; border-top:1px solid var(--wbd); background:var(--wbg); padding:9px 20px` with a warning icon, bold sentence, `xs lnk` action; absent otherwise.
- Panel (OV 2): `.cd` `position:absolute; width:470px; padding:16px 18px; box-shadow:0 18px 48px rgba(0,0,0,.2); z-index:9` anchored to the "+k more" link; table as the reference; Esc and the X close it.
- Skeleton (OV 10): the markup of `OV/10` (`.sk` blocks in the same 3 over 2 grid), role `status`, label "Loading portfolio at a glance" (new string).

**States:** OV 1 `familyView`; OV 2 panel open; OV 3 `onePriya`; OV 4 and 5 source line only; OV 6 stale line; OV 7 amber coverage; OV 8 `noSmallRahul`; OV 9 `singleFundAsha`; OV 10 `loading`.

**Test ids:** `mf-01-band`, `mf-01-source`, `mf-01-new-chip`, `mf-01-spread`, `mf-01-spread-funds`, `mf-01-spread-folios`, `mf-01-spread-houses`, `mf-01-spread-line`, `mf-01-mix`, `mf-01-mix-bar`, `mf-01-mix-row`, `mf-01-mix-link`, `mf-01-members`, `mf-01-members-row`, `mf-01-big`, `mf-01-largest-name`, `mf-01-largest-pct`, `mf-01-houses`, `mf-01-house-row`, `mf-01-houses-all`, `mf-01-stocks`, `mf-01-stock-row`, `mf-01-holdings-link`, `mf-01-coverage`, `mf-01-small`, `mf-01-ladder`, `mf-01-ladder-bar`, `mf-01-ladder-line`, `mf-01-small-count`, `mf-01-small-item`, `mf-01-small-more`, `mf-01-small-none`, `mf-01-panel`, `mf-01-panel-row`, `mf-01-panel-close`, `mf-01-panel-show`, `mf-01-stale`, `mf-01-stale-action`, `mf-01-skeleton`.

**New or flagged strings:** "Loading portfolio at a glance"; the two-member stale sentence (N3); the "New" pills (mock draws them; N4); stock bar widths in the mock (71, 56, 49) come from an unknown scale, the build uses `bar_pct` (top item 100), a named difference for the owner (N5); "Show them in the funds table ↓" scrolls to `#overview-mutual-funds` and closes the panel (no filter exists for a small-fund chip; N6).

**Allowed:** the three files above and `overview/synopsisBand.module.css` (token values only). **Forbidden:** `OverviewPage.tsx`, `SummaryStrip.tsx`, every existing card, red tests, `backend/**`. **Fidelity gate:** M3 on states 1 to 10, 1440x810, 1280x600, 1536x730, light and dark; at 1280 the three-over-two grid keeps its proportions and nothing wraps below the zone heads.

- [ ] **Steps 1 to 4** as PA-3 with `wave-fe-check.sh p1-a test features/mutual-funds/overview`.

## Task PA-14: Antigravity card: NAV chip, member prompt, page wiring (OV 11, 12)

**Reference:** `OV/11-member-with-no-statements`, `OV/12-bottom-of-the-page`, and the chip of `OV/01` (`.chip.k-m; font-size:10.5px; padding:1px 8px; margin-left:8px; letter-spacing:0; text-transform:none; vertical-align:1px` after the "Total Portfolio Value" label, a clock icon and "NAV 25 Nov"; `title="Valued at the NAV of 25 Nov 2026"`).

**Changes:** `SummaryStrip.tsx` takes `navAsOf?: string | null` and renders the chip inside the lead label (`SummaryLead.label`), testid `mf-01-nav-chip`; the `synopsis` prop and `<p data-testid="synopsis">` stay in the component for compatibility but `OverviewPage` stops passing it (the sentence now lives in Spread). `OverviewPage.tsx`: `useMfSection(getPortfolioSynopsis)` once per scope, `<SynopsisBand>` directly after `<SummaryStrip>`, and when the scope is one member with `profile.has_statements === false` render `NoStatementsPrompt` **instead of** the strip, band and the rest (OV 11: `cd` `text-align:center; padding:56px 24px`, 56x56 tile radius 16 `--posbg`, `h2`, `bd` body `max-width:460px`, buttons `btn` with icon "Upload {First}'s CAS" and `btn o` "Request it from CAMS", `xs mu` note). Both buttons call `openImport(member.id)`. **Test ids:** `mf-01-noprompt`, `mf-01-noprompt-upload`, `mf-01-noprompt-cams`, `mf-01-noprompt-mfc-note`, `mf-01-nav-chip`. **Allowed:** `SummaryStrip.tsx`, `OverviewPage.tsx`, `NoStatementsPrompt.tsx`. **Forbidden:** every other overview file. **Both ways in:** the prompt shows for a member with no confirmed import from either source; a member whose only import is MF Central shows the full page.

- [ ] **Steps 1 to 4** as PA-3; also run `features/mutual-funds/overview` and the full `features/mutual-funds` set to prove the existing Overview text (all baselines) is unchanged.

## Task PA-15: Declarations, guards, integration and the gate (Claude)

- [ ] **Step 1:** merge the clones; run `wave-fe-check.sh p1-a test features/mutual-funds features/profile-v2 shell/nav components lib`, `types`, `lint`, `build`; backend `pytest tests/services/dashboard tests/services/import_ tests/services/test_freshness.py tests/api/test_portfolio_insights_routes.py tests/api/test_dashboard_routes.py`.
- [ ] **Step 2:** edit `features/mutual-funds/guards.test.ts`: file count **70 to 76** and add the six new names to the expected list; edit `lib/pageSections.ts` only to add `section("overview-at-a-glance", "Portfolio at a glance")` first in the `overview` list (P2-b1 (X) owns the ids; **declared print need for P2-b1 (X): the Export's Overview section prints this band from the same `synopsis` data, with the root id above and no interactive parts (links, panel, "+k more") in print**).
- [ ] **Step 3:** fidelity gate M3 for PA-3, PA-5, PA-6b, PA-13, PA-14 states; send the exact difference lists back; record the named differences for the owner (C3, C4, C9, N3 to N6).
- [ ] **Step 4:** whole-branch Sonnet review (G3); `git add` explicit paths; merge `--no-ff` into `mf-candidate` after P1-c1 and P1-c3 (master Task M2 order).

## QA rows (for the one QA round)

1. Profile › Family Members: the tile reads "Add family member"; add "Arjun Sharma", Child; the success step offers Add statement, Later, and **no MF Central row** while the flag is off.
2. Add "Priya Sharma" again: the warning shows and "Add anyway" still adds. Choose Other with no label: the error shows and blocks.
3. Choose Later: the card and the "No statements yet" chip show; "Remind me in 3 days" hides the card; reload keeps it hidden; after 3 days (change the stored date) it returns; there is no way to dismiss it for good.
4. Delete the new member: it works (no folios).
5. Top bar › + Add data: the picker ends with "Add a new person"; the flow goes on to the upload with the step bar; Skip leaves the person on Family Members.
6. Upload a CAS for the new person from their button: the PAN is read from the statement; no second person appears; repeat with a statement chosen from Add data without picking the person (C1 answer decides: attached or asked); repeat once with an MF Central pull when that way is live.
7. Overview, family view: the band sits under the strip; the strip, graph, SIPs, table, sold funds and the three cards are unchanged; the NAV chip is on the Total value tile; the unique funds number is lower than the sum of the members' funds when two members hold one fund; folios equal the sum of members.
8. Pick one member: Share of the family keeps their segment solid; a member with nothing under 2% shows the none line and the smallest fund; the 2% line follows a changed `overview.small_holding_pct`.
9. A one-fund member shows "Your only fund" and the money-market sentence; a member with no statements shows the prompt only.
10. Make one member's statement older than 35 days: the amber line closes the band with "Update ... data". Make fund houses unpublished: the stock caption turns amber.
11. "All 6 ↓" scrolls to AMC Allocation; "+k more" opens the only pop-up; Esc closes it.
12. Both ways in: a CAS-only family, an MF Central-only member and a mixed family each read the right source line; the band never blanks a zone for an MF Central member.
13. Export the Overview section (after P2-b1 (X)): the band prints.

## Conflicts to resolve with the owner

STOP on these; none is resolved silently.

- **C1 (people matching, spec vs live code).** The spec says a later statement "matches the manual member ... and fills in the PAN instead of creating a second person". Live code (staging-QA 5B, "asked, never assumed") only **asks** when the statement has a PAN and a no-PAN member has the same name. PA-8 is written for the spec reading (an exact, unique name on a hand-added member attaches; variants and ties still ask). If you prefer to keep asking, only two test assertions change and PA-8 adds no rule.
- **C2 (path).** The master plan and ownership map name `backend/app/services/analytics/portfolio_insights.py`; the live files are `services/dashboard/portfolio_insights.py` (+ `_schemas.py`) and `api/portfolio_insights.py`. P1-b must extend those.
- **C3 (Family Members page).** The mock draws a page titled "Family Members" with a table (Member, Relation, Data, MF value, row "Add statement"); live is a "Family Account" strip plus one card per member, and a profile-v2 guard forbids any money formatting there. This plan keeps the live page, adds only the tile, chip, label, button and nudge card, and shows **no MF value column**. Say if you want the table instead (it needs the guard lifted and a member-values source).
- **C4 (Add data picker and AM 4).** The mock draws "Add statement for whom?" with rows that start at once, and a dialog "Add Asha's statement". Live is the shell's "Whose data are you adding?" with Continue, and the import page already shows the two routes for the chosen member. This plan adds the "Add a new person" row to the live picker and builds no AM 4 dialog.
- **C5 (PAN in profile-v2).** AM 5 asks for a PAN; profile-v2 has a guard against any full-PAN handling. The dialog is built in `components/members/` with the typed value held in `panValue` and never rendered back; its submit target (the MF Central fetch) belongs to the MF Central plan and is behind the flag.
- **C6 (flag source).** No front-end flag read exists. PA-1b adds `flags.mfcentral` to `/auth/me`; drop PA-1b if P1-0a already ships a read.
- **C7 (freshness boundary).** Spec text: due soon is 31 to 35 days, outdated over 35; two mock rows call 30 days "Due soon". PA-9 follows the text (30 is up to date) and pins it with a test.
- **C8 (Mix).** The spec says today's rules count arbitrage and cash as debt; the Allocation tab's default `as_disclosed` variant is what PA-11 uses (so the band and the tab agree) behind `mix_for_band`. "Covers 92% of equity" is the existing `covered_value_pct` (share of portfolio value with published holdings); the wording says "of equity" as drawn. `real_estate` folds into Others (the mock shows four classes). Debt plan Q2, Q3, Q35 stay open.
- **C9 (pronouns).** The mock says "her" for Asha and "his" for Arjun; we store no gender. The build says "their". The fidelity gate will list this as a named difference.
- **C10 (backfill).** "No statements yet" is computed from confirmed imports; `member_freshness` reads `member_coverage`. P1-0b must backfill coverage for imports made before this release, or a long-standing member would read "no statements". The test `no_statements_agrees_with_has_statements` and QA row 12 check it.
- **New strings for the owner:** N1 no standard line is added inside the band; N2 the "Shown only when MF Central is live" tag is a design note and never rendered; N3 the two-member stale sentence; N4 the "New" pills; N5 stock bar scale; N6 "Show them in the funds table ↓" behaviour; "Added today" and "Added yesterday"; "Loading portfolio at a glance"; the create-failure line.

## Self-review

- Spec coverage: A (tile, dialog, two checks, push to statement, nudge with 3-day snooze, 7-day reminder handoff to P1-b, MF Central slot behind the flag, matching in both import paths, state computed); 01 (band zones, ISIN uniqueness, folios, houses, members, top houses, top stocks with coverage, largest fund, mix, small holdings with the setting, freshness, method and source and as_of, strip sentence moved, NAV chip, section id declared, export need declared, baselines).
- Not in this plan by design: the Home chip, in-app reminder and monthly email (P1-b), `AM` 6 (Home chip names her) and `AM` 9's reminder delivery, the Export section itself (P2-b1 (X)), the MF Central fetch (MF Central plan), any debt answer.
- Cross-plan names introduced (told to Claude): `members_added_without_statements` and `NoStatementMember` in `services/freshness.py`; `MeResponse.flags` and `frontend/src/lib/featureFlags.ts: flagEnabled`; `GET .../portfolio-insights?include=synopsis`; `components/members/` folder; `mix_for_band` seam.
- Every function and type used is defined here or in the contracts; no migration, so the old-link check needs only the additive-field test in PA-1 and the unchanged-response test in PA-11.
