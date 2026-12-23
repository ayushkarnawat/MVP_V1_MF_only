# Packet U4: Problems, notices and settings

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-2`. **Branch:** `ag/amc-u4`. **Base:** `batch/amc-r3-red`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/a2c-5.png` and `a2c-5.dark.png`

**Task:** build what the panel shows when files were stopped, the short notices (server away, key ended, folder, checking) and the settings. They stand under the panel's header, which is not yours. Data and callbacks come in as props; nothing is fetched.

**Files you may create,** all in `frontend/src/admin/features/pipelines/panel/`: `ProblemsView.tsx`, `FileProblem.tsx`, `PanelNotice.tsx`, `PanelSettings.tsx`, `problems.css`, `copy/U4.ts`. **Change nothing else.** Types: `types.ts`. `panel/` files import nothing from outside `panel/`.

**Produces**

- `ProblemsView({ intake: Intake, notes: LocalNote[], onOpenPage: () => void, onSaveGood: () => void, onRetry: (name: string) => void })`: the whole drawing `a2c-5`
- `FileProblem({ file?: IntakeFile, note?: LocalNote, house: string, period: string, onRetry: (name: string) => void })`: one line; it gets a `file` or a `note`
- `PanelNotice({ kind: "offline" | "key" | "folder" | "folder_again" | "waiting" | "checking" | "stopped" | "address", house?: string, fileCount?: number, onAction: () => void, onDecline?: () => void })`
- `PanelSettings({ environment: "staging" | "production", folderName: string | null, onEnvironment: (value: "staging" | "production") => void, onFolder: () => void, onDisconnect: () => void })`

**The lines** (`{date}` is `30 November 2026`; `{need}` is `31 December`, without a year)

| Case | Title | Note | Tone |
|---|---|---|---|
| file `wrong_month` | `Another month` | `{name} says {date}. We need {need}.` | red |
| file `wrong_house` | `This is {other_house}'s file. You are loading {house}.` | – | red |
| file `no_table` | `No holdings table` | `{name} looks like a notice.` | red |
| file `unreadable` | `New layout we cannot read yet` | `{name} is kept on our server and we are alerted. No need to download it again.` | amber |
| note `duplicate` | `Same file again` | `{name} is identical to the file above. Skipped.` | grey |
| note `not_from_site` | `Not from {house}'s site` | `{name} came from another website. Not read, not sent.` | grey |
| note `too_large` | `{name} is larger than 60 MB.` | – | red |
| note `wrong_type` | `{name} is not an xlsx, xls, zip or pdf file.` | – | red |
| note `send_failed` | `{name} was not sent.` | button `Try again`, calls `onRetry(name)` | amber |

A file that is `ok` or `received` draws nothing. Copy the icons of the drawing by tone. `{house}` is `intake.short_name`.

**ProblemsView:** `{short_name} · {kind}` / `What the Collector stopped, so nothing wrong is saved`; then the lines in this order: files of another month or house, the notes, files without a table, files we cannot read. Then the note box `What to do` / `Open the page again and choose {December 2026} in the month list.`, only when a file is of another month. Buttons: `Open page again` (main) and `Save the {n} good files` (`Save the 1 good file`), where good means `ok`; hidden when there is none; one press only.

**Notices** have no drawing: the same tinted note box as `What to do`, its text, and under it the buttons.

| Kind | Text | Buttons |
|---|---|---|
| `offline` | `Our server cannot be reached. Your files stay in the folder.` | `Send waiting files` |
| `key` | `This browser is no longer connected.` | `Connect again` |
| `folder` | `Choose the folder Downloads/Unifolio.` | `Choose folder` |
| `folder_again` | `Chrome needs your permission for the folder again.` | `Allow` |
| `waiting` | `Waiting for another check to finish.` | none |
| `checking` | `Checking {n} files…` (`Checking 1 file…`) | none |
| `stopped` | `The check stopped.` | `Check again` |
| `address` | `Is this from {house}?` | `Yes` (main, `onAction`), `No` (`onDecline`) |

A notice is a `status` region, so a screen reader says it.

**Settings** have no drawing: a radio group with `Staging` and `Production`; a row with the button `Folder` and the folder's name beside it (nothing when null); the button `Disconnect this browser`. Panel spacing and buttons as in the drawing.

**Rules**
- All strings live in `copy/U4.ts` as functions of data. No sample word in any component file. Never add wording, headings, buttons or tooltips beyond this packet.
- Real `button` and `input` elements, visible focus ring, a state always said in words. Long file names wrap; from 360 px up nothing scrolls sideways.
- **Font:** inherited; set no `font-family`. No new dependency. No git commands.

**Test ids:** `amc-problem` (each line), `amc-problem-todo`, `amc-save-good`, `amc-notice`, `amc-notice-action` (the main button), `amc-settings`.

**Tests:** already written and failing: `panel/U4.test.tsx`. Never edit them.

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
.spn .hint{margin-top:10px;border:1px solid color-mix(in srgb, var(--pos) 18%, var(--ui-elevated));background:color-mix(in srgb, var(--pos) 6%, var(--ui-elevated));border-radius:10px;padding:10px 12px;font-size:12.5px;line-height:1.5}
.spn .ck{display:flex;gap:10px;align-items:flex-start;padding:7px 0}
.mu2{color:var(--ui-text-muted);font-size:12px;line-height:1.45}
.pb{display:inline-block;padding:6px 12px;border:1px solid var(--ui-disabled-border);border-radius:9px;font-weight:700;font-size:12.5px;background:var(--ui-elevated);color:var(--ui-text)}
.pb.p{background:var(--pos);border-color:var(--pos);color:var(--ui-on-green)}
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup a2c-5: every element, measured

Pixels from the left and top of the panel. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.spn |  | 0 | 0 | 440 | 900 | 13px/400 | 18.85px | --ui-text | --ui-elevated | – | 0px | 0px | normal |
| div.eh | Unifolio Collector | 1 | 0 | 439 | 51 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 14px 16px | 8px |
| b | U | 17 | 14 | 22 | 22 | 12px/900 | 17.4px | --ui-on-green | --pos | – | 6px | 0px | normal |
| span.env | Staging | 367 | 15 | 57 | 20 | 11px/700 | 15.95px | --pos-text | --pos-bg | – | 99px | 2px 8px | normal |
| div.sec |  | 1 | 51 | 439 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div | JM Financial · holdings | 17 | 65 | 407 | 22 | 15px/700 | 21.75px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | What the Collector stopped, so nothing wrong is saved | 17 | 87 | 407 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 119 | 439 | 298 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.ck |  | 17 | 133 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 140 | 16 | 21 | 13px/400 | 18.85px | --neg-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 140 | 16 | 16 | 13px/400 | 18.85px | --neg-text | – | – | 0px | 0px | normal |
| div |  | 43 | 140 | 343 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Another month | 43 | 140 | 343 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | JM_Flexicap.xlsx says 30 November 2026. We need 31 December. | 43 | 159 | 343 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 183 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 190 | 16 | 21 | 13px/400 | 18.85px | --ui-text-muted | – | – | 0px | 0px | normal |
| svg |  | 17 | 190 | 16 | 16 | 13px/400 | 18.85px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 43 | 190 | 301 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Same file again | 43 | 190 | 301 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | JM_Flexicap (1).xlsx is identical to the file above. Skipped. | 43 | 209 | 301 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 234 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 241 | 16 | 21 | 13px/400 | 18.85px | --ui-text-muted | – | – | 0px | 0px | normal |
| svg |  | 17 | 241 | 16 | 16 | 13px/400 | 18.85px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 43 | 241 | 327 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | Not from JM's site | 43 | 241 | 327 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | statement.pdf came from another website. Not read, not sent. | 43 | 259 | 327 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 284 | 407 | 50 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 291 | 16 | 21 | 13px/400 | 18.85px | --neg-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 291 | 16 | 16 | 13px/400 | 18.85px | --neg-text | – | – | 0px | 0px | normal |
| div |  | 43 | 291 | 295 | 36 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | No holdings table | 43 | 291 | 295 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | Notice_change_in_fund_manager.pdf looks like a notice. | 43 | 310 | 295 | 17 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.ck |  | 17 | 334 | 407 | 68 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 7px 0px | 10px |
| span |  | 17 | 341 | 16 | 21 | 13px/400 | 18.85px | --warn-text | – | – | 0px | 0px | normal |
| svg |  | 17 | 341 | 16 | 16 | 13px/400 | 18.85px | --warn-text | – | – | 0px | 0px | normal |
| div |  | 43 | 341 | 381 | 54 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div | New layout we cannot read yet | 43 | 341 | 381 | 19 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.mu2 | JM_Liquid.xlsx is kept on our server and we are alerted. No need to download it again. | 43 | 360 | 381 | 35 | 12px/400 | 17.4px | --ui-text-muted | – | – | 0px | 0px | normal |
| div.sec |  | 1 | 417 | 439 | 131 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 14px 16px | normal |
| div.hint | Open the page again and choose December 2026 in the month list. | 17 | 431 | 407 | 60 | 12.5px/400 | 18.75px | --ui-text-muted | see rules | 1px solid see rules | 10px | 10px 12px | normal |
| b | What to do | 30 | 443 | 66 | 16 | 12.5px/700 | 18.75px | --ui-text-muted | – | – | 0px | 0px | normal |
| div |  | 17 | 500 | 407 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | 8px |
| span.pb.p | Open page again | 17 | 500 | 126 | 32 | 12.5px/700 | 18.125px | --ui-on-green | --pos | 1px solid --pos | 9px | 6px 12px | normal |
| span.pb | Save the 15 good files | 151 | 500 | 155 | 32 | 12.5px/700 | 18.125px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 6px 12px | normal |

## Mockup a2c-5: markup, word for word

```html
<div class="app" style="width:440px;min-height:900px;display:block"><div class="spn"><div class="eh"><b>U</b>Unifolio Collector<span class="env">Staging</span></div><div class="sec"><div style="font-weight:700;font-size:15px">JM Financial · holdings</div><div class="mu2">What the Collector stopped, so nothing wrong is saved</div></div><div class="sec"><div class="ck"><span style="color:var(--neg-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"></path></svg></span><div><div style="font-weight:700">Another month</div><div class="mu2">JM_Flexicap.xlsx says 30 November 2026. We need 31 December.</div></div></div><div class="ck"><span style="color:var(--ui-text-muted)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path></svg></span><div><div style="font-weight:700">Same file again</div><div class="mu2">JM_Flexicap (1).xlsx is identical to the file above. Skipped.</div></div></div><div class="ck"><span style="color:var(--ui-text-muted)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path></svg></span><div><div style="font-weight:700">Not from JM's site</div><div class="mu2">statement.pdf came from another website. Not read, not sent.</div></div></div><div class="ck"><span style="color:var(--neg-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"></path></svg></span><div><div style="font-weight:700">No holdings table</div><div class="mu2">Notice_change_in_fund_manager.pdf looks like a notice.</div></div></div><div class="ck"><span style="color:var(--warn-text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 2 20h20z"></path><path d="M12 10v4M12 17h.01"></path></svg></span><div><div style="font-weight:700">New layout we cannot read yet</div><div class="mu2">JM_Liquid.xlsx is kept on our server and we are alerted. No need to download it again.</div></div></div></div><div class="sec"><div class="hint" style="margin-top:0"><b>What to do</b><br>Open the page again and choose December 2026 in the month list.</div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="pb p">Open page again</span><span class="pb">Save the 15 good files</span></div></div></div></div>
```
