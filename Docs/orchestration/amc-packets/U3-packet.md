# Packet U3: Check result, every sheet, saved

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-1`. **Branch:** `ag/amc-u3`. **Base:** `batch/amc-r3-red`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/a2c-3.png` and `a2c-3.dark.png`
- `Docs/orchestration/amc-mockups/adm-3.png` and `adm-3.dark.png` (only the panel at the right is yours)
- `Docs/orchestration/amc-mockups/a2c-6.png` and `a2c-6.dark.png`

**Task:** build three views that stand inside the panel, under its header: what the check found, the table of every sheet, and what was saved. The header (`PanelShell`) and the Admin panel's own title are not yours. Data and callbacks come in as props; nothing is fetched.

**Files you may create,** all in `frontend/src/admin/features/pipelines/panel/`: `CheckResultView.tsx`, `SheetsTable.tsx`, `SavedView.tsx`, `check.css`, `copy/U3.ts`. **Change nothing else.** Types: `types.ts`. `panel/` files import nothing from outside `panel/`.

**Produces**

- `CheckResultView({ intake: Intake, autoSaveOn: boolean, onSave: () => void, onCancel: () => void, onSeeSheets: () => void })`
- `SheetsTable({ sheets: CheckResult["sheets"], onBack: () => void })`
- `SavedView({ saved: Intake[], next: DueItem | null, folderFiles: number, onNext: (item: DueItem) => void, onHistory: () => void, onClearFolder: () => void })`

**Check: which lines, in this order**

| Line | Note | When |
|---|---|---|
| `Downloaded from {short_name}'s own site` | `Address matches the list for this house` | `source` is `extension` |
| `Read from Downloads/Unifolio` | `The file you saved. No second request to the site.` | `source` is `extension` |
| `Received by our server` | `First time seen` | `source` is `extension` |
| `Date inside the file` (one file), `Date inside the files` (more) | one file `{31 December 2026}, the month we need`; more `{31 December 2026} in all {n}` | always. If `date_from` is `file_name`: amber, note `No date inside the file. Taken from its name: {31 December 2026}.` |
| `Schemes matched` | `{matched} · last month {last}`; no last month: only `{matched}` | always; amber when `blockers` has `few_matched` |
| `Weights add up` | `All schemes total 90 to 101%` | holdings, no weight failure |
| `Weights do not add up` | one note line per failure: `{scheme} totals {our}%; the file says {file}%`; without a file total: `{scheme} totals {our}%` | holdings, with a failure |
| `Sheets that did not match` | `None`, or `{n}: {sheet}, {sheet}` | Admin sources always; `extension` only when there is one |

A factsheet has no weights line. Colours and icons: green tick for good, amber triangle for a doubt; copy the icons of the drawings.

**Head:** `{short_name} · {kind}`; under it, one file: `{name} · {size}`; more: `{n} files · checked just now`. Size: 1 MB is 1,048,576 bytes, one decimal (`1.8 MB`); below 1 MB whole KB (`209 KB`).

**Note box and buttons**

| Case | Box | Main button |
|---|---|---|
| no weight failure and no blocker | `All green`; under it, only while `autoSaveOn` is false: `In the first month you press Save. After that a house like this saves by itself.` | `Save {matched} schemes`, factsheet `Save {matched} funds` |
| one weight failure | `One fund needs a look` / `It keeps last month's holdings if you save the others.` | `Save the others` |
| more failures | `{n} funds need a look` / `They keep last month's holdings if you save the others.` | `Save the others` |
| another blocker, no weight failure | no box | `Save {matched} schemes` or `funds` |

Then `See every sheet` and `Cancel`. The main button is disabled while `intake.waiting` is true and after its first press.

**Every sheet:** no drawing. A plain table in the panel's own style with the headings `File`, `Sheet`, `Scheme`, `Holdings`, `Total`; a missing scheme or total is `–`; the total is `{our_total}%`; under it one button `Back`. Long file names wrap; the panel never scrolls sideways, the table's own box may.

**Saved:** `Saved` / `Members see the new month after the morning run`; one row per intake in the given order: `{short_name} · {kind}`, then `{HH:MM} · {n} files · {count} schemes` (files only when more than one; factsheet `funds`; India time of `saved_at`) and the green word `saved`. An intake not saved yet: `{HH:MM of created_at} · {received} of {expected} files` and the amber `{n} waiting`. Then `Saved the wrong thing? Open History in the Admin page and press Remove.` and the buttons `Next: {short_name}` (main, only with `next`), `Open History`, `Clear this month's folder` (only when `folderFiles` is above 0). The last one first asks in place of the buttons: `Delete the {n} sent files from this month's folder?` with `Delete` (main) and `Cancel`; `onClearFolder` runs only on `Delete`, once.

**Rules**
- All strings live in `copy/U3.ts` as functions of data. No sample word in any component file. Never add wording, buttons or tooltips beyond this packet.
- Real `button` and `table` elements, visible focus ring, a state always said in words. From 360 px up nothing scrolls sideways.
- **Font:** inherited; set no `font-family`. No new dependency. No git commands.

**Test ids:** `amc-check`, `amc-check-line` (each line), `amc-save`, `amc-sheets`, `amc-saved-row`, `amc-next-house`, `amc-clear-folder`.

**Tests:** already written and failing: `panel/U3.test.tsx`. Never edit them.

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
.spn .er{display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid var(--ui-divider)}
.spn .ck{display:flex;gap:10px;align-items:flex-start;padding:7px 0}
.mu2{color:var(--ui-text-muted);font-size:12px;line-height:1.45}
.pb{display:inline-block;padding:6px 12px;border:1px solid var(--ui-disabled-border);border-radius:9px;font-weight:700;font-size:12.5px;background:var(--ui-elevated);color:var(--ui-text)}
.pb.p{background:var(--pos);border-color:var(--pos);color:var(--ui-on-green)}
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup a2c-3: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Unifolio Collector | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | Staging | 367 | 15 | 57 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | Edelweiss · holdings | 17 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Monthly_Portfolio_December_2026.xlsx · 1.8 MB | 17 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 119 | 439 | 330 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.ck |  | 17 | 133 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 140 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 140 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 140 | 236 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Downloaded from Edelweiss's own site | 43 | 140 | 236 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Address matches the list for this house | 43 | 159 | 236 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 183 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 190 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 190 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 190 | 260 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Read from Downloads/Unifolio | 43 | 190 | 260 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | The file you saved. No second request to the site. | 43 | 209 | 260 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 234 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 241 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 241 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 241 | 139 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Received by our server | 43 | 241 | 139 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | First time seen | 43 | 259 | 139 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 284 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 291 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 291 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 291 | 209 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Date inside the file | 43 | 291 | 209 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 December 2026, the month we need | 43 | 310 | 209 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 334 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 341 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 341 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 341 | 110 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Schemes matched | 43 | 341 | 110 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 300 · last month 300 | 43 | 360 | 110 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 384 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 391 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 391 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 391 | 153 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Weights add up | 43 | 391 | 153 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | All schemes total 90 to 101% | 43 | 410 | 153 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 450 | 439 | 149 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | In the first month you press Save. After that a house like this saves by itself. | 17 | 464 | 407 | 78 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| b | All green | 30 | 476 | 53 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 17 | 552 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Save 300 schemes | 17 | 552 | 131 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | See every sheet | 156 | 552 | 117 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Cancel | 281 | 552 | 64 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup a2c-3: markup, word for word

```html
<div class="app" style="width:440px;min-height:900px;display:block"><div class="spn"><div class="eh"><b>U</b>Unifolio Collector<span class="env">Staging</span></div><div class="sec"><div style="font-weight:700;font-size:15px">Edelweiss · holdings</div><div class="mu2">Monthly_Portfolio_December_2026.xlsx · 1.8 MB</div></div><div class="sec"><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Downloaded from Edelweiss's own site</div><div class="mu2">Address matches the list for this house</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Read from Downloads/Unifolio</div><div class="mu2">The file you saved. No second request to the site.</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Received by our server</div><div class="mu2">First time seen</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Date inside the file</div><div class="mu2">31 December 2026, the month we need</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Schemes matched</div><div class="mu2">300 · last month 300</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Weights add up</div><div class="mu2">All schemes total 90 to 101%</div></div></div></div><div class="sec"><div class="hint" style="margin-top:0"><b>All green</b><br>In the first month you press Save. After that a house like this saves by itself.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Save 300 schemes</span><span class="pb">See every sheet</span><span class="pb">Cancel</span></div></div></div></div>
```

## Mockup adm-3: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Load files | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | December 2026 | 322 | 15 | 102 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | HSBC · holdings | 17 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 44 files · checked just now | 17 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 119 | 439 | 230 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.ck |  | 17 | 133 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 140 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 140 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 140 | 144 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Date inside the files | 43 | 140 | 144 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 December 2026 in all 44 | 43 | 159 | 144 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 183 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 190 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 190 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 190 | 110 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Schemes matched | 43 | 190 | 110 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 228 · last month 228 | 43 | 209 | 110 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 234 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 241 | 16 | 21 | 13px/400 | 18.85px | --warn-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 241 | 16 | 16 | 13px/400 | 18.85px | --warn-text | – | – | 0px | 0px | normal |
| div |  | 43 | 241 | 322 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Weights do not add up | 43 | 241 | 322 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | HSBC Global Fund of Funds totals 88.4%; the file says 100.0% | 43 | 259 | 322 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 284 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 291 | 16 | 21 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 291 | 16 | 16 | 13px/400 | 18.85px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 43 | 291 | 158 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Sheets that did not match | 43 | 291 | 158 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | None | 43 | 310 | 158 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 349 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | It keeps last month's holdings if you save the others. | 17 | 363 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | --warn-bg | 1px solid --warn-border | 10px | 10px 12px | normal |
| b | One fund needs a look | 30 | 375 | 132 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 17 | 433 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Save the others | 17 | 433 | 117 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | See every sheet | 142 | 433 | 117 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Cancel | 267 | 433 | 64 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup adm-3: markup, word for word

```html
<div class="spn"><div class="eh"><b>U</b>Load files<span class="env">December 2026</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">44 files · checked just now</div></div><div class="sec"><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Date inside the files</div><div class="mu2">31 December 2026 in all 44</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Schemes matched</div><div class="mu2">228 · last month 228</div></div></div><div class="ck"><span style="color:var(--warn-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 2 20h20z"></path><path d="M12 10v4M12 17h.01"></path></svg></span><div><div style="font-weight:700">Weights do not add up</div><div class="mu2">HSBC Global Fund of Funds totals 88.4%; the file says 100.0%</div></div></div><div class="ck"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div><div style="font-weight:700">Sheets that did not match</div><div class="mu2">None</div></div></div></div><div class="sec"><div class="hint" style="margin-top:0;background:var(--warn-bg);border-color:var(--warn-border)"><b>One fund needs a look</b><br>It keeps last month's holdings if you save the others.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Save the others</span><span class="pb">See every sheet</span><span class="pb">Cancel</span></div></div></div></div>
```

## Mockup a2c-6: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Unifolio Collector | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | Staging | 367 | 15 | 57 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | Saved | 17 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Members see the new month after the morning run | 17 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 119 | 439 | 230 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 119 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 129 | 365 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Edelweiss · holdings | 17 | 129 | 365 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 10:44 · 300 schemes | 17 | 148 | 365 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | saved | 392 | 139 | 32 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 176 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 186 | 365 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Kotak · factsheet | 17 | 186 | 365 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 10:41 · 118 funds | 17 | 205 | 365 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | saved | 392 | 196 | 32 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 234 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 244 | 365 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC · holdings | 17 | 244 | 365 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 10:36 · 44 files · 228 schemes | 17 | 262 | 365 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | saved | 392 | 253 | 32 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 291 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 301 | 345 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | JM Financial · holdings | 17 | 301 | 345 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 10:12 · 15 of 17 files | 17 | 320 | 345 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | 2 waiting | 372 | 310 | 52 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 349 | 439 | 89 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.mu2 | Saved the wrong thing? Open History in the Admin page and press Remove. | 17 | 363 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 17 | 390 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Next: Bandhan | 17 | 390 | 113 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Open History | 138 | 390 | 104 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Clear this month's folder | 250 | 390 | 171 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup a2c-6: markup, word for word

```html
<div class="app" style="width:440px;min-height:900px;display:block"><div class="spn"><div class="eh"><b>U</b>Unifolio Collector<span class="env">Staging</span></div><div class="sec"><div style="font-weight:700;font-size:15px">Saved</div><div class="mu2">Members see the new month after the morning run</div></div><div class="sec" style="padding:0"><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">Edelweiss · holdings</div><div class="mu2">10:44 · 300 schemes</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">saved</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">Kotak · factsheet</div><div class="mu2">10:41 · 118 funds</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">saved</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC · holdings</div><div class="mu2">10:36 · 44 files · 228 schemes</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">saved</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">JM Financial · holdings</div><div class="mu2">10:12 · 15 of 17 files</div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">2 waiting</span></div></div><div class="sec"><div class="mu2">Saved the wrong thing? Open History in the Admin page and press Remove.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Next: Bandhan</span><span class="pb">Open History</span><span class="pb">Clear this month's folder</span></div></div></div></div>
```
