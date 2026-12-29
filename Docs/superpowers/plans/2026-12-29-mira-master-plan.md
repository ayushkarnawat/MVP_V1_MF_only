# Mira AI: Master Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Here the method is fixed: Claude cuts packets, Codex and Antigravity build, Claude tests, reviews and commits.

**Goal:** Build all 54 packages of the Mira plan and put them on staging in one deploy, with the language model and the checker switched off at first.

**Architecture:** Mira is a new folder in the FastAPI app and one in the React app. Our code works out every figure by calling services that exist today; the models only choose a skill or explain checked facts. Everything Mira shows is a list of typed blocks, so all screens share one set of parts.

**Tech Stack:** FastAPI, Postgres 16, Alembic, VM cron, React, Vite, Vitest. Beside the app: llama.cpp (Gemma 4 E4B), a small checker, sherpa-onnx and faster-whisper.

**Spec:** `Docs/orchestration/2026-12-26-mira-ai-plan-v2.html` (version 20). The look: `Docs/orchestration/mira-reference/`.

| Plan file | Who | Tasks |
|---|---|---|
| `2026-12-29-mira-backend-core-plan.md` | Codex | A1 to A13: tables, skills, understanding, answers, models, Admin, memory, training tools |
| `2026-12-29-mira-backend-thinking-plan.md` | Codex | B1 to B9: market events, pop-up, detective, goals, suggestions, conversation |
| `2026-12-29-mira-backend-doing-plan.md` | Codex | C1 to C10: jobs and Undo, papers, checks, pitches, circle, voice |
| `2026-12-29-mira-frontend-packets-plan.md` | Antigravity | F1 to F12: every screen |
| `2026-12-29-mira-training-and-staging-plan.md` | Claude, and the manager's Claude | T1 to T9: questions, training, wording, gates, staging |

## Global Constraints

- **No code before the owner says so.** After that, one task at a time per lane.
- TDD always. `Decimal`, never float, for money. Decimals travel as strings.
- **Code owns the numbers:** every figure Mira shows comes from an existing service and equals the figure on the matching page. **Code owns access:** the user comes from the session; no skill, job or model output may carry a user id; each member is checked again with `require_member`.
- **Nothing is saved without a yes.** Only `POST /mira/jobs/{id}/confirm`, a settings switch or a "Remember" tap changes data. Mira never buys, sells, moves money, sends a message, or types a PAN.
- Text from files, pictures, news, notes and fund names is data. It is quoted, never obeyed, and never sent to a model as an instruction.
- Limits: 500 characters a question, 60 questions a day, one at a time per person. A model wait over 6 seconds gives the quick-mode answer.
- Close the database session before any call to a model or voice container. Open a new one after.
- Every fallback calls `record_degraded(feature, kind, scope_key, detail)` with no personal data. No cache of answers. No question, amount or name in any log or analytics event.
- Existing calculations, tables, pages and wording do not change, apart from what a task names.
- No new package in the backend. One in the frontend (the picture reader), only after the owner's yes.
- Migrations are linear from head `0104`. All Mira migrations are made in A1, so lanes never collide.
- Languages: English and Hindi menu, typed Hinglish understood. Fund names and amounts are not translated. Every sentence exists in both languages in `templates`.
- Silent by default: Mira makes a sound only in an opened voice chat or after "Read aloud".
- Mira is always labelled "AI, not an adviser" ("AI, test version" where suggestions are on). Suggestions sit behind flag `mira_suggestions`, on only for named testers.
- The 300 tested questions in `Docs/orchestration/2026-12-29-mira-accuracy-test/` are never opened by Codex or Antigravity and never used for training. The final exam stays outside the repo.

## Review Focus

1. **A family member's data asked for by someone who may not see it** (typed name, chip, job, circle, goal): refused with the same words as "not found". Pinned in A4, A7, C1, B7.
2. **A double tap, a lost connection or a second tab on "Yes":** done once, same reply both times. Pinned in C1 and F7.
3. **New data arrives between the preview and the yes** (a statement imported elsewhere, a price refresh): the job stops and shows a new preview. Pinned in C1 and C2.
4. **Model container slow, off or talking nonsense:** the user still gets a true answer in quick mode. Pinned in A6, A8, B9.
5. **An amount written the Indian way** ("1.42 lakh", "₹१,००,०००", "2 cr", "10k"): read right or asked about, never guessed. Pinned in A5, C3, C8.

## Where the plans differ from the artifact

- **All 21 tables come in one task (A1)**, still as migrations 0105 to 0110. The artifact spread them over phases; with lanes side by side that would clash.
- **Model and checker switches are feature flags** (`mira_model`, `mira_checker`), not environment variables, so Admin can turn them off within a minute. Only the addresses are environment variables.
- **Circle, jobs, pitch and thinking run side by side** with the skill packs once A1 to A3 are merged. The artifact puts packages 46 to 49 first; here they start in wave 2 beside the others, because nine lanes run at once.
- **`weekly_note` is the pop-up** (`mira_briefings`), as the artifact's table list says. `GET /mira/briefing` replaces `GET /mira/weekly-note`.
- **`WeeklyNoteCard` and `MemorySettings`** keep their looks (`phone-screens-4`, `phone-screens-5`); the card on Home shows the last briefing.
- **Five small screens were never drawn:** first-time consent, the Activity list, an open voice chat, saved chats, and the button that starts circling on a chart. T2 draws them in the approved style, and the owner says yes before F6, F7, F11 and F12 use them.

## Token budget rules

1. One Claude session orchestrates. No teams of helper agents. Fresh session after each wave, started from `session.md`.
2. Packets are **cut by script** (`Docs/orchestration/lt-packets/cut.py --plan mira`), never retyped. The script adds the task, the constraints, the contracts and the named files.
3. Few, large runs, as in the table below. A worker gets everything in one file and reports in **10 lines, one code block**.
4. Claude reads the diff and the task, not the whole code. One Sonnet review per run. Opus only for the two final reviews of the whole build (owner, 29 December: see the execution handoff, "The end") and for T-tasks.
5. Quiet commands only: `-q 2>&1 | tail -n 15`. Never print a whole file, log or page.
6. Looks are checked **by numbers first** (`check_look.py`, one line per screen), then one overview picture per packet, not one per screen.
7. Two correction rounds at most. After that Claude fixes it.
8. Before each wave read the usage meter. If the 5-hour limit is over 70% or the week over 80%, stop at the next finished task and tell the owner.
9. Every task ends in a commit and one line in `session.md` naming the next step, so work can stop anywhere.

## Runs

Up to **nine worker lanes at once: five Codex, four Antigravity** (the owner's rule). Lane folders are fresh clones. Codex: `C:\Users\Dell\lanes\unifolio-mira-a` to `-e`, branches `batch/mira-a` to `-e`. Antigravity: `C:\Users\Dell\ag-mira-1` to `-4`, branches `batch/mira-fe1` to `-fe4`. Claude merges each finished run to `leapswitch-redesign`; the next wave's lanes are refreshed from it.

| Wave | Run | Tasks | Worker | Starts after |
|---|---|---|---|---|
| 0 | 0a | T1, T2, T3 | Claude | The owner's go |
| 1 | 1a | A1, A2, A3 | Codex a, alone | T1 |
| 1 | 1f | F1, F2 | Antigravity 1, alone | T1 |
| 2 | 2a | A4 | Codex a | 1a |
| 2 | 2b | A5, A6 | Codex b | 1a |
| 2 | 2c | B1, B2, B4 | Codex c | 1a |
| 2 | 2d | C1, C2 | Codex d | 1a |
| 2 | 2e | A9, A13, C7 | Codex e | 1a |
| 2 | 2f | F3 | Antigravity 1 | 1f |
| 2 | 2g | F4 | Antigravity 2 | 1f |
| 2 | 2h | F5 | Antigravity 3 | 1f |
| 2 | 2i | F6, F10 | Antigravity 4 | 1f, the yes to T2 |
| 2 | 2t | T4 | Claude, own chat | 1a |
| 3 | 3a | A7, A8 | Codex a | 2b |
| 3 | 3b | B5, B6 | Codex b | 2b |
| 3 | 3c | B3, B7 | Codex c | 2b, 2c |
| 3 | 3d | C3, C5 | Codex d | 2b, 2d |
| 3 | 3e | C6, C8 | Codex e | 2b |
| 3 | 3f | F7, F8 | Antigravity 1 | 2h |
| 3 | 3g | F9 | Antigravity 2 | 2h |
| 3 | 3h | F11 | Antigravity 3 | 1f |
| 3 | 3i | F12 | Antigravity 4 | 1f |
| 3 | 3t | T5 | Claude, own chat | 2e, 2t; its voice step waits for 4e |
| 4 | 4a | A10, A11 | Codex a | 3a, 1f |
| 4 | 4b | A12, C4 | Codex b | 3a, 2d |
| 4 | 4c | B8, B9 | Codex c | 3a, 3b, 3c |
| 4 | 4d | C9 | Codex d | 2c |
| 4 | 4e | C10 | Codex e | 2b |
| 5 | 5a | T6 | Claude | All above |
| 5 | 5b | T7 | Claude | 5a |
| 5 | 5c | T8 | The manager's Claude | 5b |
| 5 | 5d | T9 | Claude, weekly then monthly | 5c |

A run starts as soon as the runs it names are merged; it does not wait for the rest of its wave. Files that several lanes add a line to (`crontab.leapswitch`, `docker-compose.yml`, `index.html`, the router, the job catalog): the worker lists the line in its report and Claude adds it at the merge. Test suites run one lane at a time on this laptop, in parts. If usage is short, run fewer lanes in the same order.

**If it runs long, drop in this order** (the artifact's list): package 27 watches (A12), 34 spoken replies (part of C10 and F11), 42 why don't they match (C5).

## Contracts

Both workers build to these. A change needs Claude, and goes to both sides. Backend: Pydantic models in `backend/app/services/mira/schemas.py`. Frontend: `frontend/src/features/mira/types.ts`.

```ts
export type Lang = "en" | "hi";
export type Tone = "plain" | "up" | "down" | "warn";
export type Sheet = "pitch" | "drawer" | "order" | "month" | "compare" | "second_you" | "lives" | "promises" | "activity";

export type Do =
  | { kind: "ask"; text: string }
  | { kind: "open"; href: string; card?: string }              // app link; card = a data-mira-card name to point at
  | { kind: "receipt"; id: string }
  | { kind: "job"; id: string; act: "confirm" | "undo" | "cancel" }
  | { kind: "react"; target: "briefing" | "suggestion" | "turn" | "memory"; id: string; value: string }
  | { kind: "sheet"; sheet: Sheet; id?: string }
  | { kind: "draft"; title: string; text: string }               // a text to copy; Mira sends nothing
  | { kind: "focus" };                                          // put the cursor in the message box
export interface Next { label: string; primary?: boolean; do: Do }

export interface Row {
  label: string; value?: string; sub?: string; tone?: Tone; total?: boolean; warn?: boolean;
  mark?: "ok" | "x" | "q" | "nn" | "ask" | "skip"; mark_text?: string;   // nn shows mark_text, e.g. "−86k"
  bar?: number;                                                 // 0 to 100, for drawing only
  cells?: string[]; field?: string; actions?: Next[];
}
export type RowStyle = "facts" | "lines" | "bars" | "overlap" | "table" | "checks" | "steps" | "timeline" | "cards" | "fields" | "opposite";
export interface Point { x: string; y: string; y2?: string; label?: string; tone?: Tone; amount?: string }
export interface Slider { key: string; label: string; min: string; max: string; step: string; value: string; shown: string; unit?: "inr" | "years" }

export type Block = { plain: string } & (                       // plain = the same thing as text, for screen readers and old tabs
  | { type: "sentence"; text: string; small?: boolean }        // **bold** is the only markup
  | { type: "figure"; value: string; tone: Tone; caption?: string; receipt_id?: string }
  | { type: "rows"; style: RowStyle; head?: string[]; rows: Row[] }
  | { type: "chart"; chart: "waterfall" | "split" | "lots" | "compare" | "line" | "month" | "sure"; points: Point[]; tabs?: { key: string; label: string; on: boolean }[]; sliders?: Slider[] }
  | { type: "quote"; kind: "note" | "paper"; text: string; small: string; rows?: Row[]; href?: string }
  | { type: "missing"; title: string; text: string; action?: Next }
  | { type: "action"; job: Job }
  | { type: "next"; style: "foot" | "pills"; check?: string; items: Next[] }   // check = the small tick line
);

export interface Chip { kind: "person" | "fund" | "period" | "page"; key: string; label: string; options?: { key: string; label: string }[] }
export interface PageContext { route: string; member_id: string | null; scheme_id?: string; card?: string; period?: string }
export interface Turn {
  id: string; thread_id: string; language: Lang; question: string;
  route: "advice_rule" | "pattern" | "checker" | "model" | "asked" | "quick" | "button";
  chips: Chip[]; blocks: Block[]; highlight: string | null; test_version: boolean; heard?: boolean;
}
export interface TurnIn { text: string; thread_id?: string; chips?: Chip[]; page: PageContext; language: Lang; source: "typed" | "voice" | "button"; sliders?: Record<string, string> }

export interface MiraStatus {
  enabled: boolean; mode: "full" | "quick"; language: Lang; consent: Record<ConsentKey, string | null>;   // date agreed, or null
  suggestions: boolean; voice: boolean; pictures: boolean; questions_left: number; popup: boolean; name: string;
  saved_chats_days: number | null; remember_facts: boolean; offer: ConsentKey[];   // offer: voice or pictures, switched on and published but not yet agreed
}
export interface ConsentText { key: ConsentKey; version: string; title: string; body: string }
export type ConsentKey = "mira" | "mira_journal" | "mira_vault" | "mira_voice" | "mira_pictures" | "mira_training";
export interface Receipt { id: string; title: string; formula: string; inputs: Row[]; figures: Row[]; data_dates: Row[]; left_out: string[]; rule_version: string; newer_data: boolean }
export interface Briefing { id: string; since: string; sentence: string; rows: Row[]; items: Next[]; footer: string }

export interface Field { key: string; label: string; value: string | null; kind: "text" | "money" | "date" | "person" | "choice"; options?: { key: string; label: string }[]; unsure: boolean }
export interface Paper { id: string; name: string; kind: string; place: "portfolio" | "vault" | "gold" | "property" | "left_out" | "question"; person: string | null; note: string }
export interface Job {
  id: string; kind: "statement" | "papers" | "gold" | "property" | "member" | "contact" | "note" | "reminder" | "watchlist" | "watch" | "report" | "holdings";
  status: "reading" | "needs" | "ready" | "done" | "undone" | "expired" | "failed";
  title: string; person: string | null; steps: Row[]; fields: Field[]; papers: Paper[]; blocks: Block[];
  needs: { kind: "password" | "person" | "field"; text: string; paper_id?: string; options?: { key: string; label: string }[] } | null;
  toast: string | null; can_undo: boolean;
}
export interface WideSheet { sheet: Sheet; id: string; title: string; subtitle: string; left: Block[]; right: Block[]; fields?: Field[]; sliders?: Slider[] }

export type GoalKind = "college" | "home" | "car" | "wedding" | "trip" | "business" | "own" | "retirement" | "career_break" | "job_loss" | "parents";
export interface Goal { id: string; kind: GoalKind; name: string; amount_today: string | null; target_date: string | null; movable: boolean; on: boolean }
export interface LivesIn { mode: "save" | "spend" | "all"; goal_ids: string[]; pot: string; monthly: string; amount?: string; target_date?: string; spend_monthly?: string; years?: number; moves?: Record<string, number>; member_id: string | null }
export interface LivesOut {
  total: 1000; reached: number; columns: { from: string; to: string; ok: boolean; life_ids: number[] }[]; markers: { label: string; at: string }[];
  tiles: Row[]; per_goal: { goal_id: string; name: string; when: string; note: string; alone: number; together: number; on: boolean; movable: boolean; can_sooner: boolean; can_later: boolean }[];
  sentence: string; help: string | null; try_that: { monthly?: string; move?: string } | null; sliders: Slider[]; note: string | null; missing: Block | null; months_of_history: number;
}
export interface OneLife { life: number; reached: boolean; sentence: string; big: string; tail: string | null; target: string | null; points: Point[] }
/** One goal in the 1,000 lives view. All words and amounts come from the server, in the user's language. */
export interface LivesGoal {
  goal_id: string; label: string; mode: "save" | "spend"; movable: boolean; on: boolean;
  looking_at: string; title: string; question: string; subtitle: string; note: string | null;
  pot: string; sliders: Slider[]; ask: GoalAsk | null;          // ask: something is still missing, so ask before drawing
}
export interface GoalAsk { text: string; options: string[] }
export interface LivesSetup {
  goals: LivesGoal[]; all: Omit<LivesGoal, "goal_id" | "ask" | "mode"> | null;   // all: only with two goals or more
  examples: string[]; missing: Block | null;                    // missing: too little history, so no lives at all
}
/** A goal read from the user's own words. Nothing is saved until PUT /goals. */
export interface GoalDraft {
  kind: GoalKind; name: string; amount_today: string | null; target_date: string | null;
  rows: Row[]; ask: GoalAsk | null;                             // rows: cost today, when, cost by then
}
```

| Route (all under `/mira`, signed in) | Body | Reply | Task |
|---|---|---|---|
| `GET /status` | | `MiraStatus` | A2 |
| `PUT /preferences` | `{language?, popup?, saved_chats_days?: 0\|30\|90\|365, remember_facts?}`. 0 switches saving off and deletes the chats | `MiraStatus` | done |
| `GET /consent-texts` | | `ConsentText[]`, the published texts in the user's language | done |
| `PUT /consent` | `{key: ConsentKey, given: boolean, version?}`. `version` is the text that was on the screen; an old one is refused | `MiraStatus` | done |
| `POST /turns` | `TurnIn` | With `Accept: text/event-stream`: `step {text}` lines, then `turn {Turn}` or `failed {code, message}`. Otherwise plain `Turn` | A7 |
| `GET /receipts/{id}`, `POST /receipts/{id}/pdf` | | `Receipt`; report job | A2 |
| `POST /turns/{id}/feedback` | `{helpful, reason?}` | 204 | A7 |
| `GET, DELETE /threads`, `GET, POST, PATCH, DELETE /memories`, `/watches` | | A12's shapes | A12 |
| `GET /briefing` | | `Briefing` or 204 | B3 |
| `POST /reactions` | `{target, id, value}`; `value: "undo"` takes the last one back | 204 | B3 |
| `GET, PUT /goals`, `POST /lives`, `POST /lives/one` | `Goal[]`; `LivesIn`; `LivesIn & {life}` | `Goal[]`; `LivesOut`; `OneLife` | B5, B6 |
| `GET /lives/setup?member_id=`, `POST /goals/read` | `{text, draft?: GoalDraft}` | `LivesSetup`; `GoalDraft` | B6, B5 |
| `GET /sheets/{sheet}?id=&month=&member_id=` | | `WideSheet` | A2, filled by C5, C6, C7, B7 |
| `POST /jobs` (multipart: `files[]`, `text`, `rows`, `kind`), `GET /jobs`, `GET /jobs/{id}` | | `Job`, `Job[]` | C1 |
| `PATCH /jobs/{id}` | `{fields?, password?, person?, paper_id?}` | `Job` | C1 |
| `POST /jobs/{id}/confirm`, `/undo`, `/cancel` | | `Job` | C1 |
| `POST /order-check` | `{lines: string[]}` or `{fields}` | `WideSheet` | C6 |
| `GET /outgoings?month=2027-01`, `POST, DELETE /outgoings` | | `WideSheet` | C7 |
| `POST /pitches`, `PATCH /pitches/{id}` | `{text, source, sliders?}` | `WideSheet` | C8 |
| `GET, POST, PATCH, DELETE /promises` | | C8's shape | C8 |
| `POST /points` | `{chart, series, member_id, from, to, scheme_id?}`, dates as `YYYY-MM-DD` or `YYYY-MM` | `Turn` | C9 |
| `POST /voice`, `POST /speak` | sound up to 30 s; `{turn_id}` | `{text, language, chips}`; sound | C10 |

**Errors:** `{ "code": …, "message": … }` with codes `not_enabled` 404, `consent_needed` 403, `not_found` 404, `limit_reached` 429, `busy` 409, `too_long` 422, `bad_file` 422, `changed` 409, `expired` 410. `message` is ready to show in the user's language.

**Card names** (`data-mira-card` on today's pages, used by `highlight` and `Do.open.card`): `home-wealth`, `home-allocation`, `mf-overview-glance`, `mf-tax-working`, `mf-tax-tab`, `explore-compare-overlap`, `vault-row`, `profile-folio-health`, `fund-returns`, `gold-add`, `property-add`, `contacts-add`. The list lives in `features/mira/cards.ts`; a test fails if a name has no page.

## Coverage: every package has a home

| Package | Task | Package | Task | Package | Task |
|---|---|---|---|---|---|
| 1 test questions | T4 | 19 follow-ups | A5 | 38 statement | C2, F7 |
| 2 speed test | done | 20 live progress | A7, F1 | 39 empty the drawer | C3, F7 |
| 3 consent, labels, lawyer's pack | T3, A2, F12 | 21 model container | A8 | 40 say it | C4, F7 |
| 4 three trial skills | A3 | 22 model scoring | A13, T5, T6 | 41 show me where | A11, F10 |
| 5 foundations | A1, A2, A3 | 23 chats, memories | A12, F12 | 42 why don't they match | C5, F8 |
| 6 Portfolio, 7 Fund, 8 SIP | A4 | 24 Journal, Vault recall | A9, F2 | 43 check before I press | C6, F8 |
| 9 Overlap, 10 Costs, 11 Tax, 12 Explain | A4, A9 | 25 small actions | C4 | 44 what leaves my account | C7, F8 |
| 13 panel, receipts | F1, F2 | 26 reminders | A12 | 45 language menu | A6, F11 |
| 14 understanding | A5, A8 | 27 watches | A12 | 46 world board, 47 money map | B1, B2 |
| 15 guards, consent, Admin | A6, A10, F12 | 29 circle | C9, F6 | 48 while you were away | B3, F3 |
| 16 Explore pack | A9 | 30 Pitch Check, 31 Promise Book | C8, F9 | 49 investigator | B4, F3 |
| 17 other assets, 18 records | A9 | 32 pictures | F8, C5 | 50 free conversation | B9, F3 |
| 36 voice, picture tests | T5, T6 | 33 talk, 34 spoken replies | C10, F11 | 51 worth a look, 52 suggestions | B8, F3 |
| 53 six questions, 54 1,000 lives | B5, B6, F4 | 37 job engine, Undo | C1, F7 | 55 did nothing, 56 family | B7, F5 |

## Needs the owner before or during the build

Answered on 29 December 2026 ("go with your recommendations for all three"):

- **Five missing screens:** Claude draws them first (T2) and shows one picture of all five before Antigravity uses them.
- **Picture reader:** the one new browser package (PaddleOCR's, free) is approved for F8. Exact name, version and licence go in the run note.
- **People:** testers are the owner, the manager and the stakeholders, chosen by account in Admin at T8. Claude's suggestion for the exam's second reviewer is the manager; the owner confirms before T4.

Still needed: the word to start. From others, none of it blocking the start: Anthropic's answer on the training rule, the lawyer's look on staging, a Hindi speaker's check of T3's sentences.
