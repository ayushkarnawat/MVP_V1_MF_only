# Handoff c2-run9: Join the Admin page: data, address, Collector, and switch it on

**Worker:** Codex. **This task is front end, by exception.** **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c2`. **Branch:** `batch/amc-r3-c2c` (new; all finished screens and the extension are in it).
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**No task text elsewhere:** this handoff is complete. Do not read the plan or the artifact.
**You cannot install or run anything here:** write code and tests, read them against each other once more, and list the commands for Claude. That is not a block. Skip "show they fail". Add no package.

**Finished screens: use them, never change them or their css and copy files:** in `frontend/src/admin/features/pipelines/`: `PipelinesView`, `HousePanel`, `DropZone`, `MonthTable`, `IntakeHistory`, `RemoveDialog`, `CollectorDevices`, and everything in `panel/`. If one of them makes a point below impossible, stop that point and report it.
**You may create or change:** `pageApi.ts`, `PipelinesPage.tsx` (the old file is a draft: write it new), `connectCollector.ts`, their tests; `AdminApp.tsx`, `lib/adminNav.ts` and the tests that name the unbuilt module; in `tools/collector/src/`: `connect.ts`, `background.ts`, `sidepanel.tsx`, `collector.test.ts`, `chrome.d.ts`.
**Delete** (old drafts, nothing else imports them; check once more): `IntakePage.tsx`, `IntakePage.test.tsx`, `DryRunPanel.tsx`, `DueList.tsx`, `pipelinesApi.ts`, `pipelinesCopy.ts`, `pipelinesPage.css`, `fixtures.ts` (the one beside them, **not** `panel/fixtures/`), and the old content of `PipelinesPage.test.tsx`.

**1. `pageApi.ts`** with `adminFetch` (it adds `/admin/api`): `history(period): Promise<Intake[]>` GET `/pipelines/intakes?period=`; `remove(id, reason): Promise<Intake>` POST `/pipelines/intakes/{id}/remove` with `{reason}`; `devices(): Promise<CollectorDevice[]>` GET `/pipelines/collectors`; `connect(name): Promise<{device: CollectorDevice; key: string}>` POST `/pipelines/collectors` with `{name}`; `revoke(id): Promise<void>` DELETE `/pipelines/collectors/{id}` (204).

**2. `PipelinesPage.tsx`** (export `PipelinesPage`, no props) puts it together.
- **Address is the state:** `?tab=history|collector` (none = month), `?month=YYYY-MM-DD`, `?house=<amc_name>&kind=holdings|factsheet`. A reload and the back button give the same view. Unknown or impossible values are ignored, never sent to the server.
- **Panel logic:** `usePanelState(monthApi, folder, {source, subfolder: () => ""})`. `folder = folderAccess()` once. `source` is `admin_collect` or `admin_drop` by the chosen way. `monthApi` is `adminPanelApi()` with `due` replaced: `due: p => base.due(month ?? p)`; memoise per month, because a new object restarts the hook.
- **Months:** the last 12 month ends up to the newest finished month in India time, newest first; the server's `due.period` is the default, so `month` stays out of the address until someone chooses.
- **Choosing a house** writes the address; an effect on house, kind and month calls `openHouse(item)` once, when `due` holds that item. Choosing the open row again, Escape and Close remove `house` and `kind` and call `back()`. When the hook itself returns to `list` (after cancel), the address follows. Changing the month closes the panel.
- **Way:** `collect`, or `drop` when `folder` is null; kept per page visit. Not switchable while `collecting`: call `stop()` first.
- **Collect:** `onOpenPage` opens `item.page_url` in a new tab with `noopener`, https only. The browser blocks a tab that is opened after waiting, so it opens inside the click.
- **Next:** first item that is `due`, `late` or `auto_failed`, not the open one.
- **History:** loads when the tab opens and after each save or removal. `onOpen` goes to that house in the tab month, with that row's month. `onRemove` opens `RemoveDialog`; after success reload history and the due list. A failed removal keeps the dialog open and shows the error the way other Admin pages show one (look at `features/quality`).
- **Without the permission `pipelines.run`** the page shows what other Admin pages show in that case; look at how they do it.
- **Loading and errors** of the due list, history and devices: reuse the Admin's existing states. **Write no new sentence.** If you need one, stop that point and report the case.

**3. Collector tab.** `connectCollector.ts` gets `COLLECTOR_ID = "dfdemhcacobmhonmobdhhbjageibgfkd"` and `collectorStatus(id): Promise<{installed: boolean; deviceId: string | null}>`, with a 1 second limit. Payload gets `id` (the device id). In the extension: a message `{ask: "status", base}` from exactly the built address answers `{ok: true, id: <stored device id or null>}`; the same origin and base checks as `connect`; **the key is never in an answer.** `connection` stores `id` too.
- Browser state: not installed → `not_installed`; installed without id, or an id the list does not have or shows as revoked → `installed`; id in the list and expired → `expired` with its `expires_at`; else `connected` with `expires_at`.
- Connect: `connect(name)`, then `connectCollector` with `base = location.origin`. If the extension does not confirm, `revoke` the new device at once, so no unused key stays valid. The key lives in that one function only: never in state, storage, address, log or error. Name: `{admin's name} · Chrome on {Windows|macOS|Linux|this computer}`, at most 200 characters; the admin's name comes from where `AdminShell` takes it.
- A second click while connecting does nothing.

**4. Side panel** (`sidepanel.tsx`): show `PanelNotice` `stopped` (action `checkNow`), `waiting` and `checking` (with `fileCount`) by the same rules as `HousePanel.tsx`; show the busy line of `HousePanel` too. When a new house is opened, the sheet list closes (it does already: keep it).

**5. Switch on:** remove `"pipelines"` from `UNBUILT_MODULES`; route `pipelines` shows `PipelinesPage`; remove `UnbuiltModulePage` when nothing uses it; update the tests that expected the placeholder and list each changed expectation.

**Tests:** address in and out for each case above; month change makes exactly one due request; an open house is opened once, not at every poll; Escape clears the address; connect success, refusal (device revoked) and no extension; the key appears nowhere in the DOM, address, storage or console; remove success and failure; status from a look-alike origin is refused; unknown `house` in the address opens nothing.
**For Claude to run:** `npx vitest run src/admin`, `npx tsc -b`, `npx oxlint src/admin`; in `tools/collector`: `npm test` and the staging build.
**Report:** at most 10 lines inside ONE fenced code block, nothing before or after.
**Most important to get right:** polling and re-renders never open a house twice or start a second upload, and the key is never visible.
