# Packet U1: Panel frame and the month's list

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-1`. **Branch:** `ag/amc-u1`. **Base:** `batch/amc-r3-int`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/a2c-2.png` and `a2c-2.dark.png`

**Task:** build the panel's frame, its shared small parts, the month's list and the "Now" card. Data comes in as props; nothing is fetched here.

**Files you may create:** `frontend/src/admin/features/pipelines/panel/PanelShell.tsx`, `panel.css`, `PanelButton.tsx`, `ResultLine.tsx`, `HouseList.tsx`, `NextHouse.tsx`, `copy/U1.ts`. **Change nothing else.** Types are in `panel/types.ts`, sample data in `panel/fixtures/index.ts` (tests only). `panel/` files import nothing from outside `panel/`, because the Chrome extension builds them too.

**Rules**
- Panel 440 px wide, full height, its own scroll. In a narrower place it takes the full width, from 360 px up, with no sideways scroll; long names wrap and the word at the right stays visible.
- Real `button` elements and a real `progressbar`; every control reachable by keyboard with a visible focus ring; a state is always said in words, never by colour alone.
- All strings live in `copy/U1.ts` as functions of data. No sample word ("HSBC", "December 2026", "300", "Kotak", "Edelweiss") in any component file.
- "Nothing left to load" has no drawing: under the counts, one line in the hint box's style, `Everything is in for {Month YYYY}.` (approved words).
- Dates and times are shown in India time.
- **Font:** the one the Admin site already has. Set no `font-family` for text (it is inherited); titles drawn in DM Sans use `var(--font-display)`. Load no font.
- Never add wording, helper text, buttons or tooltips. No new dependency. No git commands.

**Produces:** `PanelShell({ title, badge, children })`; `PanelButton({ primary, onClick, disabled, effect, testId, children })`, where `effect` is optional, fills `data-effect` and is `"panel-action"` when left out; `ResultLine({ tone: "ok" | "bad" | "warn" | "muted", title, note })`; `HouseList({ due, onOpen, onOpenPage, onNotOutYet })`, which draws the month's counts, then `NextHouse({ item, onOpenPage, onNotOutYet })` for the first item that is `due`, `late` or `auto_failed`, then every other item in the given order.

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

**Behaviour the tests check:** the ten strings above from the fixture; order is the server's order; the bar's `aria-valuenow` is 43; `Open page` calls `onOpenPage(item)` once; one file reads "1 file last month"; no last month reads only the kind; an empty list shows the approved empty text; a scan of `panel/*.tsx` finds no sample word (Review Focus 3).

**Test ids:** `amc-panel`, `amc-panel-progress`, `amc-next`, `amc-next-open`, `amc-next-notout`, `amc-house-row`.

**Tests:** already written and failing: `frontend/src/admin/features/pipelines/panel/U1.test.tsx`. Never edit them.

**Report, at most 10 lines:** files changed · what you could not check · anything in the mockup you could not match, with the element and both values · any contradiction found.

## House rules, checked by the Admin's own guard tests

- Every `<button` tag carries `data-clickable=""` and `data-effect="<verb-noun>"` (for example `open-house`), written **before** `onClick`: the guard reads only up to the first `>`, and an arrow function contains one.
- Colours only as `var(--ui-*)`, `var(--shell-*)`, `var(--pos*)`, `var(--neg*)`, `var(--warn*)`, `var(--info-*)`, or a `color-mix` of these. No hex, `rgb()`, `rgba()` or `hsl()` anywhere, comments included. Shadows are `var(--shadow-sm)` and `var(--shadow-md)`.
- No `any`, `console`, `Intl.`, `parseFloat` or `toFixed`. For dates use `toLocaleDateString` and `toLocaleTimeString` with `timeZone: "Asia/Kolkata"`; a plain date such as `2026-12-31` is read and shown in UTC.
- Class names start with `amc-`. Never `ad-`, `ads-` or `ad_`: ad blockers hide them.
- Nothing is imported from another feature's folder. Sample data is imported by tests only.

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
.app h1{font-family:'DM Sans',sans-serif;font-size:24px;font-weight:600;margin:0;line-height:1.25;color:var(--ui-text)}
.app table{width:100%;border-collapse:collapse;font-size:13px}
.app th{text-align:left;font-size:11px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--ui-text-muted);padding:8px 10px;border-bottom:1px solid var(--ui-divider);white-space:nowrap}
.app td{padding:11px 10px;border-bottom:1px solid var(--ui-divider);font-variant-numeric:tabular-nums;vertical-align:middle}
.app td,.app td b,.app b,.app strong{color:inherit}
.app td{color:var(--ui-text)}
.app tr:last-child td{border-bottom:0}
.app .hint{font-size:12px;margin-top:5px;color:var(--ui-text-muted)}
.spn .eh b{width:22px;height:22px;border-radius:6px;background:var(--pos);color:var(--ui-on-green);display:inline-grid;place-items:center;font-size:12px}
.spn .sec{padding:14px 16px;border-bottom:1px solid var(--ui-divider)}
.spn .sec.act{background:color-mix(in srgb, var(--pos) 4%, var(--ui-elevated))}
.spn .tag{font-size:11px;font-weight:700;border-radius:99px;padding:2px 8px;background:var(--pos);color:var(--ui-on-green)}
.spn .hint{margin-top:10px;border:1px solid color-mix(in srgb, var(--pos) 18%, var(--ui-elevated));background:color-mix(in srgb, var(--pos) 6%, var(--ui-elevated));border-radius:10px;padding:10px 12px;font-size:12.5px;line-height:1.5}
.spn .prog{height:6px;border-radius:99px;background:var(--ui-divider);margin-top:10px;overflow:hidden}
.spn .prog i{display:block;height:100%;background:var(--pos)}
.spn .er{display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid var(--ui-divider)}
.mu2{color:var(--ui-text-muted);font-size:12px;line-height:1.45}
.pb{display:inline-block;padding:6px 12px;border:1px solid var(--ui-disabled-border);border-radius:9px;font-weight:700;font-size:12.5px;background:var(--ui-elevated);color:var(--ui-text)}
.pb.p{background:var(--pos);border-color:var(--pos);color:var(--ui-on-green)}
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup a2c-2: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Unifolio Collector | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | Staging | 367 | 15 | 57 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 84 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.mu2 | December 2026 files · houses our users hold come first | 17 | 65 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.prog |  | 17 | 92 | 407 | 6 | 13px/400 | 18.85px | --ui-text | --ui-divider | – | 99px | 0px | normal |
| i |  | 17 | 92 | 175 | 6 | 13px/400 | 18.85px | --ui-text | --pos | – | 0px | 0px | normal |
| div.mu2 | · 1 needs a look · 11 to do | 17 | 102 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| b | 9 of 21 done | 17 | 102 | 71 | 16 | 12px/700 | 17.4px | --ui-text | – | – | 0px | 0px | normal |
| div.sec.act |  | 1 | 135 | 439 | 201 | 13px/400 | 18.85px | --ui-text | see rules | – | 0px | 14px 16px | normal |
| div |  | 17 | 149 | 407 | 22 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Edelweiss · holdings | 17 | 149 | 140 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| span.tag | Now | 384 | 150 | 40 | 20 | 11px/700 | 15.95px | --ui-on-green | --pos | – | 99px | 2px 8px | normal |
| div.mu2 | 1 file last month · saved 21 Dec | 17 | 173 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.hint | "Monthly Portfolio - December 2026 (all schemes, xlsx)". Not the fortnightly debt file. | 17 | 200 | 407 | 78 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| b | What to pick | 30 | 212 | 75 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 17 | 288 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Open page | 17 | 288 | 90 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Not out yet | 115 | 288 | 94 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |
| div.sec |  | 1 | 335 | 439 | 344 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 335 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 345 | 367 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | HSBC | 17 | 345 | 367 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Holdings · 44 files last month | 17 | 364 | 367 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | to do | 394 | 355 | 30 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1 | 393 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 403 | 367 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Bandhan | 17 | 403 | 367 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Holdings · 77 files last month | 17 | 421 | 367 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | to do | 394 | 412 | 30 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1 | 450 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 460 | 367 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Kotak | 17 | 460 | 367 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Factsheet · 1 file | 17 | 479 | 367 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | to do | 394 | 469 | 30 | 17 | 12px/700 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.er |  | 1 | 507 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 517 | 365 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | SBI | 17 | 517 | 365 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Holdings · automatic run failed | 17 | 536 | 365 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | failed | 392 | 526 | 32 | 17 | 12px/700 | 17.4px | --neg-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 564 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 574 | 365 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Mahindra Manulife | 17 | 574 | 365 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Holdings · 1 file | 17 | 593 | 365 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | saved | 392 | 584 | 32 | 17 | 12px/700 | 17.4px | --pos-text | – | – | 0px | 0px | normal |
| div.er |  | 1 | 621 | 439 | 57 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 10px 16px | 10px |
| div |  | 17 | 631 | 316 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | JM Financial | 17 | 631 | 316 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Holdings · 17 files | 17 | 650 | 316 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| span | 1 needs a look | 343 | 641 | 81 | 17 | 12px/700 | 17.4px | --warn-text | – | – | 0px | 0px | normal |

## Mockup a2c-2: markup, word for word

```html
<div class="app" style="width:440px;min-height:900px;display:block"><div class="spn"><div class="eh"><b>U</b>Unifolio Collector<span class="env">Staging</span></div><div class="sec"><div class="mu2">December 2026 files · houses our users hold come first</div><div class="prog"><i style="width:43%"></i></div><div class="mu2" style="margin-top:4px"><b style="color:var(--ui-text)">9 of 21 done</b> · 1 needs a look · 11 to do</div></div><div class="sec act"><div style="display:flex;justify-content:space-between;align-items:center"><div style="font-weight:700;font-size:15px">Edelweiss · holdings</div><span class="tag">Now</span></div><div class="mu2" style="margin-top:2px">1 file last month · saved 21 Dec</div><div class="hint"><b>What to pick</b><br>"Monthly Portfolio - December 2026 (all schemes, xlsx)". Not the fortnightly debt file.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Open page</span><span class="pb">Not out yet</span></div></div><div class="sec" style="padding:0"><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">HSBC</div><div class="mu2">Holdings · 44 files last month</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">to do</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">Bandhan</div><div class="mu2">Holdings · 77 files last month</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">to do</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">Kotak</div><div class="mu2">Factsheet · 1 file</div></div><span style="font-weight:700;font-size:12px;color:var(--ui-text-muted)">to do</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">SBI</div><div class="mu2">Holdings · automatic run failed</div></div><span style="font-weight:700;font-size:12px;color:var(--neg-text)">failed</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">Mahindra Manulife</div><div class="mu2">Holdings · 1 file</div></div><span style="font-weight:700;font-size:12px;color:var(--pos-text)">saved</span></div><div class="er"><div style="flex:1;min-width:0"><div style="font-weight:700">JM Financial</div><div class="mu2">Holdings · 17 files</div></div><span style="font-weight:700;font-size:12px;color:var(--warn-text)">1 needs a look</span></div></div></div></div>
```
