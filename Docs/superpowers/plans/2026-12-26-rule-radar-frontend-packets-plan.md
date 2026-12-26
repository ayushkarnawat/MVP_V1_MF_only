# Rule Radar: Front End Packets (Antigravity)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Claude commits and checks the look.

**Goal:** The Rule radar screen in Admin, looking exactly like the approved pictures.

**Architecture:** One page, one drawer and one dialog in `frontend/src/admin/features/radar/`, built from the shared admin parts plus one small ready-made CSS file. Built on fixtures, so it does not wait for the server.

**Tech Stack:** React, TypeScript, Vite, Vitest, Testing Library.

**Spec:** `Docs/orchestration/2026-12-18-rule-radar-plan.html`, sections 6 (fix 10) and 10.

## Global Constraints

- **What wins:** the pictures and `measures.md`, then the markup in this packet, then your own judgement. Do not redesign, add, rename or "improve" anything. If something is not shown, leave it out and say so in the report.
- Two known differences from the pictures: "Last read …" stands in the page header left of "Check now" (not in the top bar), and the drawer keeps its X. The sidebar and top bar around the page stay as the app has them.
- Every text is copied letter for letter from this packet, with its `·`, `’`, `“ ”` and `…`. All texts live in `radarCopy.ts`.
- Colours only through the variables in the CSS file. Light and dark both work without extra code.
- Use the parts in `frontend/src/admin/ui/` and `components/Chip.tsx` as they are; do not change them. Copy `radarPage.css` as it is attached; if a value seems wrong, report it.
- No new package. Touch only the files the packet names. **File tools only: no shell, no npm, no tests, no git.** Write the tests; Claude runs them.
- Text from the server is shown as text. No `dangerouslySetInnerHTML`. Links open with `target="_blank" rel="noopener noreferrer"`, and only when they start with `https://`.
- Dates look like `18 Dec 2026`; without the year where the packet shows it so. `istTime.ts` gives `formatClock` (13:05).
- Every button has `type="button"`, `data-clickable` and a `data-effect`, as elsewhere in Admin.
- Also read `Docs/orchestration/ui-common-rules-antigravity.md`.

## Review Focus

See the master plan. For the screen, these are pinned by tests marked `// [RF]`: a very long title, a reply that fails, an item with no dates, words or areas, a second click on Save while it is being saved.

---

## Packet F1: The Rule radar page (four tabs)

**Files:** Create in `frontend/src/admin/features/radar/`: `RadarPage.tsx`, `radarApi.ts`, `radarCopy.ts`, `radarPage.css`, `fixtures.ts`, `RadarPage.test.tsx`. Modify `frontend/src/admin/lib/adminNav.ts`, `lib/adminTypes.ts`, `shell/AdminSidebar.tsx`, `shell/adminShell.css` (move `.ufa-nav-count` there), `AdminApp.tsx`.

**Attach:** Docs/orchestration/rr-reference/radarPage.css, Docs/orchestration/rr-reference/measures.md
**Attach:** Docs/orchestration/rr-reference/pictures/inbox-1-needs-a-decision-light.png, Docs/orchestration/rr-reference/pictures/inbox-1-needs-a-decision-dark.png, Docs/orchestration/rr-reference/pictures/inbox-2-quiet-day-light.png, Docs/orchestration/rr-reference/pictures/inbox-2-quiet-day-dark.png
**Attach:** Docs/orchestration/rr-reference/pictures/inbox-3-dates-ahead-light.png, Docs/orchestration/rr-reference/pictures/inbox-3-dates-ahead-dark.png, Docs/orchestration/rr-reference/pictures/inbox-4-everything-published-light.png, Docs/orchestration/rr-reference/pictures/inbox-4-everything-published-dark.png

**Interfaces:** Produces for F2: the types below, `fetchRadar(tab, page): Promise<RadarList>`, `RadarPage({ me, initialData? })`, and `onOpen(id: number)` behind each title.

```ts
export type RadarStatus = "new" | "not_relevant" | "noted" | "action" | "done";
export type RadarTab = "decision" | "action" | "ahead" | "all";
export interface RadarRow {
  id: number; title: string; source_label: string; published: string | null; matched: boolean; emailed: boolean;
  touches: string; date_found: string | null; status: RadarStatus; deadline: string | null; note: string | null;
}
export interface RadarAhead { date: string; what: string; comes_from: string; emails: string[] }
export interface RadarList {
  today: string; checked_at: string | null; pages_ok: number; pages_total: number;
  tiles: { waiting: number; newest: string | null; next: { date: string; label: string } | null; action: number; published_this_month: number };
  rows: RadarRow[]; ahead: RadarAhead[]; total: number; page: number; page_size: number;
}
// GET adminFetch<RadarList>(`/radar?tab=${tab}&page=${page}`)   (check first how speedApi.ts writes the path)
```

**Markup** (class names are fixed; they carry the look)

```tsx
<div className="ufa-sys-page ufa-radar-page">
  <div className="ufa-sys-ph">
    <div><h1 className="ufa-sys-h1">Rule radar</h1><div className="ufa-sys-sub">{copy.subtitle}</div></div>
    <div className="ufa-radar-actions">
      <span className="ufa-radar-read"><RefreshIcon size={14} />Last read 13:05 · 7 of 7 pages OK</span>
      {/* F2 puts "Check now" here: <button className="ufa-btn ufa-btn-o ufa-btn-s"><RefreshIcon size={14} />Check now</button> */}
    </div>
  </div>
  {tab is decision or action && <KpiTiles columns={4} tiles={…} />}
  <Segmented value={tab} onChange={…} ariaLabel="Rule radar lists" items={…} />
  {rows.length ? <DataTable compact heads={…} rows={…} /> : <div className="ufa-radar-empty">…</div>}
</div>
// title cell: <button className="ufa-radar-title" onClick={() => onOpen(row.id)}>…</button>; add "is-plain" on "Everything published"
```
*(Built with `ufa-radar-ph`, `-h1`, `-sub` in `radarPage.css` instead of the `ufa-sys-` classes: a test forbids importing from another feature.)* Icons are inline SVG, 24 × 24 box, `fill="none" stroke="currentColor" strokeWidth="2"`, round ends; refresh: `M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4`.

**Texts and data**

| Place | Text | From |
|---|---|---|
| Under the title | What regulators published, what it touches, and what we decided. | fixed |
| Last read | `Last read 13:05 · 7 of 7 pages OK`; another day: `Last read 25 Dec 13:05 · …`; never: `Not read yet` | `checked_at`, `pages_ok`, `pages_total` |
| Tile 1 | `Needs a decision` / `3` / `Newest: 18 Dec`; with 0: `All clear` | `waiting`, `newest` |
| Tile 2 | `Next date` / `9 days` (`1 day`, `Today`) / `4 Jan · large, mid and small cap list`; none: `—` / `Nothing planned` | `next`, counted from `today` |
| Tile 3 | `Action` / `1` / `With a developer`; with 0: `Nothing open` | `action` |
| Tile 4 | `Published this month` / `9` / `SEBI circulars` | `published_this_month` |
| Tabs | `Needs a decision` · `Action` · `Dates ahead` · `Everything published` | fixed |
| Heads, decision | Title · Source · Published · Touches · Dates found | rows; no date: `None` |
| Heads, action | Title · Source · Published · Touches · Deadline | rows |
| Heads, ahead | Date (bold) · What to do · Comes from · Emails (`9 Mar, 25 Mar, 5 Apr`) | `ahead` |
| Heads, all | Title · Published · Match · Decision | rows |
| Match | `<Chip tone="warn">Emailed</Chip>`; matched, not emailed: `<Chip tone="warn">Matched</Chip>`; else `<Chip tone="muted">No match</Chip>` | `emailed`, `matched` |
| Decision | new and matched `Open`; new, no match `None`; `Not relevant`, `Noted`, `Done`, `Action needed`; then `: ` and the note when there is one, cut at 60 letters with `…` | `status`, `note` |
| Empty | decision `Nothing needs a decision.` · action `No open actions.` · ahead `No dates ahead.` · all `Nothing published yet.` | |
| Under "all" | `Show more` (`ufa-btn ufa-btn-o ufa-btn-s` inside `ufa-radar-more`), only while more rows exist | `total` |

- All tiles have tone `neutral`. A title is bold up to the first ` [`; the part from `[` on goes into a `<span>` (see the third row in the picture).
- `published` null shows `—`; `touches` empty shows `—`.
- Loading: header and tabs stay, the table place is empty, `aria-busy="true"` on the page. Error: `<Banner tone="neg" role="alert">Rule radar could not be loaded. Try again.</Banner>` between tabs and table.
- **Menu:** `{ id: "radar", label: "Rule radar", route: "/admin/radar", icon: "Bell", permission: "radar.view" }` directly after `sources`. Icon paths in `NAV_ICONS`: `M6 16V11a6 6 0 0 1 12 0v5l2 2H4z` and `M10 21h4`. `AdminMe` gains `counts?: { radar?: number }`; the entry shows `<span className="ufa-nav-count">3</span>` when `me.counts?.radar` is above 0, no other entry does. Route `<Route path="radar" element={<RadarPage me={me} />} />` after `sources`.

**Fixtures** (`fixtures.ts`; the pictures' own data, `today: "2026-12-26"`, `checked_at: "2026-12-26T07:35:00Z"`): `radarDecision`, `radarQuiet`, `radarAhead`, `radarAll`, `radarOwner` (all `radar.` permissions, `counts: { radar: 3 }`), `radarOps` (only `radar.view`). Copy every row from the pictures, with these full titles: `Rationalisation and harmonisation of disclosures relating to executive remuneration by AMCs`, `Framework for net settlement of funds for transactions undertaken by mutual fund schemes in cash market`, `Introduction of Credit Risk-o-Meter as an additional disclosure mechanism for debt securities`.

- [ ] **Step 1: Failing tests** in `RadarPage.test.tsx`

```tsx
it("shows the four tiles as approved")            // texts and notes of tile 1 to 4
it("shows a quiet day")                           // 0 / All clear, 0 / Nothing open, "Nothing needs a decision."
it("shows no tiles on Dates ahead and Everything published")
it("asks the server for the chosen tab")          // /radar?tab=ahead&page=1
it("shows Emailed, Matched and No match")
it("cuts a long note and keeps a very long title readable")   // [RF]
it("shows the error and keeps the tabs")                      // [RF]
it("loads more rows on Everything published")
it("shows the menu entry with its count only with radar.view")
it("shows markup in a title as text")
```
- [ ] **Step 2:** Build. (Claude) runs `src/admin/features/radar`, `src/admin/shell`, `src/admin/lib` and the type check.
- [ ] **Step 3: Compare by reading.** Open each picture and `measures.md` and go through your markup line by line: every text, its order, its class, the column order, which tab has tiles. Fix every difference.
- [ ] **Step 4: Look (Claude).** Cases `RR/01` to `RR/04` in `frontend/fidelity/cases/admin.tsx`; numbers against `measures.md`, then the pictures. Commit `RR-10: Rule radar page`.

**Report:** 10 lines at most, in one code block: files · tests written · what you compared and what still differs · anything left out.

---

## Packet F2: One item, the decision and "Check now"

**Files:** Create in `frontend/src/admin/features/radar/`: `RadarDrawer.tsx`, `DecisionDialog.tsx`, `RadarDrawer.test.tsx`. Modify `RadarPage.tsx`, `radarApi.ts`, `radarCopy.ts`, `fixtures.ts`. `radarPage.css` from F1 already holds every class you need.

**Attach:** Docs/orchestration/rr-reference/measures.md
**Attach:** Docs/orchestration/rr-reference/pictures/item-1-new-light.png, Docs/orchestration/rr-reference/pictures/item-1-new-dark.png, Docs/orchestration/rr-reference/pictures/item-2-copied-light.png, Docs/orchestration/rr-reference/pictures/item-2-copied-dark.png, Docs/orchestration/rr-reference/pictures/item-3-action-needed-light.png, Docs/orchestration/rr-reference/pictures/item-3-action-needed-dark.png

**Interfaces:** Consumes F1. Produces:

```ts
export interface RadarItem extends RadarRow {
  pages: number | null; page_url: string; pdf_url: string | null; words: string[];
  dates: { date: string; quote: string }[]; areas: { touches: string; paths: string[]; needs: string }[];
  copy_text: string; decided_by: string | null; decided_at: string | null;
}
fetchRadarItem(id: number): Promise<RadarItem>                                      // GET /radar/{id}
decide(id: number, body: { status: Exclude<RadarStatus, "new">; deadline: string | null; note: string }): Promise<RadarItem>  // POST /radar/{id}/decision
checkNow(): Promise<{ execution_id: number }>                                       // POST /radar/check-now
```

**Drawer markup.** Use `ui/Drawer.tsx` as it is. Its panel has the class `ufa-drw`, but takes no class name: wrap it in `<div className="ufa-radar-item">`; the CSS already gives it 600 px through that wrapper.

```tsx
<Drawer title={item.title} onClose={…}>
  <div className="ufa-radar-meta">SEBI circular · 18 Dec 2026 · 5 pages</div>
  <div><div className="ufa-eyebrow">Dates found in the document</div>
    <div className="ufa-radar-date"><span>{quote}</span><b>8 Apr 2027</b></div></div>      {/* one line per date */}
  <div><div className="ufa-eyebrow">Words that matched</div><div className="ufa-radar-text">advertisement</div></div>
  <div><div className="ufa-eyebrow">Touches in our app</div><div className="ufa-radar-text">{touches}</div>
    <div className="ufa-radar-paths">services/legal/ · content versions · text files</div></div>
  <div><div className="ufa-eyebrow">Usually needs</div><div className="ufa-radar-text">A lawyer first, then text changes</div></div>
  <a className="ufa-radar-link" …>Open the PDF</a>
  <div className="ufa-radar-btns">
    <button className="ufa-btn">Copy for Claude</button>
    <button className="ufa-btn ufa-btn-o">Action needed</button><button className="ufa-btn ufa-btn-o">Noted</button><button className="ufa-btn ufa-btn-o">Not relevant</button>
  </div>
</Drawer>
```

| Case | What shows |
|---|---|
| `1` page, or `pages` null | `1 page`; the part and its ` · ` are left out |
| Quote | exactly as the server sends it, inside `“ ”` |
| No dates | `None found. Open the PDF to check.` as `ufa-radar-text` |
| No words, no areas | words: the block is left out; areas: `Nothing on our map` and no "Usually needs" |
| Several words or areas | words joined with `, `; one text and path line per area, 8 px apart; needs joined with `; ` |
| No PDF | link text `Open the page`, to `page_url` |
| Decided already | a line above the buttons, class `ufa-radar-meta` with `style={{ marginTop: 0 }}`: `Noted by Asha on 26 Dec 2026: <note>`; with a deadline: `Action needed by 8 Apr 2027, set by Asha: <note>` |
| Status `action` | the button `Action needed` is replaced by `Done`, same place and style |
| Without `radar.triage` | only `Copy for Claude`; no `Check now` on the page |

**Dialog.** Overlay `ufa-radar-ov`, box `ufa-radar-dlg` with `role="dialog" aria-modal="true"`; keyboard handling (Escape, Tab stays inside, focus returns) as in `features/jobs/RunNowDialog.tsx`.

| Part | Text and rule |
|---|---|
| Title (`ufa-h2`) | the button's own text: `Action needed`, `Noted`, `Not relevant`, `Done` |
| Deadline, only for Action needed | `<label className="ufa-lbl">Deadline</label>`, `<input type="date" className="ufa-inp">`, filled with the item's deadline, else its `date_found`; hint (`ufa-hint`) `Emails go out 30, 14 and 3 days before.`; earliest day is `today` |
| Note | `ufa-lbl` `Note`, `<textarea className="ufa-inp" maxLength={500}>`, empty |
| Buttons (`ufa-radar-btns`) | `Save` (`ufa-btn`), `Cancel` (`ufa-btn ufa-btn-o`) |
| Save | off until the note has a letter and, for Action needed, a date is set; while saving it is off and reads `Saving…` |
| Error | `ufa-hint ufa-hint-err` under the note: `Not saved. Try again.` |

After saving: dialog and drawer close, the list and tiles load again, toast `Saved`.

**Toast.** `<div role="status" className="ufa-radar-toast"><CheckIcon size={16} />…</div>`, gone after 4 seconds. Copy: `Copied, with the full text of the circular. Paste it into Claude.` When the item has no document text (`copy_text` holds `The text could not be read.`): `Copied without the text. Open the PDF and add it.` Copying refused by the browser: `Could not copy. Allow the clipboard for this page.` Check icon: `m5 12 5 5 9-10`.

**Check now.** Starts with `checkNow()`, reads `Checking…` and is off. The page asks for the list again every 10 seconds until `checked_at` changes, for 3 minutes at most, then the button returns. 409: toast `Already checking.` Other errors: toast `Could not start. Try again.` Leaving the page stops the asking.

**Fixtures:** `radarItem` (the pictures' circular), `radarItemBare` (no dates, words, areas, PDF), `radarItemAction` (status `action`, decided).

- [ ] **Step 1: Failing tests** in `RadarDrawer.test.tsx`

```tsx
it("shows the item as approved")
it("shows an item with no dates, words, areas or PDF")                 // [RF]
it("copies the server's text and says so")                             // clipboard gets copy_text exactly
it("says so when the text could not be read, and when copying is refused")
it("asks for a deadline and a note on Action needed, only a note on the others")
it("sends one request when Save is clicked twice")                     // [RF]
it("keeps the note when saving fails")
it("offers Done on an item in Action")
it("hides the decision buttons and Check now without radar.triage")
it("checks now, waits for a new time, and stops when the page is left") // fake timers
it("closes with Escape and gives the focus back to the title")
```
- [ ] **Step 2:** Build. (Claude) runs `src/admin/features/radar` and the type check.
- [ ] **Step 3: Compare by reading** with the six pictures and `measures.md`: drawer 600 px wide, line spacing 16 px, date line with a thin rule under it, dialog 500 px wide and 150 px from the top, toast 28 px from the bottom. In the pictures the green button sits 4 px too low: yours stands in line with the others.
- [ ] **Step 4: Look (Claude).** Cases `RR/05` to `RR/07`; numbers, then pictures. Commit `RR-10: item, decision and check now`.

**Report:** as in F1.
