# PRD-14 — Journal

**Status:** Current (as built)
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner area:** Customer web app → Mutual Funds → Journal (`/portfolio/mutual-funds/journal`); backend `api/journal.py`
**Related:** [PRD-12 Vault](PRD-12-Vault.md) · [PRD-13 Tax](PRD-13-Tax.md) · [PRD-16 Export and reports](PRD-16-Export-and-Reports.md) · [PRD-17 Reminders and notifications](PRD-17-Reminders-Notifications-Folio-Health-Contacts.md) · [PRD-21 Planning (what-if)](PRD-21-Planning.md) · [Database schema](Database-Schema-Unifolio.md) · [Background jobs](../Background-Jobs-Reference.md)

---

## 1. Purpose

A statement shows *what* a family bought. The Journal keeps *why*: decisions, advisor meetings, lessons, goals. Notes can be linked to funds, members, goals, folios, transactions, contacts, Vault documents, portfolio events and tax years, can carry a "review on" date, and can capture a snapshot of the fund as it was on the day of writing. The Journal also watches the portfolio for things worth noting (a new fund, a stopped SIP, overlap rising) and offers to turn them into notes.

## 2. Users

Any signed-in family member with data access (`get_data_user`). Notes belong to the **account** and may be tagged to one household member (`member_id`) or the whole family. No admin has any access to note content (admin account view shows counts only).

## 3. Scope (built)

1. **Notes**: rich text (TipTap/ProseMirror JSON), title, date, type, tags, pin, review date, links, soft delete (trash), restore, version history.
2. **Types**: eight built-in types plus the user's own custom types (name, colour, starting headings), with archive and merge.
3. **Search and views**: all / pinned / review due / trash; filters by type, custom type, tag, member, linked target, date range; free-text search (Postgres full-text, simple dictionary).
4. **Collections**: saved filters, ordered by the user.
5. **Links and backlinks**: notes link to funds etc.; a fund's page shows its notes (`/funds/{scheme_id}/notes`); backlinks list.
6. **Fund snapshot blocks**: values captured when the note is saved against a fund ("Snapshot when written"), shown later next to current values ("Since then").
7. **Worth noting**: auto-detected portfolio events, shown as cards; "Add as note" creates a pre-filled note; "Dismiss" hides it.
8. **Timeline**: dated list of events, including history derived from the first import ("your journal now shows N years of history").
9. **Review reminders**: a banner on the day a note's review date arrives, with "Add follow-up" and "Snooze 3 months"; an email reminder the same day.
10. **Attachments** on a note (JPEG, PNG, PDF; encrypted in the shared object store).
11. **Context panel** beside a note: the linked fund's facts today.
12. **Journal PDF export** (kind `journal`, PRD-16), saved to the Vault.
13. **What-if save**: saving a what-if comparison creates a Journal note with a snapshot (see §5.6).
14. **Account export and delete** include journal data.

## 4. Out of scope / deferred

| Item | State |
|---|---|
| Notes for Gold, Real estate or other assets | Not built (links are generic, but UI offers fund/member/goal/contact) |
| Sharing notes with others, comments | Not built |
| AI-written notes or summaries | Not built |
| `scheme_changed` events | The generator is a stub (`generators.scheme_changes` returns an empty list): such events are never produced, although the label exists |
| Worth-noting card for tax lots turning long-term | The event kind is generated but has no label in `worth_noting.py`, so it is not shown as a card (the user is told by notification instead, PRD-13) |
| Offline editing | The editor shows an "offline" save state but changes are not queued across reloads (unverified beyond the autosave hook) |
| Separate feature flag | None: Journal is always on |

## 5. User flows

### 5.1 Write a note
1. "New note" → drawer with title, type chips, date, tags, linked funds, review date, body.
2. Typing autosaves (`useAutosave`): first save creates (`POST /journal/notes`), later saves update with `expected_version` (`PUT`). Save states: saved, pending, saving, offline, conflict, error.
3. If another tab saved first the server answers `409 {code: "stale", current}` and the screen shows the conflict state with the current version.
4. Starter prompts on an empty journal: "Why I hold my biggest fund", "Notes from an advisor meeting", "A goal I'm saving for", "Custom…".

### 5.2 Find notes
Left rail: All, Pinned, Review due, types, "My types", tags. Top bar: search (Ctrl K), newest first. Count line shows "N notes" or "N results for "q"".

### 5.3 Review a decision
On the review date a banner says "Review date reached" and shows how the linked fund's NAV and category average moved since the note. Choices: Add follow-up (appends a dated heading and clears the review date) or Snooze (1–120 months; UI offers 3).

### 5.4 Worth noting
Cards (max 4 by default; `GET /journal/worth-noting?limit=` 1–100) show events from the **last 31 days** that are not from history, not dismissed, not already noted. "Add as note" (`POST /journal/events/{id}/draft`) creates a draft note; "Dismiss" (`/dismiss`) hides it. Three kinds (`stock_exposure`, `fund_under_small`, `overlap_rising`) stay hidden for the rest of the calendar quarter after a dismissal.

### 5.5 Fund page
The Individual Fund page lists notes linked to that fund (`GET /funds/{scheme_id}/notes`); `GET /journal/fund-blocks/today` supplies today's values for snapshot blocks.

### 5.6 What-if
In the What-if calculator, "Save as note" (`POST /what-if/save`) creates a note of type `fund_note` titled "What-If: <sold> → <bought>" with the comparison table and the user's own view, linked to the funds sold, with the full request and result stored in `snapshots`. The response gives a link `/portfolio/mutual-funds/journal?note=<id>`. A PDF version of the same comparison is report kind `what_if` (PRD-16). The calculator itself is PRD-21.

### 5.7 Export
"Export" opens the Journal export drawer (`JournalExportDrawer`): choose whole journal, current view, or selected notes; chapter pages, tag index, fund snapshots, versions. The PDF is generated in the background and saved in Vault → Created.

## 6. Functional requirements

| ID | Requirement |
|---|---|
| J-1 | A note has a non-empty title or body (`422 empty_note` otherwise). Title ≤ 200 characters. |
| J-2 | Note bodies are stored as a ProseMirror JSON document. Only the allowed node and mark set is accepted; no raw HTML; link targets must be `https:`, `mailto:` or an in-app `/portfolio/` path. Anything else is refused `422 unsafe_doc`. |
| J-3 | Updates use optimistic locking: `expected_version` must equal the stored version, else `409 stale`. Each write increments `version`. |
| J-4 | A version snapshot of the previous content is kept when at least **120 seconds** have passed since the last update, or when the caller asks for it (`keep_version`). Any version can be restored (restoring itself saves the current state first). |
| J-5 | Delete is soft (`deleted_at`). Trash is purged by the nightly job after **30 days**. Restore from trash is possible until then. |
| J-6 | Search covers title, body text and tags; trash view shows only deleted notes. |
| J-7 | A note's links are replaced as a set on save; kinds allowed: `scheme, member, goal, folio, transaction, contact, vault_document, event, tax_year`. Link targets must belong to the same account. |
| J-8 | Review date reminder: one email/notification per (note, review date) (`journal_review_due`, deduplicated). |
| J-9 | Custom types: unique name per account, one of six colours (`violet, sky, amber, pink, teal, slate`); archiving hides but keeps notes; merge moves notes to another type. |
| J-10 | Attachments: JPEG, PNG or PDF by content (magic bytes), ≤ 10 MB each, counted against the family's storage quota (shared with the Vault); served `no-store`. |
| J-11 | All journal endpoints are account-scoped; another account's ids return 404. |
| J-12 | No PAN is stored by the Journal engine; a snapshot stores fund values for the note's links only. (User free text is not scanned; unverified whether any PAN scrub applies to note text.) |

## 7. Business rules

### 7.1 Built-in types
| Key | Label | Starting headings (templates) |
|---|---|---|
| `fund_note` | Fund note | "Why I'm holding", "What would change my mind" |
| `goal` | Goal | – |
| `life_event` | Life event | – |
| `market_view` | Market view | – |
| `advisor_ca` | Advisor / CA | meeting-style headings |
| `idea_watchlist` | Idea / watchlist | – |
| `lesson` | Lesson learnt | – |
| `free_note` | Free note | – |
(`GET /journal/templates/{type_key}` returns the headings; the exact heading texts live in `services/journal/types.py` and `frontend/src/features/journal/journalCopy.ts`.)

### 7.2 Event generators (`services/events/`)
Run after an import (for the imported member) and nightly. Each event has a `dedupe_key` so it is written once.
| Kind | When |
|---|---|
| `new_fund` | A fund appears in a confirmed import |
| `fund_sold_out` | A fund's units reach zero |
| `sip_started`, `sip_changed`, `sip_stopped` | SIP pattern change between imports |
| `statement_imported` | An import was confirmed |
| `overlap_rising` | Overlap rose by ≥ `journal.overlap_rise_pct` (default 10) points |
| `xray_big_change` | X-ray look-through shifted materially |
| `stock_exposure` | One stock ≥ `journal.stock_line_pct` (default 5%) of the portfolio |
| `fund_under_small` | A holding under the small-holding threshold (`overview.small_holding_pct`) |
| `manager_changed` | Fund manager changed (from manager data) |
| `big_market_day` | A large benchmark move |
| `long_silence` | No notes for `journal.silence_months` (default 12) |
| `tax_lot_turning_long_term` | Registered by the tax reminders (PRD-13); no card label |
| `scheme_changed` | Stub; never produced |
Events marked `from_history` come from the first import's old data and appear only in the Timeline.

### 7.3 Review date
Set per note (`review_on`). Snooze adds N whole months (end-of-month safe). Follow-up clears it.

## 8. Data

### 8.1 Tables (migration 0065, 7 tables)
| Table | Purpose |
|---|---|
| `journal_note_types` | Per-account custom types (name, colour, headings, archived) |
| `journal_notes` | Note: type or custom type, title, `body_json`, `body_text`, `note_date`, tags, `pinned`, `review_on`, `snapshots`, `version`, `deleted_at`; GIN full-text index (Postgres) |
| `journal_note_links` | (note, kind, target id, explicit flag) |
| `journal_note_versions` | Saved older versions |
| `journal_collections` | Saved filters with order |
| `journal_attachments` | Attachment metadata → `stored_objects` (kind `journal_attachment`, PRD-12) |
| `portfolio_events` | Detected events: kind, subject, facts JSON, `occurred_on`, `dedupe_key` (unique), `from_history`, `dismissed_at`, `noted_by_note_id` |

### 8.2 API (no prefix; see [API reference](../API-Reference.md))
| Method and path | Purpose |
|---|---|
| `GET/POST /journal/notes` | List (filters `q, view, type_key, custom_type_id, tag, member_id, kind, target_id, date_from, date_to`) / create (201) |
| `GET/PUT/DELETE /journal/notes/{id}` | Read / update with `expected_version` / soft delete |
| `POST /journal/notes/{id}/restore`, `/pin`, `/review/snooze`, `/follow-up` | Note actions (snooze months 1–120) |
| `GET /journal/notes/{id}/versions`, `POST …/versions/{v}/restore` | History |
| `GET/POST/PUT /journal/types`, archive, merge; `GET /journal/templates/{type_key}` | Types |
| `GET/POST /journal/collections`, reorder, delete, `GET /journal/collections/{id}/notes` | Collections |
| `GET /journal/backlinks`, `GET /funds/{scheme_id}/notes` | Link views |
| `GET /journal/worth-noting`, `POST /journal/events/{id}/dismiss`, `/draft` | Event cards |
| `GET /journal/timeline`, `/journal/fund-blocks`, `/journal/fund-blocks/today`, `/journal/context` | Timeline and fund data |
| Attachments: list, upload, download, delete under a note | ≤ 10 MB |
| `POST /reports` with `kind=journal` | PDF (PRD-16) |
Errors: `stale` 409, `not_found` 404, `unsafe_doc` 422, `empty_note` 422, `invalid_input` 422, `conflict` 409.

### 8.3 Settings and job
Settings: `journal.overlap_rise_pct` (10), `journal.stock_line_pct` (5), `journal.silence_months` (12).
Job `journal-nightly` (`scripts/jobs/journal_nightly.py`, `30 2 * * *` IST): run event generators, purge trash older than 30 days, send review-due reminders. No feature flag.

## 9. Edge cases

* Two tabs editing the same note: second save gets the conflict state; no silent overwrite.
* A linked fund that is later sold: the link and snapshot stay; the fund block shows "Since then" values until the fund page is unavailable.
* A removed or merged household member: notes tagged to that member follow the member lifecycle in `services/journal/lifecycle.py` (re-pointed on merge; deleted with the member's data on removal, unverified in detail).
* Review date in the past at creation: the banner shows immediately.
* Pasting rich text: unsafe nodes and marks are dropped client-side by the editor extensions and refused server-side.
* Deleting a Vault document that a note links to: the link stays as a dangling target (unverified display).

## 10. Non-functional notes

* Autosave must not lose input: the editor autosaves ~1 s after typing stops (see `useAutosave`) and flushes on leaving.
* Attachments and PDFs use the encrypted object store; no note content is logged.
* Full-text search uses a Postgres GIN index; on SQLite (tests) a simpler match is used.
* Money: snapshot values are stored as strings of Decimal values.

## 11. Code map

| Area | Path |
|---|---|
| API | `backend/app/api/journal.py`, `backend/app/api/what_if.py` (save as note) |
| Services | `backend/app/services/journal/` (`notes, doc, links, types, search, attachments, lifecycle, review, …`), `backend/app/services/events/` (`generators, registry, worth_noting`) |
| Models | `backend/app/models/journal.py` |
| Migration | `0065_journal` |
| Jobs | `backend/scripts/jobs/journal_nightly.py` |
| Report | `backend/app/services/reports/journal_doc.py` |
| Frontend | `frontend/src/features/journal/` (`JournalPage, JournalWorkspace, JournalNav, NoteList, NoteDrawer, NoteEditor, editor/extensions.ts, editor/useAutosave.ts, WorthNoting, ReviewBanner, TimelineView, ContextPanel, FundSnapshotBlock, VersionPanel, CustomTypeDialog, journalCopy.ts`), `frontend/src/components/reports/JournalExportDrawer.tsx`; path `mutualFunds.journal` in `frontend/src/shell/nav/paths.ts` |

## 12. Test coverage pointers

`backend/tests/services/journal/` (`test_notes, test_doc, test_links, test_search, test_types, test_attachments, test_lifecycle, test_independent_review`); `backend/tests/api/test_journal_routes.py`, `test_journal_wire_shapes.py`; `backend/tests/services/events/`; frontend `features/journal/*.test.tsx`.

## 13. Open questions

1. `scheme_changed` events are a stub: build it or remove the label?
2. Should `tax_lot_turning_long_term` get a Worth-noting label, or stay notification-only?
3. Is a PAN scrub on free-text notes wanted (the Vault refuses PAN-shaped text; the Journal does not)?
4. Journal has no per-note sharing or print-only export of a single note beyond the report drawer; confirm that is enough for launch.
