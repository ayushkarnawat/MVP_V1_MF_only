```json
{"title": "The Admin page, put together", "states": ["adm-1", "adm-2", "adm-3"], "folder": "C:\\Users\\Dell\\ag-amc-1", "branch": "ag/amc-u5b", "base": "batch/amc-r3-red"}
```
**Task:** build the frame of the Data pipelines page and the panel at its right. Almost everything inside exists already: put it together, do not build it again. Everything comes in as props; you fetch nothing and read no address. Claude writes the data side.

**Files you may create,** all in `frontend/src/admin/features/pipelines/`: `PipelinesView.tsx`, `HousePanel.tsx`, `DropZone.tsx`, `pipelinesView.css`, `panel/copy/U5b.ts`. **Change nothing else,** also not the old `PipelinesPage.tsx`, `IntakePage.tsx`, `DueList.tsx`, `DryRunPanel.tsx`, `pipelinesPage.css` and `pipelinesCopy.ts`: they are old drafts, never copy from them.

**Reuse as they are:** `MonthTable`; `ui/Segmented`; in `panel/`: `PanelShell`, `PanelButton`, `PanelNotice`, `StartCollecting`, `FileChecklist`, `CheckResultView`, `SheetsTable`, `ProblemsView`, `SavedView`; types from `panel/types.ts`, `PanelState` and `PanelActions` from `panel/usePanelState.ts` (types only: never call the hook). `tools/collector/src/sidepanel.tsx` shows the same parts put together for the side panel: read it, it is the closest example.

## PipelinesView

`PipelinesView({ tab, onTab, month, months, onMonth, due, selected, onSelect, panel, children })`

| Prop | Type |
|---|---|
| `tab`, `onTab` | `PipelinesTab = "month" \| "history" \| "collector"` (export the type) |
| `month`, `months`, `onMonth` | the chosen month end `YYYY-MM-DD` or null while loading; the month ends to choose from; callback |
| `due`, `selected`, `onSelect` | `DueList \| null`, `DueItem \| null`, callback: passed to `MonthTable` |
| `panel` | `ReactNode`, the panel at the right, or null |
| `children` | what the tabs History and Collector show |

- Top row: `Segmented` with This month, History, Collector (`ariaLabel` `Data pipelines`), then the month choice, 300 × 40 px, 12 px apart, as drawn: calendar icon, the text in the middle, chevron. It is a real `select` laid over the drawing's look (`appearance: none`), with the options `{Month YYYY} files` in the order given and the accessible name `Month`. The live top bar of the Admin stays above this row; the drawing has no such second bar, so this row stands at the top of the content without a background or a line.
- Tab `month`: heading `Data pipelines`, under it `{done} of {total} done for {Month YYYY}. Click a house to load its files.`, 24 px below it the table. While `due` is null: heading only, no table and no second line.
- Tab `history`: heading `History`, then `children`. Tab `collector`: only `children` (it has its own heading).
- `panel` shows on the tab `month` only. It is fixed at the right edge, 440 px wide, full height, above the top bar (`z-index: 41`), with the drawing's left line and shadow. While it shows, the table keeps 430 px free at its right as drawn. Below 1100 px window width the table keeps its full width and the panel lies over it; at 440 px and less the panel is as wide as the window. Nothing scrolls sideways at 360 px except the table inside its own card.

## HousePanel

`HousePanel({ item, period, state, actions, way, onWay, canCollect, next, onNext, onOpenPage, onHistory, onClose })`

| Prop | Type |
|---|---|
| `item`, `period` | `DueItem`, month end |
| `state`, `actions` | `PanelState`, `PanelActions` |
| `way`, `onWay` | `"collect" \| "drop"` |
| `canCollect` | false in a browser that cannot read a folder |
| `next`, `onNext` | the next house to do or null; `(item) => void` |
| `onOpenPage`, `onHistory`, `onClose` | callbacks without arguments |

The whole panel is an `aside` with the accessible name `Load files`. `PanelShell` with the title `Load files` and the month (`December 2026`) as badge. Escape anywhere in it calls `onClose`, except while a `dialog` is open. When it appears, the focus goes to the `aside` (`tabIndex={-1}`, no visible ring), so that Escape works at once.

**Notices** come first, under the header, each as `PanelNotice`, only when true, in this order:

| When | kind | onAction |
|---|---|---|
| `state.keyInvalid` | none: the Admin signs out by itself | – |
| `state.offline` | `offline` | `actions.sendWaiting()` |
| `way` is `collect`, the screen is `collect`, `canCollect` and `folderState` is `none` | `folder` | `actions.chooseFolder()` |
| the same with `ask` | `folder_again` | `actions.chooseFolder()` |
| `state.busyElsewhere` | none: a `div.amc-sec` with `role="status"` and the text `Another tab is collecting already.` | – |
| `intake.error` is `check_stopped` | `stopped` | `actions.checkNow()` |
| `intake.waiting` | `waiting` | – (pass an empty function) |
| `intake.status` is `checking` and not `waiting` | `checking`, `fileCount` = number of files | – |

**By `state.screen`:**

- `check`: `CheckResultView` (`autoSaveOn` = `state.due?.auto_save ?? false`, save → `saveNow`, cancel → `cancel`). "See every sheet" swaps it for `SheetsTable`; its Back swaps back.
- `problems`: `ProblemsView` (`onSaveGood` → `saveNow`, `onRetry` → `retry(name)`).
- `saved`: `SavedView` (`saved` = `state.savedThisSession`, `folderFiles`, clear → `clearFolder`).
- `collect` and `list`: the head `{short_name} · {kind}` with `{Month YYYY} · {n} files last month` under it (`1 file last month`; without files last month only `{Month YYYY}`); the two buttons `Collect` and `Drop files` (`PanelButton`, the chosen one `primary`, `aria-pressed` is not possible there, so put them in a `div` with `role="group"` and the name `How to load`, and mark the chosen one with a visually hidden word `chosen`); then the chosen way. `Collect` is disabled when `canCollect` is false. No head and no such buttons on the other three screens: those views have their own head, as `adm-3` shows.

**Way `collect`:** while `state.collecting` and there is an intake: `StartCollecting` with the intake. Otherwise `StartCollecting` with `intake={null}`, and, when the intake already has files, `FileChecklist` with `rows={5}` under it with the button `Check what I have`. `onStart` → `actions.start(item)`.

**Way `drop`** (`adm-2`), three sections:

1. `1 · GET THE FILES`, `Choose {hint.pick}` with the first letter of the hint in lower case when its second letter is lower case too (`Choose the monthly portfolios for 31 December, one per fund.`), then `hint.avoid` when there is one, then the main button `Open {short_name}'s page`.
2. `2 · DROP THEM HERE` and the `DropZone`; files go to `actions.dropFiles(files)`.
3. `3 · CHECK`. No file sent and none being sent: `Starts when the files are in. Nothing is saved before you press Save.` Otherwise `FileChecklist` with `rows={5}` and the main button `Check what I have`, disabled while `state.uploads` is not empty, while no file is received and while the status is `checking`.

Files that could not be sent or were refused in this way (`state.notes` of the kinds `too_large`, `wrong_type`, `send_failed`) show under section 2, one line each: look at `noteProblemCopy` in `panel/copy/U4.ts` and use its title and text; `send_failed` also gets the button `Try again` → `actions.retry(name)`.

## DropZone

`DropZone({ onFiles, disabled })`: the dashed box of `adm-2`. `Drop files or a ZIP`, under it `xlsx, xls, zip or pdf · up to 60 MB each · or ` and the real button `choose files`, which opens a hidden `input type="file" multiple accept=".xlsx,.xls,.zip,.pdf"`. Dropped or chosen files are all passed on, also wrong ones: the sending part refuses them with the approved words. The input is emptied after each choice, so that the same file can be chosen again. An empty drop does nothing. While files hang over the box its line is `--shell-accent`. Prevent the browser from opening a file that lands beside the box, but only inside the panel. `disabled` greys it and ignores drops.

**Rules**
- All strings live in `panel/copy/U5b.ts` as functions of data. No sample word in any component file. Strings that exist in `copy/U1.ts` to `U4.ts` are imported from there, not written again. Never add wording, buttons or tooltips beyond this packet.
- `panel/` files import nothing from outside `panel/`; your three components may import from `panel/` and `ui/`.
- Real `button`, `select`, `input`, `aside`; a visible focus ring on every control; a state is always said in words. A long house name wraps.
- **Font:** inherited; headings use `var(--font-display)`. Load no font. No new dependency. No git commands.

**Known and right:** the drawing's `9 of 21` and the table rows are sample data. The visible file rows differ by one from the drawing (see U2). In `adm-3` the text `Save the others` comes from `CheckResultView`.

**Test ids:** `amc-page`, `amc-month`, `amc-house-panel` (the `aside`), `amc-way-collect`, `amc-way-drop`, `amc-drop`, `amc-drop-input`, `amc-drop-choose`, `amc-drop-check`, `amc-open-page`.

**Tests:** already written and failing: `frontend/src/admin/features/pipelines/U5b.test.tsx`. Never edit them.

**Report, at most 10 lines:** files created · what you could not check · anything in the mockup you could not match, with the element and both values · any contradiction found.
