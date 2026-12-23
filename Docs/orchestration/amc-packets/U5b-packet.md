# Packet U5b: The Admin page, put together

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-1`. **Branch:** `ag/amc-u5b`. **Base:** `batch/amc-r3-red`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/adm-1.png` and `adm-1.dark.png`
- `Docs/orchestration/amc-mockups/adm-2.png` and `adm-2.dark.png`
- `Docs/orchestration/amc-mockups/adm-3.png` and `adm-3.dark.png`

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

## House rules, checked by the Admin's own guard tests

- Every `<button` tag carries `data-clickable=""` and `data-effect="<verb-noun>"` (for example `open-house`), written **before** `onClick`: the guard reads only up to the first `>`, and an arrow function contains one.
- Colours only as `var(--ui-*)`, `var(--shell-*)`, `var(--pos*)`, `var(--neg*)`, `var(--warn*)`, `var(--info-*)`, or a `color-mix` of these. No hex, `rgb()`, `rgba()` or `hsl()` anywhere, comments included. Shadows are `var(--shadow-sm)` and `var(--shadow-md)`.
- No `any`, `console`, `Intl.`, `parseFloat` or `toFixed`. For dates use `toLocaleDateString` and `toLocaleTimeString` with `timeZone: "Asia/Kolkata"`; a plain date such as `2026-12-31` is read and shown in UTC.
- Class names start with `amc-`. Never `ad-`, `ads-` or `ad_`: ad blockers hide them.
- Nothing is imported from another feature's folder. Sample data is imported by tests only.
- A table's own `td` colour beats a single class: write a muted cell as `.amc-x-table td.amc-muted`, and check every grey text in the element table this way.
- `index.css` hides the border of every focused input inside a `div`. An input of yours sets its focus border and shadow with `!important`.
- The panel's parts already exist in `panel/`: `PanelShell`, `PanelButton`, `ResultLine`, `panel.css` (`amc-sec`, `amc-hint`, `amc-mu2`, `amc-er`, `amc-next-actions`, the tone classes). Reuse them; never copy or edit them.

**Your report goes into ONE fenced code block** (three backticks), so that it can be copied with one click. Nothing before or after the block.

**How to work:** use the file tools only. Run no shell command and no git command; this machine blocks them and a blocked command stops the task. Claude runs the tests, types, lint and the comparison with the pictures. Read the test file first: it is the contract, and if it disagrees with this packet, follow the test and say so in the report. Do not stop for a small doubt: build everything else and list the doubt.

## Colours

Only live tokens, never a hex value. The drawing's rules below already use them.

| Token | Light | Dark |
|---|---|---|
| `--ui-page` | rgb(252, 252, 252) | rgb(17, 17, 17) |
| `--ui-card` | rgb(245, 245, 245) | rgb(26, 26, 26) |
| `--ui-elevated` | rgb(255, 255, 255) | rgb(33, 33, 33) |
| `--ui-divider` | rgb(236, 236, 236) | rgb(46, 46, 46) |
| `--ui-text` | rgb(17, 17, 17) | rgb(252, 252, 252) |
| `--shell-text-body` | rgb(75, 75, 75) | rgb(163, 163, 163) |
| `--ui-text-muted` | rgb(113, 113, 113) | rgb(163, 163, 163) |
| `--ui-disabled-border` | rgb(223, 223, 223) | rgb(46, 46, 46) |
| `--ui-disabled-text` | rgb(196, 196, 196) | rgb(90, 90, 90) |
| `--pos` | rgb(34, 197, 94) | rgb(34, 197, 94) |
| `--pos-text` | rgb(21, 128, 61) | rgb(52, 211, 153) |
| `--pos-bg` | rgb(234, 251, 240) | rgba(34, 197, 94, 0.14) |
| `--warn-text` | rgb(180, 83, 9) | rgb(251, 191, 36) |
| `--warn-bg` | rgb(254, 243, 226) | rgba(251, 191, 36, 0.14) |
| `--warn-border` | rgb(252, 224, 176) | rgba(251, 191, 36, 0.3) |
| `--neg-text` | rgb(193, 39, 45) | rgb(248, 113, 113) |
| `--neg-bg` | rgb(253, 236, 236) | rgba(248, 113, 113, 0.16) |
| `--info-text` | rgb(55, 48, 163) | rgb(129, 140, 248) |
| `--info-bg` | rgb(238, 237, 252) | rgba(129, 140, 248, 0.14) |
| `--info-border` | rgb(210, 207, 246) | rgba(129, 140, 248, 0.3) |
| `--ui-border-hover` | rgb(184, 184, 184) | rgb(74, 74, 74) |

## The drawing's style rules, in live tokens

```css
.app *{box-sizing:border-box}
.app svg{flex:none}
.app .sb{width:224px;flex:none;background:var(--ui-card);border-right:1px solid var(--ui-divider);padding:16px 12px;display:flex;flex-direction:column}
.app .logo{display:flex;align-items:center;gap:9px;padding:2px 10px;margin-bottom:16px;font-family:'DM Sans',sans-serif;font-weight:700;font-size:19px;letter-spacing:-.01em}
.app .logo b{width:28px;height:28px;border-radius:8px;background:var(--pos);display:inline-grid;place-items:center;color:var(--ui-on-green);font-size:15px}
.app .ni{position:relative;display:flex;align-items:center;gap:10px;min-height:40px;padding:8px 10px;font-size:14px;font-weight:500;color:var(--ui-text-muted);border-radius:8px}
.app .ni.on{color:var(--ui-text);font-weight:600;border-radius:0}
.app .ni.on:after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;background:var(--pos)}
.app .sbf{margin-top:auto;border-top:1px solid var(--ui-divider);padding-top:12px}
.app .mc{flex:1;min-width:0;display:flex;flex-direction:column}
.app .tb{display:flex;align-items:center;gap:12px;background:var(--ui-card);border-bottom:1px solid var(--ui-divider);padding:20px 24px}
.app .ob{display:inline-flex;align-items:center;gap:7px;height:40px;padding:0 14px;border:1px solid var(--ui-disabled-border);border-radius:12px;background:var(--ui-card);font-weight:600;font-size:14px;color:var(--ui-text);white-space:nowrap}
.app .sel{width:192px;justify-content:space-between;font-weight:500}
.app .pg{padding:24px;position:relative;flex:1}
.app .ph{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;margin-bottom:24px}
.app h1{font-family:'DM Sans',sans-serif;font-size:24px;font-weight:600;margin:0;line-height:1.25;color:var(--ui-text)}
.app .sub{margin-top:8px;font-size:14px;color:var(--shell-text-body)}
.app .cd{background:var(--ui-elevated);border:1px solid var(--ui-divider);border-radius:14px;padding:20px;box-shadow:var(--shadow-sm);min-width:0}
.app .mu{color:var(--ui-text-muted)}
.app .sm{font-size:12.5px}
.app .b6{font-weight:600}
.app .chip{display:inline-flex;align-items:center;gap:4px;border-radius:99px;padding:2px 10px;font-size:12px;font-weight:600;white-space:nowrap}
.app .k-w{background:var(--warn-bg);color:var(--warn-text)}
.app .seg{display:inline-flex;border:1px solid var(--ui-divider);border-radius:10px;padding:3px;background:var(--ui-card);gap:2px}
.app .seg>span{padding:5px 12px;border-radius:8px;font-size:13px;font-weight:500;color:var(--ui-text-muted)}
.app .seg>span.on{background:var(--ui-elevated);color:var(--ui-text);font-weight:600;box-shadow:var(--shadow-sm)}
.app table{width:100%;border-collapse:collapse;font-size:13px}
.app th{text-align:left;font-size:11px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--ui-text-muted);padding:8px 10px;border-bottom:1px solid var(--ui-divider);white-space:nowrap}
.app td{padding:11px 10px;border-bottom:1px solid var(--ui-divider);font-variant-numeric:tabular-nums;vertical-align:middle}
.app td,.app td b,.app b,.app strong{color:inherit}
.app td{color:var(--ui-text)}
.app tr:last-child td{border-bottom:0}
.app .r{text-align:right}
.app .hint{font-size:12px;margin-top:5px;color:var(--ui-text-muted)}
.app .oc{display:inline-flex;align-items:center;gap:5px;border-radius:99px;padding:2px 9px;font-size:11.5px;font-weight:700;white-space:nowrap;letter-spacing:.01em}
.app .oc:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.app .o-ok{background:var(--pos-bg);color:var(--pos-text)}
.app .o-w{background:var(--warn-bg);color:var(--warn-text)}
.app .o-n{background:var(--neg-bg);color:var(--neg-text)}
.app .sbo .ni{font-size:13.5px}
.spn .eh b{width:22px;height:22px;border-radius:6px;background:var(--pos);color:var(--ui-on-green);display:inline-grid;place-items:center;font-size:12px}
.spn .sec{padding:14px 16px;border-bottom:1px solid var(--ui-divider)}
.spn .hint{margin-top:10px;border:1px solid color-mix(in srgb, var(--pos) 18%, var(--ui-elevated));background:color-mix(in srgb, var(--pos) 6%, var(--ui-elevated));border-radius:10px;padding:10px 12px;font-size:12.5px;line-height:1.5}
.spn .prog{height:6px;border-radius:99px;background:var(--ui-divider);margin-top:10px;overflow:hidden}
.spn .prog i{display:block;height:100%;background:var(--pos)}
.spn .er{display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid var(--ui-divider)}
.spn .ck{display:flex;gap:10px;align-items:flex-start;padding:7px 0}
.mu2{color:var(--ui-text-muted);font-size:12px;line-height:1.45}
.pb{display:inline-block;padding:6px 12px;border:1px solid var(--ui-disabled-border);border-radius:9px;font-weight:700;font-size:12.5px;background:var(--ui-elevated);color:var(--ui-text)}
.pb.p{background:var(--pos);border-color:var(--pos);color:var(--ui-on-green)}
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup adm-1: every element, measured

Pixels from the left and top of the page. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.mc |  | 224 | 0 | 1216 | 900 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| header.tb |  | 224 | 0 | 1216 | 81 | 14px/400 | 20.3px | --ui-text | --ui-card | – | 0px | 20px 24px | 12px |
| div.seg |  | 248 | 22 | 246 | 37 | 14px/400 | 20.3px | --ui-text | --ui-card | 1px solid --ui-divider | 10px | 3px | 2px |
| span.on | This month | 252 | 26 | 90 | 29 | 13px/600 | 18.85px | --ui-text | --ui-elevated | – | 8px | 5px 12px | normal |
| span | History | 344 | 26 | 67 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span | Collector | 413 | 26 | 77 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.ob.sel | December 2026 files | 506 | 20 | 300 | 40 | 14px/500 | 20.3px | --ui-text | --ui-card | 1px solid --ui-disabled-border | 12px | 0px 14px | 7px |
| svg |  | 521 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| svg |  | 775 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.pg |  | 224 | 81 | 1216 | 819 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 24px | normal |
| div.ph |  | 248 | 105 | 1168 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 16px |
| div |  | 248 | 105 | 386 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| h1 | Data pipelines | 248 | 105 | 386 | 30 | 24px/600 | 30px | --ui-text | – | – | 0px | 0px | normal |
| div.sub | 9 of 21 done for December 2026. Click a house to load its files. | 248 | 143 | 386 | 20 | 14px/400 | 20.3px | --shell-text-body | – | – | 0px | 0px | normal |
| div |  | 248 | 187 | 1168 | 374 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px 430px 0px 0px | normal |
| div.cd |  | 248 | 187 | 738 | 344 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 0px | normal |
| table |  | 249 | 188 | 736 | 342 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| thead |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| th | Fund house | 249 | 188 | 182 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px 8px 20px | normal |
| th | What | 431 | 188 | 91 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th.r | Files last month | 522 | 188 | 162 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Newest | 684 | 188 | 93 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Status | 777 | 188 | 208 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| tbody |  | 249 | 221 | 736 | 310 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 221 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Edelweiss | 249 | 221 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 221 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 221 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 684 | 221 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 221 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 787 | 233 | 62 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 265 | 736 | 44 | 13px/400 | 18.85px | --ui-text | --pos-bg | – | 0px | 0px | normal |
| td.b6 | HSBC | 249 | 265 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 265 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 44 | 522 | 265 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 265 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 265 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 787 | 277 | 51 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 309 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Bandhan | 249 | 309 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 309 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 77 | 522 | 309 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 309 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 309 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 787 | 322 | 51 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 354 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Kotak | 249 | 354 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Factsheet | 431 | 354 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 354 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 354 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 354 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Late | 787 | 366 | 52 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 398 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | SBI | 249 | 398 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 398 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | automatic | 522 | 398 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 398 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 398 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Automatic run failed | 787 | 410 | 143 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 442 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | JM Financial | 249 | 442 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 442 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 17 | 522 | 442 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 442 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 442 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | 1 needs a look | 787 | 455 | 108 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 487 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Mahindra Manulife | 249 | 487 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 487 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 487 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 684 | 487 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 487 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 787 | 499 | 62 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| div.sm.mu | Automatic houses appear only when they are late or failed. | 248 | 544 | 738 | 18 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.spn |  | 1000 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Load files | 1001 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 1017 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | December 2026 | 1322 | 15 | 102 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1001 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | HSBC · holdings | 1017 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | December 2026 · 44 files last month | 1017 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 119 | 439 | 61 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 1017 | 133 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 6px |
| span.pb.p | Collect | 1017 | 133 | 66 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Drop files | 1089 | 133 | 83 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| div.sec |  | 1001 | 180 | 439 | 87 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 1017 | 194 | 407 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| b | Collecting · 31 of 44 files | 1017 | 194 | 151 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span.mu2 | Downloads/Unifolio | 1319 | 194 | 105 | 19 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.prog |  | 1017 | 223 | 407 | 6 | 13px/400 | 18.85px | --ui-text | --ui-divider | – | 99px | 0px | normal |
| i |  | 1017 | 223 | 285 | 6 | 13px/400 | 18.85px | --ui-text | --pos | – | 0px | 0px | normal |
| div.mu2 | HSBC's page is open in the next tab. Keep this tab open. | 1017 | 235 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 268 | 439 | 290 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 268 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 278 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Midcap Fund | 1017 | 278 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 1017 | 296 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 1377 | 287 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 325 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 335 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Small Cap Fund | 1017 | 335 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 1017 | 354 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 1377 | 344 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 382 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 392 | 373 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Liquid Fund | 1017 | 392 | 373 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | sending… | 1017 | 411 | 373 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | 62% | 1400 | 401 | 24 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 439 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 449 | 354 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Medium to Long Term Fund | 1017 | 449 | 354 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 1381 | 450 | 43 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 479 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 489 | 354 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Corporate Bond Fund | 1017 | 489 | 354 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 1381 | 490 | 43 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.mu2 | + 11 more missing · 28 more received | 1001 | 519 | 439 | 37 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 10px 16px | normal |
| div.sec |  | 1001 | 557 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | The monthly portfolios for 31 December, one per fund. | 1017 | 571 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| b | What to pick | 1030 | 583 | 75 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 1017 | 641 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Open HSBC's page | 1017 | 641 | 134 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Check what I have | 1159 | 641 | 132 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Stop | 1299 | 641 | 53 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup adm-1: markup, word for word

```html
<div class="app"><!-- live sidebar --><div class="mc"><header class="tb"><div class="seg"><span class="on">This month</span><span class="">History</span><span class="">Collector</span></div><span class="ob sel" style="width:300px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M3 10h18M8 3v4M16 3v4"></path></svg>December 2026 files<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></span></header><div class="pg"><div class="ph"><div><h1>Data pipelines</h1><div class="sub">9 of 21 done for December 2026. Click a house to load its files.</div></div></div><div style="padding-right:430px"><div class="cd" style="padding:0"><table><thead><tr><th style="padding-left:20px">Fund house</th><th>What</th><th class="r">Files last month</th><th>Newest</th><th>Status</th></tr></thead><tbody><tr><td style="padding-left:20px" class="b6">Edelweiss</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr><tr style="background:var(--pos-bg)"><td style="padding-left:20px" class="b6">HSBC</td><td class="sm">Holdings</td><td class="r">44</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Bandhan</td><td class="sm">Holdings</td><td class="r">77</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Kotak</td><td class="sm">Factsheet</td><td class="r">1</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Late</span></td></tr><tr><td style="padding-left:20px" class="b6">SBI</td><td class="sm">Holdings</td><td class="r">automatic</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Automatic run failed</span></td></tr><tr><td style="padding-left:20px" class="b6">JM Financial</td><td class="sm">Holdings</td><td class="r">17</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">1 needs a look</span></td></tr><tr><td style="padding-left:20px" class="b6">Mahindra Manulife</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr></tbody></table></div><div class="sm mu" style="margin-top:12px">Automatic houses appear only when they are late or failed.</div></div></div></div><div class="spn"><div class="eh"><b>U</b>Load files<span class="env">December 2026</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">December 2026 · 44 files last month</div></div><div class="sec"><div style="display:flex;gap:6px"><span class="pb p">Collect</span><span class="pb">Drop files</span></div></div><div class="sec"><div style="display:flex;justify-content:space-between"><b>Collecting · 31 of 44 files</b><span class="mu2">Downloads/Unifolio</span></div><div class="prog"><i style="width:70%"></i></div><div class="mu2" style="margin-top:6px">HSBC's page is open in the next tab. Keep this tab open.</div></div><div class="sec" style="padding:0"><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Midcap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Small Cap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Liquid Fund</div><div class="mu2">sending…</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">62%</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Medium to Long Term Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Corporate Bond Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="mu2" style="padding:10px 16px">+ 11 more missing · 28 more received</div></div><div class="sec"><div class="hint" style="margin-top:0"><b>What to pick</b><br>The monthly portfolios for 31 December, one per fund.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Open HSBC's page</span><span class="pb">Check what I have</span><span class="pb">Stop</span></div></div></div></div>
```

## Mockup adm-2: every element, measured

Pixels from the left and top of the page. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.mc |  | 224 | 0 | 1216 | 900 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| header.tb |  | 224 | 0 | 1216 | 81 | 14px/400 | 20.3px | --ui-text | --ui-card | – | 0px | 20px 24px | 12px |
| div.seg |  | 248 | 22 | 246 | 37 | 14px/400 | 20.3px | --ui-text | --ui-card | 1px solid --ui-divider | 10px | 3px | 2px |
| span.on | This month | 252 | 26 | 90 | 29 | 13px/600 | 18.85px | --ui-text | --ui-elevated | – | 8px | 5px 12px | normal |
| span | History | 344 | 26 | 67 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span | Collector | 413 | 26 | 77 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.ob.sel | December 2026 files | 506 | 20 | 300 | 40 | 14px/500 | 20.3px | --ui-text | --ui-card | 1px solid --ui-disabled-border | 12px | 0px 14px | 7px |
| svg |  | 521 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| svg |  | 775 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.pg |  | 224 | 81 | 1216 | 819 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 24px | normal |
| div.ph |  | 248 | 105 | 1168 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 16px |
| div |  | 248 | 105 | 386 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| h1 | Data pipelines | 248 | 105 | 386 | 30 | 24px/600 | 30px | --ui-text | – | – | 0px | 0px | normal |
| div.sub | 9 of 21 done for December 2026. Click a house to load its files. | 248 | 143 | 386 | 20 | 14px/400 | 20.3px | --shell-text-body | – | – | 0px | 0px | normal |
| div |  | 248 | 187 | 1168 | 374 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px 430px 0px 0px | normal |
| div.cd |  | 248 | 187 | 738 | 344 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 0px | normal |
| table |  | 249 | 188 | 736 | 342 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| thead |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| th | Fund house | 249 | 188 | 182 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px 8px 20px | normal |
| th | What | 431 | 188 | 91 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th.r | Files last month | 522 | 188 | 162 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Newest | 684 | 188 | 93 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Status | 777 | 188 | 208 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| tbody |  | 249 | 221 | 736 | 310 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 221 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Edelweiss | 249 | 221 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 221 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 221 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 684 | 221 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 221 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 787 | 233 | 62 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 265 | 736 | 44 | 13px/400 | 18.85px | --ui-text | --pos-bg | – | 0px | 0px | normal |
| td.b6 | HSBC | 249 | 265 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 265 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 44 | 522 | 265 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 265 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 265 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 787 | 277 | 51 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 309 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Bandhan | 249 | 309 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 309 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 77 | 522 | 309 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 309 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 309 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 787 | 322 | 51 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 354 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Kotak | 249 | 354 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Factsheet | 431 | 354 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 354 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 354 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 354 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Late | 787 | 366 | 52 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 398 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | SBI | 249 | 398 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 398 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | automatic | 522 | 398 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 398 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 398 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Automatic run failed | 787 | 410 | 143 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 442 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | JM Financial | 249 | 442 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 442 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 17 | 522 | 442 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 442 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 442 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | 1 needs a look | 787 | 455 | 108 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 487 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Mahindra Manulife | 249 | 487 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 487 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 487 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 684 | 487 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 487 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 787 | 499 | 62 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| div.sm.mu | Automatic houses appear only when they are late or failed. | 248 | 544 | 738 | 18 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.spn |  | 1000 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Load files | 1001 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 1017 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | December 2026 | 1322 | 15 | 102 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1001 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | HSBC · holdings | 1017 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | December 2026 · 44 files last month | 1017 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 119 | 439 | 61 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 1017 | 133 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 6px |
| span.pb | Collect | 1017 | 133 | 66 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb.p | Drop files | 1089 | 133 | 83 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| div.sec |  | 1001 | 180 | 439 | 111 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.mu2 | 1 · GET THE FILES | 1017 | 194 | 407 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div | Choose the monthly portfolios for 31 December. | 1017 | 216 | 407 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div |  | 1017 | 244 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Open HSBC's page | 1017 | 244 | 134 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| div.sec |  | 1001 | 292 | 439 | 149 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.mu2 | 2 · DROP THEM HERE | 1017 | 306 | 407 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div | Drop files or a ZIP | 1017 | 331 | 407 | 94 | 13px/700 | 18.85px | --ui-text | – | 1px dashed --ui-border-hover | 12px | 26px | normal |
| div.mu2 | xlsx, xls, zip or pdf · up to 60 MB each · or choose files | 1044 | 381 | 353 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 440 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.mu2 | 3 · CHECK | 1017 | 454 | 407 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.mu2 | Starts when the files are in. Nothing is saved before you press Save. | 1017 | 476 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |

## Mockup adm-2: markup, word for word

```html
<div class="app"><!-- live sidebar --><div class="mc"><header class="tb"><div class="seg"><span class="on">This month</span><span class="">History</span><span class="">Collector</span></div><span class="ob sel" style="width:300px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M3 10h18M8 3v4M16 3v4"></path></svg>December 2026 files<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></span></header><div class="pg"><div class="ph"><div><h1>Data pipelines</h1><div class="sub">9 of 21 done for December 2026. Click a house to load its files.</div></div></div><div style="padding-right:430px"><div class="cd" style="padding:0"><table><thead><tr><th style="padding-left:20px">Fund house</th><th>What</th><th class="r">Files last month</th><th>Newest</th><th>Status</th></tr></thead><tbody><tr><td style="padding-left:20px" class="b6">Edelweiss</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr><tr style="background:var(--pos-bg)"><td style="padding-left:20px" class="b6">HSBC</td><td class="sm">Holdings</td><td class="r">44</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Bandhan</td><td class="sm">Holdings</td><td class="r">77</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Kotak</td><td class="sm">Factsheet</td><td class="r">1</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Late</span></td></tr><tr><td style="padding-left:20px" class="b6">SBI</td><td class="sm">Holdings</td><td class="r">automatic</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Automatic run failed</span></td></tr><tr><td style="padding-left:20px" class="b6">JM Financial</td><td class="sm">Holdings</td><td class="r">17</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">1 needs a look</span></td></tr><tr><td style="padding-left:20px" class="b6">Mahindra Manulife</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr></tbody></table></div><div class="sm mu" style="margin-top:12px">Automatic houses appear only when they are late or failed.</div></div></div></div><div class="spn"><div class="eh"><b>U</b>Load files<span class="env">December 2026</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">December 2026 · 44 files last month</div></div><div class="sec"><div style="display:flex;gap:6px"><span class="pb">Collect</span><span class="pb p">Drop files</span></div></div><div class="sec"><div class="mu2" style="font-weight:700">1 · GET THE FILES</div><div style="margin-top:4px">Choose the monthly portfolios for 31 December.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Open HSBC's page</span></div></div><div class="sec"><div class="mu2" style="font-weight:700">2 · DROP THEM HERE</div><div style="margin-top:8px;border:1.5px dashed var(--ui-border-hover);border-radius:12px;padding:26px;text-align:center;font-weight:700">Drop files or a ZIP<div class="mu2" style="font-weight:400;margin-top:4px">xlsx, xls, zip or pdf · up to 60 MB each · or choose files</div></div></div><div class="sec"><div class="mu2" style="font-weight:700">3 · CHECK</div><div class="mu2" style="margin-top:4px">Starts when the files are in. Nothing is saved before you press Save.</div></div></div></div>
```

## Mockup adm-3: every element, measured

Pixels from the left and top of the page. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.mc |  | 224 | 0 | 1216 | 900 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| header.tb |  | 224 | 0 | 1216 | 81 | 14px/400 | 20.3px | --ui-text | --ui-card | – | 0px | 20px 24px | 12px |
| div.seg |  | 248 | 22 | 246 | 37 | 14px/400 | 20.3px | --ui-text | --ui-card | 1px solid --ui-divider | 10px | 3px | 2px |
| span.on | This month | 252 | 26 | 90 | 29 | 13px/600 | 18.85px | --ui-text | --ui-elevated | – | 8px | 5px 12px | normal |
| span | History | 344 | 26 | 67 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span | Collector | 413 | 26 | 77 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.ob.sel | December 2026 files | 506 | 20 | 300 | 40 | 14px/500 | 20.3px | --ui-text | --ui-card | 1px solid --ui-disabled-border | 12px | 0px 14px | 7px |
| svg |  | 521 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| svg |  | 775 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.pg |  | 224 | 81 | 1216 | 819 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 24px | normal |
| div.ph |  | 248 | 105 | 1168 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 16px |
| div |  | 248 | 105 | 386 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| h1 | Data pipelines | 248 | 105 | 386 | 30 | 24px/600 | 30px | --ui-text | – | – | 0px | 0px | normal |
| div.sub | 9 of 21 done for December 2026. Click a house to load its files. | 248 | 143 | 386 | 20 | 14px/400 | 20.3px | --shell-text-body | – | – | 0px | 0px | normal |
| div |  | 248 | 187 | 1168 | 374 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px 430px 0px 0px | normal |
| div.cd |  | 248 | 187 | 738 | 344 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 0px | normal |
| table |  | 249 | 188 | 736 | 342 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| thead |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| th | Fund house | 249 | 188 | 182 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px 8px 20px | normal |
| th | What | 431 | 188 | 91 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th.r | Files last month | 522 | 188 | 162 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Newest | 684 | 188 | 93 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Status | 777 | 188 | 208 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| tbody |  | 249 | 221 | 736 | 310 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 221 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Edelweiss | 249 | 221 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 221 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 221 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 684 | 221 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 221 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 787 | 233 | 62 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 265 | 736 | 44 | 13px/400 | 18.85px | --ui-text | --pos-bg | – | 0px | 0px | normal |
| td.b6 | HSBC | 249 | 265 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 265 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 44 | 522 | 265 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 265 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 265 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 787 | 277 | 51 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 309 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Bandhan | 249 | 309 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 309 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 77 | 522 | 309 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 309 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 309 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 787 | 322 | 51 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 354 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Kotak | 249 | 354 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Factsheet | 431 | 354 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 354 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 354 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 354 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Late | 787 | 366 | 52 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 398 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | SBI | 249 | 398 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 398 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | automatic | 522 | 398 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 398 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 398 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Automatic run failed | 787 | 410 | 143 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 442 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | JM Financial | 249 | 442 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 442 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 17 | 522 | 442 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 684 | 442 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 442 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | 1 needs a look | 787 | 455 | 108 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 487 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Mahindra Manulife | 249 | 487 | 182 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 431 | 487 | 91 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 522 | 487 | 162 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 684 | 487 | 93 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 777 | 487 | 208 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 787 | 499 | 62 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| div.sm.mu | Automatic houses appear only when they are late or failed. | 248 | 544 | 738 | 18 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.spn |  | 1000 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Load files | 1001 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 1017 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | December 2026 | 1322 | 15 | 102 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1001 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | HSBC · holdings | 1017 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 44 files · checked just now | 1017 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 119 | 439 | 230 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.ck |  | 1017 | 133 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 1017 | 140 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 1017 | 140 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 1043 | 140 | 144 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Date inside the files | 1043 | 140 | 144 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 December 2026 in all 44 | 1043 | 159 | 144 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 1017 | 183 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 1017 | 190 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 1017 | 190 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 1043 | 190 | 110 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Schemes matched | 1043 | 190 | 110 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 228 · last month 228 | 1043 | 209 | 110 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 1017 | 234 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 1017 | 241 | 16 | 21 | 13px/400 | 18.85px | --warn-text | – | – | 0px | 0px | normal |
| svg |  | 1017 | 241 | 16 | 16 | 13px/400 | 18.85px | --warn-text | – | – | 0px | 0px | normal |
| div |  | 1043 | 241 | 322 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Weights do not add up | 1043 | 241 | 322 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | HSBC Global Fund of Funds totals 88.4%; the file says 100.0% | 1043 | 259 | 322 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 1017 | 284 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 1017 | 291 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 1017 | 291 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 1043 | 291 | 158 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Sheets that did not match | 1043 | 291 | 158 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | None | 1043 | 310 | 158 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 349 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | It keeps last month's holdings if you save the others. | 1017 | 363 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | --warn-bg | 1px solid --warn-border | 10px | 10px 12px | normal |
| b | One fund needs a look | 1030 | 375 | 132 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 1017 | 433 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Save the others | 1017 | 433 | 117 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | See every sheet | 1142 | 433 | 117 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Cancel | 1267 | 433 | 64 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup adm-3: markup, word for word

```html
<div class="app"><!-- live sidebar --><div class="mc"><header class="tb"><div class="seg"><span class="on">This month</span><span class="">History</span><span class="">Collector</span></div><span class="ob sel" style="width:300px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M3 10h18M8 3v4M16 3v4"></path></svg>December 2026 files<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></span></header><div class="pg"><div class="ph"><div><h1>Data pipelines</h1><div class="sub">9 of 21 done for December 2026. Click a house to load its files.</div></div></div><div style="padding-right:430px"><div class="cd" style="padding:0"><table><thead><tr><th style="padding-left:20px">Fund house</th><th>What</th><th class="r">Files last month</th><th>Newest</th><th>Status</th></tr></thead><tbody><tr><td style="padding-left:20px" class="b6">Edelweiss</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr><tr style="background:var(--pos-bg)"><td style="padding-left:20px" class="b6">HSBC</td><td class="sm">Holdings</td><td class="r">44</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Bandhan</td><td class="sm">Holdings</td><td class="r">77</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Kotak</td><td class="sm">Factsheet</td><td class="r">1</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Late</span></td></tr><tr><td style="padding-left:20px" class="b6">SBI</td><td class="sm">Holdings</td><td class="r">automatic</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Automatic run failed</span></td></tr><tr><td style="padding-left:20px" class="b6">JM Financial</td><td class="sm">Holdings</td><td class="r">17</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">1 needs a look</span></td></tr><tr><td style="padding-left:20px" class="b6">Mahindra Manulife</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr></tbody></table></div><div class="sm mu" style="margin-top:12px">Automatic houses appear only when they are late or failed.</div></div></div></div><div class="spn"><div class="eh"><b>U</b>Load files<span class="env">December 2026</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">44 files · checked just now</div></div><div class="sec"><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Date inside the files</div><div class="mu2">31 December 2026 in all 44</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Schemes matched</div><div class="mu2">228 · last month 228</div></div></div><div class="ck"><span style="color:var(--warn-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 2 20h20z"></path><path d="M12 10v4M12 17h.01"></path></svg></span><div><div style="font-weight:700">Weights do not add up</div><div class="mu2">HSBC Global Fund of Funds totals 88.4%; the file says 100.0%</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Sheets that did not match</div><div class="mu2">None</div></div></div></div><div class="sec"><div class="hint" style="margin-top:0;background:var(--warn-bg);border-color:var(--warn-border)"><b>One fund needs a look</b><br>It keeps last month's holdings if you save the others.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Save the others</span><span class="pb">See every sheet</span><span class="pb">Cancel</span></div></div></div></div>
```
