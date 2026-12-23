# Packet U2: Collecting many files

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-1`. **Branch:** `ag/amc-u2`. **Base:** `batch/amc-r3-red`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/a2c-4.png` and `a2c-4.dark.png`
- `Docs/orchestration/amc-mockups/adm-1.png` and `adm-1.dark.png` (only the panel at the right is yours)

**Task:** build what the panel shows while a person downloads a house's files: how many are in, which one is being sent, which are missing. `a2c-4` is the side panel, `adm-1` the Admin page's Collect tab. The header (`PanelShell`) is not yours. In `adm-1` the lines `HSBC · holdings` and `December 2026 · 44 files last month` and the two tabs `Collect` / `Drop files` are not yours either: start at `Collecting · 31 of 44 files`. Data and callbacks come in as props; nothing is fetched.

**Files you may create,** all in `frontend/src/admin/features/pipelines/panel/`: `FileChecklist.tsx`, `CollectView.tsx`, `StartCollecting.tsx`, `collect.css`, `copy/U2.ts`. **Change nothing else.** Types: `types.ts`. `panel/` files import nothing from outside `panel/`.

**Produces**

- `FileChecklist({ intake: Intake, uploads: PanelUpload[], notes: LocalNote[], closed: string[], rows: number, choosing?: boolean, onClosed?: (labels: string[]) => void })`
- `CollectView({ intake: Intake, uploads: PanelUpload[], notes: LocalNote[], closed: string[], onCheck: () => void, onClosed: (labels: string[]) => void })`: the drawing `a2c-4`, with `rows={6}`
- `StartCollecting({ item: DueItem, intake: Intake | null, uploads: PanelUpload[], notes: LocalNote[], closed: string[], onStart: () => void, onOpenPage: () => void, onCheck: () => void, onStop: () => void })`: the drawing `adm-1`, with `rows={5}`

**The numbers** (put them in one function in `copy/U2.ts` or `FileChecklist.tsx` and use it in both views)

- `missing` = `intake.missing_labels` without the labels in `closed` and without the labels in `uploads`
- `expected` = the number of `intake.expected_labels` that are not in `closed`
- `got` = `expected` minus the number of `missing`. A file being sent counts, as in the drawing.

**Which rows are visible,** in this order: received, being sent, missing. Received files are sorted by `received_at`, newest first; files of the same minute keep the order of `intake.files`. Places, out of `rows`: at most 1 for a file being sent, at most 2 for missing ones, the rest for received ones. A place that one group cannot fill goes to received, then to missing, then to being sent. So `a2c-4` shows 3 received, 1 sent, 2 missing.

| Row | Second line | Right side |
|---|---|---|
| received | the date `31 Dec 2026` (`date_found`), nothing when null; `same file sent twice, counted once` when a note of kind `duplicate` has this row's `label` | `received`, green |
| being sent | `sending…` | `{pct}%`, grey |
| missing | – | `missing`, amber |

The first line is the `label`. Under the rows: `+ {n} more missing · {n} more received`, only what is not visible; a zero part is left out; nothing hidden, no line. The line is a real button that looks like the drawing: pressing it shows every row, and `aria-expanded` says so; pressing again goes back. While everything is shown its text stays the same.

**CollectView,** from the top: `{short_name} · {kind}`; under it `One file per scheme`, only when `expected` is above 1. Then `{got} of {expected} files` with `list from last month` at the right, and the bar (`role="progressbar"`, `aria-valuenow` = got ÷ expected in whole percent). Without a list from last month (`expected_labels` is empty): `{n} files` (`1 file`) counting received ones, no right-hand text, no bar. Then the rows. Then the note box `Keep downloading. The check starts when the list is complete, or press "Check what I have".` (left out when there is no list from last month) and the buttons `Check what I have` (disabled while no file is received) and `A fund was closed` (only when something is missing).

**A fund was closed:** the rows become all missing labels, each a real checkbox with its label; received rows and the summary line are hidden, and the two buttons become one, `Done`. `Done` calls `onClosed` with the ticked labels in list order (not at all when none is ticked) and goes back to the normal view.

**StartCollecting**
- `intake` is null: only the note box `What to pick` / `{item.hint.pick}` (then `{item.hint.avoid}` when there is one) and the main button `Start collecting`.
- `intake` is set: `Collecting · {got} of {expected} files` with `Downloads/Unifolio` at the right; the bar; `{short_name}'s page is open in the next tab. Keep this tab open.`; the rows; the note box `What to pick`; the buttons `Open {short_name}'s page` (main), `Check what I have` (disabled while no file is received), `Stop`. Without a list from last month the title is `Collecting · {n} files` and there is no bar.

**Known and right:** the sample data has `HSBC Large Cap Fund` among the newest, so the visible received rows of `adm-1` are Large Cap and Midcap, not Midcap and Small Cap.

**Rules**
- All strings live in `copy/U2.ts` as functions of data. No sample word in any component file. Never add wording, headings, buttons or tooltips beyond this packet.
- Rows are not buttons: use the look of `amc-er` without its hover and pointer (own class in `collect.css`). Real `button` and `input` elements, visible focus ring, a state always said in words. A checkbox keeps the look that `index.css` gives it.
- A long name wraps and its status stays fully visible at 360 px; nothing scrolls sideways.
- **Font:** inherited; set no `font-family`. No new dependency. No git commands.

**Test ids:** `amc-files` (the box with the rows), `amc-file-row` (each row), `amc-files-more`, `amc-collect-count`, `amc-collect-progress`, `amc-collect-check`, `amc-collect-closed`, `amc-collect-done`, `amc-collect-start`, `amc-collect-stop`.

**Tests:** already written and failing: `panel/U2.test.tsx`. Never edit them.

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
.mu2{color:var(--ui-text-muted);font-size:12px;line-height:1.45}
.pb{display:inline-block;padding:6px 12px;border:1px solid var(--ui-disabled-border);border-radius:9px;font-weight:700;font-size:12.5px;background:var(--ui-elevated);color:var(--ui-text)}
.pb.p{background:var(--pos);border-color:var(--pos);color:var(--ui-on-green)}
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup a2c-4: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Unifolio Collector | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | Staging | 367 | 15 | 57 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | HSBC · holdings | 17 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | One file per scheme | 17 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 119 | 439 | 64 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 17 | 133 | 407 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| b | 31 of 44 files | 17 | 133 | 79 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span.mu2 | list from last month | 321 | 133 | 103 | 19 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.prog |  | 17 | 162 | 407 | 6 | 13px/400 | 18.85px | --ui-text | --ui-divider | – | 99px | 0px | normal |
| i |  | 17 | 162 | 285 | 6 | 13px/400 | 18.85px | --ui-text | --pos | – | 0px | 0px | normal |
| div.sec |  | 1 | 183 | 439 | 347 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 183 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 193 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Large Cap Fund | 17 | 193 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 17 | 212 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 377 | 202 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 240 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 250 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Midcap Fund | 17 | 250 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 17 | 269 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 377 | 260 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 297 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 307 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Small Cap Fund | 17 | 307 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | same file sent twice, counted once | 17 | 326 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 377 | 317 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 355 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 365 | 373 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Liquid Fund | 17 | 365 | 373 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | sending… | 17 | 384 | 373 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | 62% | 400 | 374 | 24 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1 | 412 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 422 | 354 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Medium to Long Term Fund | 17 | 422 | 354 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 381 | 423 | 43 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 452 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 462 | 354 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Corporate Bond Fund | 17 | 462 | 354 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 381 | 462 | 43 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.mu2 | + 11 more missing · 27 more received | 1 | 492 | 439 | 37 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 10px 16px | normal |
| div.sec |  | 1 | 530 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | Keep downloading. The check starts when the list is complete, or press "Check what I have". | 17 | 544 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| div |  | 17 | 614 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb | Check what I have | 17 | 614 | 132 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | A fund was closed | 157 | 614 | 132 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup a2c-4: markup, word for word

```html
<div class="app" style="width:440px;min-height:900px;display:block"><div class="spn"><div class="eh"><b>U</b>Unifolio Collector<span class="env">Staging</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">One file per scheme</div></div><div class="sec"><div style="display:flex;justify-content:space-between"><b>31 of 44 files</b><span class="mu2">list from last month</span></div><div class="prog"><i style="width:70%"></i></div></div><div class="sec" style="padding:0"><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Large Cap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Midcap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Small Cap Fund</div><div class="mu2">same file sent twice, counted once</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Liquid Fund</div><div class="mu2">sending…</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">62%</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Medium to Long Term Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Corporate Bond Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="mu2" style="padding:10px 16px">+ 11 more missing · 27 more received</div></div><div class="sec"><div class="hint" style="margin-top:0">Keep downloading. The check starts when the list is complete, or press "Check what I have".</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb">Check what I have</span><span class="pb">A fund was closed</span></div></div></div></div>
```

## Mockup adm-1: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Load files | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | December 2026 | 322 | 15 | 102 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | HSBC · holdings | 17 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | December 2026 · 44 files last month | 17 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 119 | 439 | 61 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 17 | 133 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 6px |
| span.pb.p | Collect | 17 | 133 | 66 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Drop files | 89 | 133 | 83 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| div.sec |  | 1 | 180 | 439 | 87 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 17 | 194 | 407 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| b | Collecting · 31 of 44 files | 17 | 194 | 151 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span.mu2 | Downloads/Unifolio | 319 | 194 | 105 | 19 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.prog |  | 17 | 223 | 407 | 6 | 13px/400 | 18.85px | --ui-text | --ui-divider | – | 99px | 0px | normal |
| i |  | 17 | 223 | 285 | 6 | 13px/400 | 18.85px | --ui-text | --pos | – | 0px | 0px | normal |
| div.mu2 | HSBC's page is open in the next tab. Keep this tab open. | 17 | 235 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 268 | 439 | 290 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 268 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 278 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Midcap Fund | 17 | 278 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 17 | 296 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 377 | 287 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 325 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 335 | 350 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Small Cap Fund | 17 | 335 | 350 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 17 | 354 | 350 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 377 | 344 | 47 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 382 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 392 | 373 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Liquid Fund | 17 | 392 | 373 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | sending… | 17 | 411 | 373 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | 62% | 400 | 401 | 24 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1 | 439 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 449 | 354 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Medium to Long Term Fund | 17 | 449 | 354 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 381 | 450 | 43 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 479 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 489 | 354 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Corporate Bond Fund | 17 | 489 | 354 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 381 | 490 | 43 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.mu2 | + 11 more missing · 28 more received | 1 | 519 | 439 | 37 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 10px 16px | normal |
| div.sec |  | 1 | 557 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | The monthly portfolios for 31 December, one per fund. | 17 | 571 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| b | What to pick | 30 | 583 | 75 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 17 | 641 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Open HSBC's page | 17 | 641 | 134 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Check what I have | 159 | 641 | 132 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Stop | 299 | 641 | 53 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup adm-1: markup, word for word

```html
<div class="spn"><div class="eh"><b>U</b>Load files<span class="env">December 2026</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">December 2026 · 44 files last month</div></div><div class="sec"><div style="display:flex;gap:6px"><span class="pb p">Collect</span><span class="pb">Drop files</span></div></div><div class="sec"><div style="display:flex;justify-content:space-between"><b>Collecting · 31 of 44 files</b><span class="mu2">Downloads/Unifolio</span></div><div class="prog"><i style="width:70%"></i></div><div class="mu2" style="margin-top:6px">HSBC's page is open in the next tab. Keep this tab open.</div></div><div class="sec" style="padding:0"><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Midcap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Small Cap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Liquid Fund</div><div class="mu2">sending…</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">62%</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Medium to Long Term Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Corporate Bond Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="mu2" style="padding:10px 16px">+ 11 more missing · 28 more received</div></div><div class="sec"><div class="hint" style="margin-top:0"><b>What to pick</b><br>The monthly portfolios for 31 December, one per fund.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Open HSBC's page</span><span class="pb">Check what I have</span><span class="pb">Stop</span></div></div></div></div>
```
