# AMC Pipelines: Front-End Packets Plan (Antigravity)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. **For Claude, the orchestrator.** Antigravity never reads this file, the other plans or the artifact: it receives one generated packet at a time. Read `2026-12-22-amc-pipelines-master-plan.md` first (contracts, tasks M-1 to M-3). Steps use `- [ ]` checkboxes.

**Goal:** Ten mockup screens built so that they look the same as the artifact, once, for two places: Chrome's side panel and the Admin page.

**Architecture:** One panel in `frontend/src/admin/features/pipelines/panel/`, drawn from `PanelState` (Task R3-6), with no fetching of its own. The Admin page puts it at the right of the month table; the extension shows it alone. The Admin page adds two tabs, History and Collector.

**Tech Stack:** React, TypeScript, plain CSS with live Admin design tokens, Vitest and Testing Library, the fidelity harness in `frontend/fidelity/`, `Docs/orchestration/wave-fe-check.sh ag-amc-<1, 2 or 3> <mode>` in WSL.

**Spec:** `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html` (v15), sections 7.4, 7.7, 8, 12; mockups `A2C` (6 states) and `ADM` (4 states).

## Global Constraints

- **The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a packet sentence and the mockup disagree, the worker stops and asks.
- **Every value is real.** Numbers, names, dates and months in the mockups are samples. The packet's copy table shows which part of each string comes from data, as `{field}`.
- **Tokens, not hex.** Colours only through the token table. Light and dark, both checked.
- **Existing parts are reused:** `AdminShell`, `Segmented`, `DataTable`, `Banner`, `ReasonField`, `Chip`, `adminUi.css`. The sidebar and top bar are the live ones; the packet draws only the content area, the segmented tabs and the panel.
- **Panel:** 440 px wide, full height, its own scroll. In Chrome's side panel it takes the panel's width, from 360 px up, with no sideways scroll.
- **Desktop only.** No phone layout.
- **Accessibility:** real `button`, `table`, `progressbar` and `dialog` elements; every control reachable by keyboard with a visible focus ring; result lines say their state in words, never by colour alone; upload progress and check results are announced politely.
- **Test ids:** `amc-<area>-<element>`, listed per packet.
- **Files:** only those the packet lists. No new dependency.
- **Forbidden:** inventing copy, adding helper text, extra buttons or tooltips, rounding differently, showing a sample value.

## Review Focus

1. Long names: "HSBC Medium to Long Term Fund" with a status at the right never pushes the status out of a 360 px panel (U2).
2. Zero and one: "1 file last month", "1 needs a look", an empty due list, a house with no last month (U1).
3. Nothing sample-shaped is left: no "HSBC", "December 2026", "300" or "Kotak" in any component file (every packet).
4. The panel is closed or the server is lost during an upload: the state shown after reopening is the true one (U4).
5. Remove cannot be pressed without a reason, and a double click sends one request (U5a).

## How a packet is made and checked

- [ ] **Step 1: Tests first.** Claude writes the packet's failing component tests from the lists below, using the frozen fixtures, on the packet's lane branch. Run in WSL: `wave-fe-check.sh ag-amc-<n> test src/admin/features/pipelines/panel`; expect FAIL because the component does not exist.
- [ ] **Step 2: Delta.** Claude writes `<packet>.delta.md` (25 lines): files, copy table, states, test ids, acceptance.
- [ ] **Step 3: Generate.** `python Docs/orchestration/amc-packets/make_packet_amc.py <packet>`. It holds the mockup's HTML word for word, light and dark pictures, the element table with pixel values, the token table, the delta and the test path. The script fails if a visible string or a colour is missing.
- [ ] **Step 4: Copy the packet** and the pictures into the lane folder `C:\Users\Dell\ag-amc-<n>`, commit, `ls` it, then give the owner the prompt: worker Antigravity, folder and branch of the lane, new or reused, packet path.
- [ ] **Step 5: Checks.** `test`, `types`, `lint` for the packet's paths.
- [ ] **Step 6: Fidelity.** Add the packet's cases to `frontend/fidelity/cases/pipelines.tsx`, capture light and dark at 1440 × 810 (panel cases also at 440 and 360 wide), compare with the mockup trees through `compare_gre.py --summary`. **Pass:** every mockup string present; each element within 2 px in position and size; same font size, weight, colour token, padding and corner radius. Then Claude looks at the two pictures side by side once.
- [ ] **Step 7:** Differences go back as one correction packet that lists only the differences. At most two; then Claude fixes the rest directly.
- [ ] **Step 8:** Merge, log one line in `delegation-log.md`.

Order, up to three lanes at once: **wave 2** U1, U5a, U6; **wave 3** U2, U3, U4 (all on U1's frame); **wave 4** U5b, which puts the page together and switches it on.

## Files

| File in `features/pipelines/` | Packet | Responsibility |
|---|---|---|
| `panel/PanelShell.tsx`, `panel/panel.css`, `panel/PanelButton.tsx`, `panel/ResultLine.tsx` | U1 | Header, sections, the button, the line with an icon, title and note |
| `panel/copy/<packet>.ts` | each packet its own | Its strings, as functions of data, so parallel packets never edit one file |
| `panel/HouseList.tsx`, `panel/NextHouse.tsx` | U1 | List and the "Now" card |
| `panel/FileChecklist.tsx`, `panel/CollectView.tsx`, `panel/StartCollecting.tsx` | U2 | Many files; Admin's Collect tab |
| `panel/CheckResultView.tsx`, `panel/SheetsTable.tsx`, `panel/SavedView.tsx` | U3 | Check, every sheet, saved |
| `panel/FileProblem.tsx`, `panel/PanelNotice.tsx`, `panel/PanelSettings.tsx` | U4 | The problem cases, the states without a mockup, the extension's settings |
| `MonthTable.tsx`, `IntakeHistory.tsx`, `RemoveDialog.tsx` | U5a | The month table, History and Remove, as parts |
| `PipelinesPage.tsx` (rewritten), `HousePanel.tsx`, `DropZone.tsx` | U5b | The Admin page, put together |
| `CollectorDevices.tsx`, `connectCollector.ts` | U6 | The Collector tab |
| Deleted in U5b: `IntakePage.tsx`, `DryRunPanel.tsx`, `DueList.tsx`, `pipelinesApi.ts`, `pipelinesCopy.ts`, old `fixtures.ts`, and their tests | U5b | Replaced |

`panel/` files import nothing from outside `panel/` except types and design tokens, because the extension builds them too.

---

## Packet U1: Panel frame and the month's list

**Mockup:** `a2c-2`. **Fixture:** `due_list.json`, `due_list_empty.json`.

**Produces:** `PanelShell({ title, badge, children })`; `PanelButton({ primary, onClick, disabled, children })`; `ResultLine({ tone: "ok" | "bad" | "warn" | "muted", title, note })`; `HouseList({ due, onOpen, onOpenPage, onNotOutYet })`, which draws the month's counts, then `NextHouse({ item, onOpenPage, onNotOutYet })` for the first item that is `due`, `late` or `auto_failed`, then every other item in the given order.

**Copy**

| Mockup text | Built as |
|---|---|
| Unifolio Collector / Staging | `Unifolio Collector`, badge from `environment` |
| December 2026 files · houses our users hold come first | `{Month YYYY} files · houses our users hold come first` |
| **9 of 21 done** · 1 needs a look · 11 to do | `{done} of {total} done` · `{needs_look} needs a look` ("need a look" from 2) · `{to_do} to do`; a zero part is left out |
| Edelweiss · holdings / Now | `{short_name} · {kind}`, tag `Now` |
| 1 file last month · saved 21 Dec | `{n} file(s) last month · saved {d Mon}`; the second part only if saved before |
| What to pick / "…". Not the fortnightly debt file. | `What to pick`, `hint.pick`, then `hint.avoid` |
| Open page, Not out yet | same |
| Holdings · 44 files last month; Factsheet · 1 file; Holdings · 17 files | `{Kind} · {n} file(s)`; "last month" is added only for a house still to do with more than one file |
| Holdings · automatic run failed — failed | `auto_failed` |
| saved; 1 needs a look | `saved`; `{problem_count} needs a look` |

Right-side words and tones: `to do` grey, `late` amber, `failed` red, `needs a look` amber, `saved` green.

**Tests:** the ten strings above from the fixture; order is the server's order; the bar's `aria-valuenow` is 43; `Open page` calls `onOpenPage(item)` once; one file reads "1 file last month"; no last month reads only the kind; an empty list shows the approved empty text; a scan of `panel/*.tsx` finds no sample word (Review Focus 3).

**Test ids:** `amc-panel`, `amc-panel-progress`, `amc-next`, `amc-next-open`, `amc-next-notout`, `amc-house-row`.

## Packet U2: Collecting many files

**Mockup:** `a2c-4` (side panel) and `adm-1` (Admin, Collect tab, panel part only). **Fixture:** `intake_collecting_hsbc.json`.

**Produces:** `FileChecklist({ files, uploads, missing })`; `CollectView({ intake, uploads, onCheck, onClosed })`; `StartCollecting({ intake, uploads, folderState, onStart, onOpenPage, onCheck, onStop })`.

**Copy**

| Mockup text | Built as |
|---|---|
| HSBC · holdings / One file per scheme | `{short_name} · {kind}` / `One file per scheme` |
| 31 of 44 files / list from last month | `{received} of {expected} files` / same |
| 31 Dec 2026 — received | date found, `received` |
| same file sent twice, counted once | same, for a duplicate |
| sending… 62% | `sending…`, `{pct}%` |
| missing | same, amber |
| + 11 more missing · 27 more received | counts of rows not shown; a zero part is left out |
| Keep downloading. The check starts when the list is complete, or press "Check what I have". | same |
| Check what I have, A fund was closed | same |
| Admin: December 2026 · 44 files last month; tabs Collect, Drop files | `{Month YYYY} · {n} files last month` |
| Collecting · 31 of 44 files / Downloads/Unifolio | same pattern |
| HSBC's page is open in the next tab. Keep this tab open. | `{short_name}'s page …` |
| Open HSBC's page, Check what I have, Stop | same pattern |

**Behaviour the mockup cannot show:** six rows are visible: the newest received first, then the one being sent, then missing ones; pressing the "+ 11 more…" line opens the whole list. "A fund was closed" turns the missing rows into checkboxes with `Done`. Before collecting starts, the Admin tab shows only `Start collecting` and the hint.

**Tests:** counts from the fixture; six rows and the summary line; the whole list opens and closes by keyboard; a closed fund lowers the expected count; at 360 px the longest name wraps and its status stays visible (Review Focus 1); `Stop` keeps received files.

**Test ids:** `amc-files`, `amc-file-row`, `amc-files-more`, `amc-collect-check`, `amc-collect-closed`, `amc-collect-start`, `amc-collect-stop`.

## Packet U3: Check, every sheet, saved

**Mockups:** `a2c-3`, `adm-3`, `a2c-6`. **Fixtures:** `intake_ready_edelweiss.json`, `intake_needs_look_hsbc.json`, `history.json`.

**Produces:** `CheckResultView({ intake, source: Source, autoSaveOn, onSave, onCancel, onSeeSheets })`; `SheetsTable({ sheets, onBack })`; `SavedView({ saved, next, onNext, onHistory, onClearFolder })`.

**Copy**

| Mockup text | Built as |
|---|---|
| Monthly_Portfolio_December_2026.xlsx · 1.8 MB | file name and size; for several files `{n} files · checked just now` |
| Downloaded from Edelweiss's own site / Address matches the list for this house | side panel only |
| Read from Downloads/Unifolio / The file you saved. No second request to the site. | side panel and Admin Collect; not for dropped files |
| Received by our server / First time seen | same |
| Date inside the file / 31 December 2026, the month we need | `{date}, the month we need`; many files `{date} in all {n}` |
| Schemes matched / 300 · last month 300 | `{matched} · last month {last}` |
| Weights add up / All schemes total 90 to 101% | when there are no failures |
| Weights do not add up / HSBC Global Fund of Funds totals 88.4%; the file says 100.0% | `{scheme} totals {our}%; the file says {file}%` |
| Sheets that did not match / None | `None`, or the count and names |
| All green / In the first month you press Save. After that a house like this saves by itself. | same |
| One fund needs a look / It keeps last month's holdings if you save the others. | `{n} funds need a look` from 2 |
| Save 300 schemes, Save the others, See every sheet, Cancel | `Save {matched} schemes`; factsheet `Save {matched} funds` |
| Saved / Members see the new month after the morning run | same |
| 10:44 · 300 schemes; 10:36 · 44 files · 228 schemes; 118 funds; 2 waiting | time, files if more than one, count |
| Saved the wrong thing? Open History in the Admin page and press Remove. | same |
| Next: Bandhan, Open History, Clear this month's folder | `Next: {short_name}` |

**Behaviour:** `See every sheet` opens a plain table in the panel (File, Sheet, Scheme, Holdings, Total) with `Back`. `Save` is disabled while waiting and after the first press.

**Tests:** both fixtures give the exact lines; dropped files show no site line and no folder line; one or two failures use singular or plural; date taken from the file name shows the approved sentence; saving twice sends one request; `Clear this month's folder` asks once first.

**Test ids:** `amc-check`, `amc-check-line`, `amc-save`, `amc-sheets`, `amc-saved-row`, `amc-next-house`, `amc-clear-folder`.

## Packet U4: Problems and the states without a drawing

**Mockup:** `a2c-5`. **Fixtures:** `intake_problems_jm.json`, `intake_error.json`.

**Produces:** `FileProblem({ file | note, period })`, one line per case; `PanelNotice({ kind: "offline" | "key" | "folder" | "waiting" | "checking" | "stopped", onAction })`; `PanelSettings({ environment, folderName, onEnvironment, onFolder, onDisconnect })`, extension only, opened by pressing the badge in the header.

**Copy from the mockup** (names and dates from data): title line `What the Collector stopped, so nothing wrong is saved`; `Another month` / `{name} says {date}. We need {date}.`; `Same file again` / `{name} is identical to the file above. Skipped.`; `Not from JM's site` / `{name} came from another website. Not read, not sent.`; `No holdings table` / `{name} looks like a notice.`; `New layout we cannot read yet` / `{name} is kept on our server and we are alerted. No need to download it again.`; `What to do` / `Open the page again and choose {Month YYYY} in the month list.`; buttons `Open page again`, `Save the {n} good files`.

**States without a drawing.** They use the same frame, the tinted note box of `a2c-5` and the same buttons; no new layout. Their words are in "Approved wording".

**Tests:** each `FileResult` and each `LocalNote` gives its line and tone; `wrong_house` names both houses; "Save the 15 good files" is hidden when no file is good; every notice has exactly one main button; reopening after a lost connection shows the server's state, not the old one (Review Focus 4).

**Test ids:** `amc-problem`, `amc-problem-todo`, `amc-save-good`, `amc-notice`, `amc-notice-action`, `amc-settings`.

## Packets U5a and U5b: The Admin page

**U5a (wave 2)** builds `MonthTable`, `IntakeHistory` and `RemoveDialog` with their rows of the copy table, against fixtures. **U5b (wave 4)** builds `PipelinesPage`, `HousePanel` and `DropZone` around them and U1 to U4 and U6, and switches the page on. Behaviour and tests below belong to the packet that owns the part.

**Mockups:** `adm-1` and `adm-2` (whole page), `adm-3` (frame), `adm-4`. **Fixtures:** `due_list.json`, `intake_collecting_hsbc.json`, `history.json`.

**Produces:** `PipelinesPage({ api, me })` at `/admin/pipelines`, with tab and house in the address (`?tab=history`, `?house=HSBC%20Mutual%20Fund&kind=holdings`); `MonthTable({ due, selected, onSelect })`; `HousePanel({ item, period, api, onClose })`; `DropZone({ onFiles, disabled })`; `IntakeHistory({ rows, onOpen, onRemove })`; `RemoveDialog({ intake, onConfirm, onCancel })`.

**Copy**

| Mockup text | Built as |
|---|---|
| Tabs This month, History, Collector | same |
| December 2026 files (month choice, 300 px) | last 12 month ends |
| Data pipelines / 9 of 21 done for December 2026. Click a house to load its files. | `{done} of {total} done for {Month YYYY}. …` |
| Fund house, What, Files last month, Newest, Status | same |
| automatic (in the files column) | for automatic houses |
| Saved, Due, Late, Automatic run failed, 1 needs a look | by status |
| Automatic houses appear only when they are late or failed. | same |
| Panel header Load files, badge December 2026 | `Load files`, `{Month YYYY}` |
| 1 · GET THE FILES / Choose the monthly portfolios for 31 December. | `hint.pick` for the second line |
| 2 · DROP THEM HERE / Drop files or a ZIP / xlsx, xls, zip or pdf · up to 60 MB each · or choose files | same; "choose files" is a button |
| 3 · CHECK / Starts when the files are in. Nothing is saved before you press Save. | same |
| History / Every file from every route, who sent it and what it saved. | same |
| Time, House, Files, Came through, Result | same |
| Collector · Chrome, Collector · Admin, Dropped | from `source` |
| Saved · 300 schemes, 2 files waiting, Removed: wrong month | from status, count, reason |
| Remove, Open | Remove only for saved rows |
| Remove this month? / Edelweiss · holdings · 31 December 2026 | from the row |
| Members see the November holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again. | month before the period |
| Reason, Cancel, Remove | same; a one-line input as drawn, not the live `ReasonField`, which adds words |

**Behaviour:** the table has 430 px free at its right only while a panel is open; without one it uses the full width. The chosen row has the light green background. For a factsheet the remove text says "managers and ratios". The history time shows the date as well when it is not today.

**Tests:** the row, tab and month live in the address and survive a reload; Back closes the panel; the table is a real table with buttons in the first cell; more than one file, a ZIP and a 61 MB file (refused with the approved words) in the drop zone; Remove needs a reason, sends one request on a double click, and refreshes the list (Review Focus 5); a person without `pipelines.run` does not see the page, and one with it sees Data pipelines in the menu.

**Switching on (U5b only):** remove `"pipelines"` from `UNBUILT_MODULES` in `lib/adminNav.ts`, replace the route in `AdminApp.tsx:97`, remove the now unused `UnbuiltModulePage`, update `lib/adminNav.test.ts`, delete the old files listed above. **Merged last**, after the back end (Task R3-5) is in the integration branch, so the page is never visible without a server.

**Test ids:** `amc-page`, `amc-tab-month`, `amc-tab-history`, `amc-tab-collector`, `amc-month`, `amc-table-row`, `amc-house-panel`, `amc-tab-collect`, `amc-tab-drop`, `amc-drop`, `amc-history-row`, `amc-remove`, `amc-remove-confirm`.

## Packet U6: The Collector tab

**Mockup:** `a2c-1`. **Fixture:** `collectors.json`.

**Produces:** `CollectorDevices({ api, me })`; `connectCollector(extensionId: string, payload: { base: string; key: string; name: string }): Promise<"connected" | "not_installed">`, using `chrome.runtime.sendMessage`.

**Copy**

| Mockup text | Built as |
|---|---|
| Collector / The Chrome extension that sends the files you download. It never reads anything else. | same |
| This browser / The Collector is installed. It is not connected yet. / Connect this browser | same |
| What connecting does. Gives this browser its own key. The key can read the due list and send files. It cannot see users, portfolios or other Admin pages. It ends after 90 days, or when you revoke it here. | same |
| Browser, Connected, Last used, Files this month | same |
| Work laptop · Unifolio data profile / 5 Feb / Today 10:42 / 62 files / Revoke | from the row |
| –, Revoked 1 Feb | never used; revoked |

**Tests:** the four states of "This browser" (not installed, installed, connected, connected key expired); the key is never rendered, stored or logged by the page; Revoke asks once.

**Test ids:** `amc-connect`, `amc-connect-state`, `amc-device-row`, `amc-revoke`.

---

## Approved wording (states without a mockup)

**All approved by the owner on 22 Dec 2026, as written.** None of these are in a mockup. The words go into the deltas; anything new needs a new yes.

| Where | Proposed words |
|---|---|
| List, nothing due | Everything is in for {Month YYYY}. |
| Right-side word for a late house | late |
| File too big | {name} is larger than 60 MB. |
| Wrong type | {name} is not an xlsx, xls, zip or pdf file. |
| Another house's file | This is {other house}'s file. You are loading {house}. |
| Date only in the file name | No date inside the file. Taken from its name: {date}. |
| Unknown address | Is this from {house}? · Yes · No |
| Sending failed | {name} was not sent. · Try again |
| Server not reachable | Our server cannot be reached. Your files stay in the folder. · Send waiting files |
| Key expired or revoked | This browser is no longer connected. · Connect again |
| Folder not chosen | Choose the folder Downloads/Unifolio. · Choose folder |
| Folder permission asked again | Chrome needs your permission for the folder again. · Allow |
| Another check is running | Waiting for another check to finish. |
| Check running | Checking {n} files… |
| Check stopped | The check stopped. · Check again |
| Clear folder, question | Delete the {n} sent files from this month's folder? · Delete · Cancel |
| Sheet table headings | File, Sheet, Scheme, Holdings, Total |
| Bandhan tip | Choose the tab "Monthly and Half Yearly" first. |
| Remove, factsheet | Members see the {previous month} managers and ratios of these funds again after the next morning run. Benchmark names stay. |
| Collector not installed | The Collector is not installed in this browser. |
| Collector connected | This browser is connected until {d Mon YYYY}. |
| Revoke, question | Disconnect {name}? · Revoke · Cancel |
| Panel settings | Staging, Production · Folder · Disconnect this browser |

## Done means

- [ ] All ten mockups pass the fidelity check, light and dark, and the panel at 440 and 360 px.
- [ ] `wave-fe-check.sh amc-int test`, `types`, `lint` and `build` pass, and the extension builds from the same panel files.
- [ ] A screen reader reads the check result in order, and the whole flow works by keyboard.
- [ ] The owner has seen the ten built screens next to the ten mockups in one contact sheet and said yes, before the merge to `leapswitch-redesign`.
