# Packet U5a: Month table, History and Remove, as parts

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-2`. **Branch:** `ag/amc-u5a`. **Base:** `batch/amc-r3-int`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, stop and report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/adm-1.png` and `adm-1.dark.png`
- `Docs/orchestration/amc-mockups/adm-4.png` and `adm-4.dark.png`

**Task:** build three parts of the Data pipelines page. The page around them, the month choice, the tabs and the panel at the right in `adm-1` are other packets: do not build them.

**Files you may create,** all in `frontend/src/admin/features/pipelines/`: `MonthTable.tsx`, `IntakeHistory.tsx`, `RemoveDialog.tsx`, `intake.css`, `panel/copy/U5a.ts`. **Change nothing else.** Types: `panel/types.ts`. Sample data for tests: `dueListAdmin`, `history` in `panel/fixtures/index.ts`.

**Rules**
- Real `button`, `table` and `dialog` elements; every control reachable by keyboard with a visible focus ring; a state is always said in words, never by colour alone.
- Use the live Admin parts where they fit the drawing: `AdminShell`, `Segmented`, `DataTable`, `Banner`, `Chip`, `adminUi.css`. The sidebar and the top bar are live; draw only the content.
- Data and callbacks come in as props; nothing is fetched here. Dates and times are shown in India time. "Today" comes in as a prop.
- All strings live in the packet's own `copy` file as functions of data. No sample word in any component file.
- Never add wording, helper text, buttons or tooltips. No new dependency. No git commands.

**Produces:** `MonthTable({ due, selected, onSelect })`; `IntakeHistory({ rows, today, onOpen, onRemove })`; `RemoveDialog({ intake, onConfirm, onCancel })`.

**Copy**

| Mockup text | Built as |
|---|---|
| Fund house, What, Files last month, Newest, Status | same |
| automatic (in the files column) | for automatic houses |
| Saved, Due, Late, Automatic run failed, 1 needs a look | by status |
| Automatic houses appear only when they are late or failed. | same |
| History / Every file from every route, who sent it and what it saved. | same |
| Time, House, Files, Came through, Result | same |
| Collector · Chrome, Collector · Admin, Dropped | from `source` |
| Saved · 300 schemes, 2 files waiting, Removed: wrong month | from status, count, reason |
| Remove, Open | Remove only for saved rows |
| Remove this month? / Edelweiss · holdings · 31 December 2026 | from the row |
| Members see the November holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again. | month before the period |
| Reason, Cancel, Remove | same; a one-line input with the label `Reason`. Not the live `ReasonField`: it adds words and a larger box that are not in the mockup |
| Removing a factsheet (approved) | Members see the {November} managers and ratios of these funds again after the next morning run. Benchmark names stay. |

**Behaviour the tests check:** the table is a real table with a button in the first cell of each row; rows keep the given order; the chosen row has the light green background and `aria-selected="true"`; a date that is not today reads `8 Feb 10:44`; the table fills the width it is given; an open intake shows `{n} of {expected} files` and `{missing} files waiting`; Remove shows only on saved rows; the history time shows the date as well when it is not today; Remove needs a reason, a double click calls `onConfirm(reason)` once, Escape and Cancel close it, and the focus returns to the button that opened it.

**Test ids:** `amc-table-row`, `amc-history-row`, `amc-remove`, `amc-remove-confirm`.

**Tests:** `frontend/src/admin/features/pipelines/U5a.test.tsx`. Never edit them.

**Report, at most 10 lines:** files changed · tests passing · anything in the mockup you could not match, with the element and both values · any contradiction found.

## Colours

Only live tokens, never a hex value. The drawing's rules below already use them.

| Token | Light | Dark |
|---|---|---|
| `--ui-page` | rgb(252, 252, 252) | rgb(17, 17, 17) |
| `--ui-card` | rgb(245, 245, 245) | rgb(26, 26, 26) |
| `--ui-elevated` | rgb(255, 255, 255) | rgb(33, 33, 33) |
| `--ui-divider` | rgb(236, 236, 236) | rgb(46, 46, 46) |
| `--ui-text` | rgb(17, 17, 17) | rgb(252, 252, 252) |
| `--color-text-secondary` | rgb(92, 92, 92) | rgb(163, 163, 163) |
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
.app .sub{margin-top:8px;font-size:14px;color:var(--color-text-secondary)}
.app .cd{background:var(--ui-elevated);border:1px solid var(--ui-divider);border-radius:14px;padding:20px;box-shadow:0 1px 2px rgba(0,0,0,.04);min-width:0}
.app .h2{font-family:'DM Sans',sans-serif;font-size:18px;font-weight:600;line-height:1.3}
.app .mu{color:var(--ui-text-muted)}
.app .bd{color:var(--color-text-secondary)}
.app .sm{font-size:12.5px}
.app .b6{font-weight:600}
.app .chip{display:inline-flex;align-items:center;gap:4px;border-radius:99px;padding:2px 10px;font-size:12px;font-weight:600;white-space:nowrap}
.app .k-w{background:var(--warn-bg);color:var(--warn-text)}
.app .btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;height:40px;padding:0 16px;border-radius:10px;font-weight:600;font-size:14px;background:var(--pos);color:var(--ui-on-green);white-space:nowrap;border:1px solid var(--pos)}
.app .btn.o{background:var(--ui-elevated);color:var(--ui-text);border-color:var(--ui-disabled-border)}
.app .btn.s{height:32px;padding:0 12px;font-size:13px;border-radius:9px}
.app .seg{display:inline-flex;border:1px solid var(--ui-divider);border-radius:10px;padding:3px;background:var(--ui-card);gap:2px}
.app .seg>span{padding:5px 12px;border-radius:8px;font-size:13px;font-weight:500;color:var(--ui-text-muted)}
.app .seg>span.on{background:var(--ui-elevated);color:var(--ui-text);font-weight:600;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.app .f{display:flex;align-items:center;gap:10px}
.app .fb{display:flex;align-items:center;justify-content:space-between;gap:12px}
.app table{width:100%;border-collapse:collapse;font-size:13px}
.app th{text-align:left;font-size:11px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--ui-text-muted);padding:8px 10px;border-bottom:1px solid var(--ui-divider);white-space:nowrap}
.app td{padding:11px 10px;border-bottom:1px solid var(--ui-divider);font-variant-numeric:tabular-nums;vertical-align:middle}
.app td,.app td b,.app b,.app strong{color:inherit}
.app td{color:var(--ui-text)}
.app tr:last-child td{border-bottom:0}
.app .r{text-align:right}
.app .inp{height:40px;border:1px solid var(--ui-disabled-border);border-radius:10px;padding:0 12px;display:flex;align-items:center;gap:8px;color:var(--ui-text);background:var(--ui-elevated);font-size:14px}
.app .inp.ph{color:var(--ui-text-muted)}
.app .lbl{font-size:13px;font-weight:600;margin-bottom:6px;display:flex;align-items:center;gap:6px}
.app .hint{font-size:12px;margin-top:5px;color:var(--ui-text-muted)}
.app .ov{position:absolute;inset:0;background:rgba(17,17,17,.45);z-index:5}
.app .dlg{position:absolute;z-index:6;left:50%;top:150px;transform:translateX(-50%);width:500px;background:var(--ui-elevated);border-radius:16px;box-shadow:0 24px 64px rgba(0,0,0,.28);padding:24px;display:flex;flex-direction:column;gap:16px}
.app .x{width:32px;height:32px;border-radius:8px;display:inline-grid;place-items:center;color:var(--ui-text-muted)}
.app .oc{display:inline-flex;align-items:center;gap:5px;border-radius:99px;padding:2px 9px;font-size:11.5px;font-weight:700;white-space:nowrap;letter-spacing:.01em}
.app .oc:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.app .o-ok{background:var(--pos-bg);color:var(--pos-text)}
.app .o-w{background:var(--warn-bg);color:var(--warn-text)}
.app .o-n{background:var(--neg-bg);color:var(--neg-text)}
.app .o-m{background:var(--ui-row-hover);color:var(--color-text-secondary)}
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
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:Manrope,Inter,system-ui,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup adm-1: every element, measured

Pixels from the left and top of the page. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.mc |  | 224 | 0 | 1216 | 900 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| header.tb |  | 224 | 0 | 1216 | 81 | 14px/400 | 20.3px | --ui-text | --ui-card | – | 0px | 20px 24px | 12px |
| div.seg |  | 248 | 22 | 254 | 37 | 14px/400 | 20.3px | --ui-text | --ui-card | 1px solid --ui-divider | 10px | 3px | 2px |
| span.on | This month | 252 | 26 | 94 | 29 | 13px/600 | 18.85px | --ui-text | --ui-elevated | – | 8px | 5px 12px | normal |
| span | History | 348 | 26 | 68 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span | Collector | 417 | 26 | 80 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.ob.sel | December 2026 files | 514 | 20 | 300 | 40 | 14px/500 | 20.3px | --ui-text | --ui-card | 1px solid --ui-disabled-border | 12px | 0px 14px | 7px |
| svg |  | 529 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| svg |  | 783 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.pg |  | 224 | 81 | 1216 | 819 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 24px | normal |
| div.ph |  | 248 | 105 | 1168 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 16px |
| div |  | 248 | 105 | 394 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| h1 | Data pipelines | 248 | 105 | 394 | 30 | 24px/600 | 30px | --ui-text | – | – | 0px | 0px | normal |
| div.sub | 9 of 21 done for December 2026. Click a house to load its files. | 248 | 143 | 394 | 20 | 14px/400 | 20.3px | --color-text-secondary | – | – | 0px | 0px | normal |
| div |  | 248 | 187 | 1168 | 374 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px 430px 0px 0px | normal |
| div.cd |  | 248 | 187 | 738 | 344 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 0px | normal |
| table |  | 249 | 188 | 736 | 342 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| thead |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 188 | 736 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| th | Fund house | 249 | 188 | 180 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px 8px 20px | normal |
| th | What | 429 | 188 | 98 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th.r | Files last month | 527 | 188 | 158 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Newest | 685 | 188 | 95 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Status | 780 | 188 | 205 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| tbody |  | 249 | 221 | 736 | 310 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 221 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Edelweiss | 249 | 221 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 429 | 221 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 527 | 221 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 685 | 221 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 221 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 790 | 233 | 64 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 265 | 736 | 44 | 13px/400 | 18.85px | --ui-text | --pos-bg | – | 0px | 0px | normal |
| td.b6 | HSBC | 249 | 265 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 429 | 265 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 44 | 527 | 265 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 685 | 265 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 265 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 790 | 277 | 52 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 309 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Bandhan | 249 | 309 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 429 | 309 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 77 | 527 | 309 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 685 | 309 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 309 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | Due | 790 | 322 | 52 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 354 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Kotak | 249 | 354 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Factsheet | 429 | 354 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 527 | 354 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 685 | 354 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 354 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Late | 790 | 366 | 54 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 398 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | SBI | 249 | 398 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 429 | 398 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | automatic | 527 | 398 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 685 | 398 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 398 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-n | Automatic run failed | 790 | 410 | 145 | 21 | 11.5px/700 | 16.675px | --neg-text | --neg-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 442 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | JM Financial | 249 | 442 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 429 | 442 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 17 | 527 | 442 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Nov 2026 | 685 | 442 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 442 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | 1 needs a look | 790 | 455 | 109 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| tr |  | 249 | 487 | 736 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Mahindra Manulife | 249 | 487 | 180 | 44 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm | Holdings | 429 | 487 | 98 | 44 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r | 1 | 527 | 487 | 158 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Dec 2026 | 685 | 487 | 95 | 44 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td |  | 780 | 487 | 205 | 44 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved | 790 | 499 | 64 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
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
| span.pb.p | Collect | 1017 | 133 | 70 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Drop files | 1093 | 133 | 84 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| div.sec |  | 1001 | 180 | 439 | 87 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div |  | 1017 | 194 | 407 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| b | Collecting · 31 of 44 files | 1017 | 194 | 151 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span.mu2 | Downloads/Unifolio | 1316 | 194 | 108 | 19 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.prog |  | 1017 | 223 | 407 | 6 | 13px/400 | 18.85px | --ui-text | --ui-divider | – | 99px | 0px | normal |
| i |  | 1017 | 223 | 285 | 6 | 13px/400 | 18.85px | --ui-text | --pos | – | 0px | 0px | normal |
| div.mu2 | HSBC's page is open in the next tab. Keep this tab open. | 1017 | 235 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1001 | 268 | 439 | 290 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 268 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 278 | 347 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Midcap Fund | 1017 | 278 | 347 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 1017 | 296 | 347 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 1374 | 287 | 50 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 325 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 335 | 347 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Small Cap Fund | 1017 | 335 | 347 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | 31 Dec 2026 | 1017 | 354 | 347 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | received | 1374 | 344 | 50 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 382 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 392 | 372 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Liquid Fund | 1017 | 392 | 372 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | sending… | 1017 | 411 | 372 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | 62% | 1399 | 401 | 25 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 439 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 449 | 352 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Medium to Long Term Fund | 1017 | 449 | 352 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 1379 | 450 | 45 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.er |  | 1001 | 479 | 439 | 40 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 1017 | 489 | 352 | 19 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC Corporate Bond Fund | 1017 | 489 | 352 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| span | missing | 1379 | 490 | 45 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |
| div.mu2 | + 11 more missing · 28 more received | 1001 | 519 | 439 | 37 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 10px 16px | normal |
| div.sec |  | 1001 | 557 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | The monthly portfolios for 31 December, one per fund. | 1017 | 571 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| b | What to pick | 1030 | 582 | 76 | 17 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 1017 | 641 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Open HSBC's page | 1017 | 641 | 137 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Check what I have | 1162 | 641 | 135 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| span.pb | Stop | 1305 | 641 | 55 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup adm-1: markup, word for word

```html
<div class="app"><!-- live sidebar --><div class="mc"><header class="tb"><div class="seg"><span class="on">This month</span><span class="">History</span><span class="">Collector</span></div><span class="ob sel" style="width:300px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M3 10h18M8 3v4M16 3v4"></path></svg>December 2026 files<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></span></header><div class="pg"><div class="ph"><div><h1>Data pipelines</h1><div class="sub">9 of 21 done for December 2026. Click a house to load its files.</div></div></div><div style="padding-right:430px"><div class="cd" style="padding:0"><table><thead><tr><th style="padding-left:20px">Fund house</th><th>What</th><th class="r">Files last month</th><th>Newest</th><th>Status</th></tr></thead><tbody><tr><td style="padding-left:20px" class="b6">Edelweiss</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr><tr style="background:var(--pos-bg)"><td style="padding-left:20px" class="b6">HSBC</td><td class="sm">Holdings</td><td class="r">44</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Bandhan</td><td class="sm">Holdings</td><td class="r">77</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">Due</span></td></tr><tr><td style="padding-left:20px" class="b6">Kotak</td><td class="sm">Factsheet</td><td class="r">1</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Late</span></td></tr><tr><td style="padding-left:20px" class="b6">SBI</td><td class="sm">Holdings</td><td class="r">automatic</td><td class="sm mu">Nov 2026</td><td><span class="oc o-n">Automatic run failed</span></td></tr><tr><td style="padding-left:20px" class="b6">JM Financial</td><td class="sm">Holdings</td><td class="r">17</td><td class="sm mu">Nov 2026</td><td><span class="oc o-w">1 needs a look</span></td></tr><tr><td style="padding-left:20px" class="b6">Mahindra Manulife</td><td class="sm">Holdings</td><td class="r">1</td><td class="sm mu">Dec 2026</td><td><span class="oc o-ok">Saved</span></td></tr></tbody></table></div><div class="sm mu" style="margin-top:12px">Automatic houses appear only when they are late or failed.</div></div></div></div><div class="spn"><div class="eh"><b>U</b>Load files<span class="env">December 2026</span></div><div class="sec"><div style="font-weight:700;font-size:15px">HSBC · holdings</div><div class="mu2">December 2026 · 44 files last month</div></div><div class="sec"><div style="display:flex;gap:6px"><span class="pb p">Collect</span><span class="pb">Drop files</span></div></div><div class="sec"><div style="display:flex;justify-content:space-between"><b>Collecting · 31 of 44 files</b><span class="mu2">Downloads/Unifolio</span></div><div class="prog"><i style="width:70%"></i></div><div class="mu2" style="margin-top:6px">HSBC's page is open in the next tab. Keep this tab open.</div></div><div class="sec" style="padding:0"><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Midcap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Small Cap Fund</div><div class="mu2">31 Dec 2026</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">received</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Liquid Fund</div><div class="mu2">sending…</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">62%</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Medium to Long Term Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC Corporate Bond Fund</div><div class="mu2"></div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">missing</span></div><div class="mu2" style="padding:10px 16px">+ 11 more missing · 28 more received</div></div><div class="sec"><div class="hint" style="margin-top:0"><b>What to pick</b><br>The monthly portfolios for 31 December, one per fund.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Open HSBC's page</span><span class="pb">Check what I have</span><span class="pb">Stop</span></div></div></div></div>
```

## Mockup adm-4: every element, measured

Pixels from the left and top of the page. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.mc |  | 224 | 0 | 1216 | 900 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| header.tb |  | 224 | 0 | 1216 | 81 | 14px/400 | 20.3px | --ui-text | --ui-card | – | 0px | 20px 24px | 12px |
| div.seg |  | 248 | 22 | 254 | 37 | 14px/400 | 20.3px | --ui-text | --ui-card | 1px solid --ui-divider | 10px | 3px | 2px |
| span | This month | 252 | 26 | 92 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.on | History | 346 | 26 | 69 | 29 | 13px/600 | 18.85px | --ui-text | --ui-elevated | – | 8px | 5px 12px | normal |
| span | Collector | 417 | 26 | 80 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.ob.sel | December 2026 files | 514 | 20 | 300 | 40 | 14px/500 | 20.3px | --ui-text | --ui-card | 1px solid --ui-disabled-border | 12px | 0px 14px | 7px |
| svg |  | 529 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| svg |  | 783 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.pg |  | 224 | 81 | 1216 | 819 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 24px | normal |
| div.ph |  | 248 | 105 | 1168 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 16px |
| div |  | 248 | 105 | 363 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| h1 | History | 248 | 105 | 363 | 30 | 24px/600 | 30px | --ui-text | – | – | 0px | 0px | normal |
| div.sub | Every file from every route, who sent it and what it saved. | 248 | 143 | 363 | 20 | 14px/400 | 20.3px | --color-text-secondary | – | – | 0px | 0px | normal |
| div.cd |  | 248 | 187 | 1168 | 349 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 0px | normal |
| table |  | 249 | 188 | 1166 | 347 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| thead |  | 249 | 188 | 1166 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 188 | 1166 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| th | Time | 249 | 188 | 105 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px 8px 20px | normal |
| th | House | 354 | 188 | 254 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Files | 607 | 188 | 153 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Came through | 760 | 188 | 205 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Result | 965 | 188 | 296 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th |  | 1261 | 188 | 154 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| tbody |  | 249 | 221 | 1166 | 314 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 221 | 1166 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.sm.mu | 10:44 | 249 | 221 | 105 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px 11px 20px | normal |
| td.b6 | Edelweiss · holdings | 354 | 221 | 254 | 63 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | 1 file | 607 | 221 | 153 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | Collector · Chrome | 760 | 221 | 205 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td |  | 965 | 221 | 296 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved · 300 schemes | 975 | 242 | 147 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| td.r |  | 1261 | 221 | 154 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Remove | 1329 | 232 | 76 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| tr |  | 249 | 284 | 1166 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.sm.mu | 10:41 | 249 | 284 | 105 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px 11px 20px | normal |
| td.b6 | Kotak · factsheet | 354 | 284 | 254 | 63 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | 1 file | 607 | 284 | 153 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | Collector · Chrome | 760 | 284 | 205 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td |  | 965 | 284 | 296 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved · 118 funds | 975 | 305 | 128 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| td.r |  | 1261 | 284 | 154 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Remove | 1329 | 295 | 76 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| tr |  | 249 | 347 | 1166 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.sm.mu | 10:36 | 249 | 347 | 105 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px 11px 20px | normal |
| td.b6 | HSBC · holdings | 354 | 347 | 254 | 63 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | 44 files | 607 | 347 | 153 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | Collector · Admin | 760 | 347 | 205 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td |  | 965 | 347 | 296 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-ok | Saved · 228 schemes | 975 | 368 | 147 | 21 | 11.5px/700 | 16.675px | --pos-text | --pos-bg | – | 99px | 2px 9px | 5px |
| td.r |  | 1261 | 347 | 154 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Remove | 1329 | 358 | 76 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| tr |  | 249 | 410 | 1166 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.sm.mu | 10:12 | 249 | 410 | 105 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px 11px 20px | normal |
| td.b6 | JM Financial · holdings | 354 | 410 | 254 | 63 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | 15 of 17 files | 607 | 410 | 153 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | Collector · Chrome | 760 | 410 | 205 | 63 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td |  | 965 | 410 | 296 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-w | 2 files waiting | 975 | 431 | 108 | 21 | 11.5px/700 | 16.675px | --warn-text | --warn-bg | – | 99px | 2px 9px | 5px |
| td.r |  | 1261 | 410 | 154 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Open | 1346 | 421 | 59 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| tr |  | 249 | 473 | 1166 | 62 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.sm.mu | 09:58 | 249 | 473 | 105 | 62 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px 11px 20px | normal |
| td.b6 | ITI · holdings | 354 | 473 | 254 | 62 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | 1 file | 607 | 473 | 153 | 62 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.sm | Dropped | 760 | 473 | 205 | 62 | 12.5px/400 | 18.125px | --ui-text | – | – | 0px | 11px 10px | normal |
| td |  | 965 | 473 | 296 | 62 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.oc.o-m | Removed: wrong month | 975 | 494 | 163 | 21 | 11.5px/700 | 16.675px | --color-text-secondary | --ui-divider | – | 99px | 2px 9px | 5px |
| td.r |  | 1261 | 473 | 154 | 62 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Open | 1346 | 484 | 59 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| div.ov |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | see rules | – | 0px | 0px | normal |
| div.dlg |  | 470 | 150 | 500 | 291 | 14px/400 | 20.3px | --ui-text | --ui-elevated | – | 16px | 24px | 16px |
| div.fb |  | 494 | 174 | 452 | 46 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 12px |
| div |  | 494 | 174 | 228 | 46 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.h2 | Remove this month? | 494 | 174 | 228 | 23 | 18px/600 | 23.4px | --ui-text | – | – | 0px | 0px | normal |
| div.sm.mu | Edelweiss · holdings · 31 December 2026 | 494 | 201 | 228 | 18 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 0px | normal |
| span.x |  | 914 | 174 | 32 | 32 | 14px/400 | 20.3px | --ui-text-muted | – | – | 8px | 0px | normal |
| svg |  | 921 | 181 | 18 | 18 | 14px/400 | 20.3px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sm.bd | Members see the November holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again. | 494 | 236 | 452 | 36 | 12.5px/400 | 18.125px | --color-text-secondary | – | – | 0px | 0px | normal |
| div |  | 494 | 288 | 452 | 65 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.lbl | Reason | 494 | 288 | 452 | 19 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 0px | 6px |
| div.inp | Wrong file picked | 494 | 313 | 452 | 40 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 10px | 0px 12px | 8px |
| div.f |  | 494 | 369 | 452 | 48 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 10px |
| span.btn.o | Cancel | 768 | 369 | 81 | 40 | 14px/600 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 10px | 0px 16px | 7px |
| span.btn | Remove | 859 | 373 | 87 | 40 | 14px/600 | 20.3px | --ui-on-green | --neg-text | 1px solid --neg-text | 10px | 0px 16px | 7px |

## Mockup adm-4: markup, word for word

```html
<div class="app"><!-- live sidebar --><div class="mc"><header class="tb"><div class="seg"><span class="">This month</span><span class="on">History</span><span class="">Collector</span></div><span class="ob sel" style="width:300px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M3 10h18M8 3v4M16 3v4"></path></svg>December 2026 files<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></span></header><div class="pg"><div class="ph"><div><h1>History</h1><div class="sub">Every file from every route, who sent it and what it saved.</div></div></div><div class="cd" style="padding:0"><table><thead><tr><th style="padding-left:20px">Time</th><th>House</th><th>Files</th><th>Came through</th><th>Result</th><th></th></tr></thead><tbody><tr><td style="padding-left:20px" class="sm mu">10:44</td><td class="b6">Edelweiss · holdings</td><td class="sm">1 file</td><td class="sm">Collector · Chrome</td><td><span class="oc o-ok">Saved · 300 schemes</span></td><td class="r"><span class="btn o s">Remove</span></td></tr><tr><td style="padding-left:20px" class="sm mu">10:41</td><td class="b6">Kotak · factsheet</td><td class="sm">1 file</td><td class="sm">Collector · Chrome</td><td><span class="oc o-ok">Saved · 118 funds</span></td><td class="r"><span class="btn o s">Remove</span></td></tr><tr><td style="padding-left:20px" class="sm mu">10:36</td><td class="b6">HSBC · holdings</td><td class="sm">44 files</td><td class="sm">Collector · Admin</td><td><span class="oc o-ok">Saved · 228 schemes</span></td><td class="r"><span class="btn o s">Remove</span></td></tr><tr><td style="padding-left:20px" class="sm mu">10:12</td><td class="b6">JM Financial · holdings</td><td class="sm">15 of 17 files</td><td class="sm">Collector · Chrome</td><td><span class="oc o-w">2 files waiting</span></td><td class="r"><span class="btn o s">Open</span></td></tr><tr><td style="padding-left:20px" class="sm mu">09:58</td><td class="b6">ITI · holdings</td><td class="sm">1 file</td><td class="sm">Dropped</td><td><span class="oc o-m">Removed: wrong month</span></td><td class="r"><span class="btn o s">Open</span></td></tr></tbody></table></div></div></div><div class="ov"></div><div class="dlg"><div class="fb" style="align-items:flex-start"><div><div class="h2">Remove this month?</div><div class="sm mu" style="margin-top:4px">Edelweiss · holdings · 31 December 2026</div></div><span class="x"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"></path></svg></span></div><div class="sm bd">Members see the November holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again.</div><div><div class="lbl">Reason</div><div class="inp">Wrong file picked</div></div><div class="f" style="justify-content:flex-end"><span class="btn o">Cancel</span><span class="btn" style="background:var(--neg-text);border-color:var(--neg-text)">Remove</span></div></div></div>
```
