# Packet U6: The Collector tab

**Worker:** Antigravity (front end only). **Folder:** `C:\Users\Dell\ag-amc-3`. **Branch:** `ag/amc-u6`. **Base:** `batch/amc-r3-int`.

**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.

Open these pictures first (light, then dark):

- `Docs/orchestration/amc-mockups/a2c-1.png` and `a2c-1.dark.png`

**Task:** build the content of the Collector tab: this browser's state, what connecting does, and the table of browsers.

**Files you may create,** all in `frontend/src/admin/features/pipelines/`: `CollectorDevices.tsx`, `collector.css`, `connectCollector.ts`, `panel/copy/U6.ts`. **Change nothing else.** Types: `panel/types.ts`. Sample data for tests: `collectors` in `panel/fixtures/index.ts`.

**Rules**
- Real `button`, `table` and `dialog` elements; every control reachable by keyboard with a visible focus ring; a state is always said in words, never by colour alone.
- Use the live Admin parts where they fit the drawing: `AdminShell`, `Segmented`, `DataTable`, `Banner`, `Chip`, `adminUi.css`. The sidebar and the top bar are live; draw only the content.
- Data and callbacks come in as props; nothing is fetched here. Dates and times are shown in India time. "Today" comes in as a prop.
- All strings live in the packet's own `copy` file as functions of data. No sample word in any component file.
- **Font:** the one the Admin site already has. Set no `font-family` for text (it is inherited); titles drawn in DM Sans use `var(--font-display)`. Load no font.
- Never add wording, helper text, buttons or tooltips. No new dependency. No git commands.

**Produces:** `CollectorDevices({ browser, devices, today, onConnect, onRevoke })` with `browser: { state: "not_installed" | "installed" | "connected" | "expired"; expires_at: string | null }`; `connectCollector(extensionId: string, payload: { base: string; key: string; name: string }): Promise<"connected" | "not_installed">`, using `chrome.runtime.sendMessage`.

**Copy**

| Mockup text | Built as |
|---|---|
| Collector / The Chrome extension that sends the files you download. It never reads anything else. | same |
| This browser / The Collector is installed. It is not connected yet. / Connect this browser | same |
| What connecting does. Gives this browser its own key. The key can read the due list and send files. It cannot see users, portfolios or other Admin pages. It ends after 90 days, or when you revoke it here. | same |
| Browser, Connected, Last used, Files this month | same |
| Work laptop · Unifolio data profile / 5 Feb / Today 10:42 / 62 files / Revoke | from the row |
| –, Revoked 1 Feb | never used; revoked |

**Approved words for the states without a drawing**

| Case | Words |
|---|---|
| Key expired or revoked | This browser is no longer connected. · Connect again |
| Collector not installed | The Collector is not installed in this browser. |
| Collector connected | This browser is connected until {d Mon YYYY}. |
| Revoke, question | Disconnect {name}? · Revoke · Cancel |

**Behaviour the tests check:** the four states of "This browser"; the key is never shown, stored or logged; Revoke asks once in a small dialog and calls `onRevoke(device)` once; a revoked browser shows its date and no button.

**Test ids:** `amc-connect`, `amc-connect-state`, `amc-device-row`, `amc-revoke`.

**Tests:** `frontend/src/admin/features/pipelines/U6.test.tsx`. Never edit them.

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
.app .h3{font-family:'DM Sans',sans-serif;font-size:15px;font-weight:600;line-height:1.3}
.app .mu{color:var(--ui-text-muted)}
.app .sm{font-size:12.5px}
.app .b6{font-weight:600}
.app .chip{display:inline-flex;align-items:center;gap:4px;border-radius:99px;padding:2px 10px;font-size:12px;font-weight:600;white-space:nowrap}
.app .k-w{background:var(--warn-bg);color:var(--warn-text)}
.app .btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;height:40px;padding:0 16px;border-radius:10px;font-weight:600;font-size:14px;background:var(--pos);color:var(--ui-on-green);white-space:nowrap;border:1px solid var(--pos)}
.app .btn.o{background:var(--ui-elevated);color:var(--ui-text);border-color:var(--ui-disabled-border)}
.app .btn.s{height:32px;padding:0 12px;font-size:13px;border-radius:9px}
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
.app .ban{display:flex;gap:10px;align-items:flex-start;border-radius:12px;padding:12px 14px;font-size:13px;line-height:1.45}
.app .b-i{background:var(--info-bg);border:1px solid var(--info-border);color:var(--ui-text)}
.app .b-i svg{color:var(--info-text)}
.app .sbo .ni{font-size:13.5px}
.app{width:1440px;min-height:900px;display:flex;position:relative;background:var(--ui-page);color:var(--ui-text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.45;text-align:left;overflow:hidden}
```

## Mockup a2c-1: every element, measured

Pixels from the left and top of the page. Font is size/weight.

| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| div.app |  | 0 | 0 | 1440 | 900 | 14px/400 | 20.3px | --ui-text | --ui-page | – | 0px | 0px | normal |
| div.mc |  | 224 | 0 | 1216 | 900 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| header.tb |  | 224 | 0 | 1216 | 81 | 14px/400 | 20.3px | --ui-text | --ui-card | – | 0px | 20px 24px | 12px |
| div.seg |  | 248 | 22 | 246 | 37 | 14px/400 | 20.3px | --ui-text | --ui-card | 1px solid --ui-divider | 10px | 3px | 2px |
| span | This month | 252 | 26 | 90 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span | History | 344 | 26 | 67 | 29 | 13px/500 | 18.85px | --ui-text-muted | – | – | 8px | 5px 12px | normal |
| span.on | Collector | 413 | 26 | 77 | 29 | 13px/600 | 18.85px | --ui-text | --ui-elevated | – | 8px | 5px 12px | normal |
| span.ob.sel | December 2026 files | 506 | 20 | 300 | 40 | 14px/500 | 20.3px | --ui-text | --ui-card | 1px solid --ui-disabled-border | 12px | 0px 14px | 7px |
| svg |  | 521 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| svg |  | 775 | 32 | 16 | 16 | 14px/500 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.pg |  | 224 | 81 | 1216 | 819 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 24px | normal |
| div.ph |  | 248 | 105 | 1168 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | 16px |
| div |  | 248 | 105 | 530 | 58 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| h1 | Collector | 248 | 105 | 530 | 30 | 24px/600 | 30px | --ui-text | – | – | 0px | 0px | normal |
| div.sub | The Chrome extension that sends the files you download. It never reads anything else. | 248 | 143 | 530 | 20 | 14px/400 | 20.3px | --shell-text-body | – | – | 0px | 0px | normal |
| div.cd |  | 248 | 187 | 1168 | 82 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 20px | 16px |
| span |  | 269 | 214 | 22 | 27 | 14px/400 | 20.3px | --pos-text | – | – | 0px | 0px | normal |
| svg |  | 269 | 214 | 22 | 22 | 14px/400 | 20.3px | --pos-text | – | – | 0px | 0px | normal |
| div |  | 307 | 208 | 899 | 40 | 14px/400 | 20.3px | --ui-text | – | – | 0px | 0px | normal |
| div.h3 | This browser | 307 | 208 | 899 | 20 | 15px/600 | 19.5px | --ui-text | – | – | 0px | 0px | normal |
| div.sm.mu | The Collector is installed. It is not connected yet. | 307 | 230 | 899 | 18 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 0px | normal |
| span.btn.s | Connect this browser | 1222 | 212 | 173 | 32 | 13px/600 | 18.85px | --ui-on-green | --pos | 1px solid --pos | 9px | 0px 12px | 7px |
| svg |  | 1235 | 221 | 15 | 15 | 13px/600 | 18.85px | --ui-on-green | – | – | 0px | 0px | normal |
| div.ban.b-i |  | 248 | 285 | 1168 | 64 | 13px/400 | 18.85px | --ui-text | --info-bg | 1px solid --info-border | 12px | 12px 14px | 10px |
| svg |  | 263 | 298 | 18 | 18 | 13px/400 | 18.85px | --info-text | – | – | 0px | 0px | normal |
| div | Gives this browser its own key. The key can read the due list and send files. It cannot see users, portfolios or other Admin pages. It ends after 90 days, or when you revoke it here. | 291 | 298 | 1110 | 38 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| b | What connecting does. | 291 | 298 | 140 | 17 | 13px/700 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| div.cd |  | 248 | 365 | 1168 | 202 | 14px/400 | 20.3px | --ui-text | --ui-elevated | 1px solid --ui-divider | 14px | 0px | normal |
| table |  | 249 | 366 | 1166 | 200 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| thead |  | 249 | 366 | 1166 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 366 | 1166 | 32 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| th | Browser | 249 | 366 | 432 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px 8px 20px | normal |
| th | Connected | 681 | 366 | 163 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th | Last used | 844 | 366 | 157 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th.r | Files this month | 1001 | 366 | 229 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| th |  | 1230 | 366 | 185 | 32 | 11px/600 | 15.95px | --ui-text-muted | – | – | 0px | 8px 10px | normal |
| tbody |  | 249 | 398 | 1166 | 167 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| tr |  | 249 | 398 | 1166 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Work laptop · Unifolio data profile | 249 | 398 | 432 | 63 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm.mu | 5 Feb | 681 | 398 | 163 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Today 10:42 | 844 | 398 | 157 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td.r | 62 files | 1001 | 398 | 229 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r |  | 1230 | 398 | 185 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Revoke | 1337 | 410 | 68 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| tr |  | 249 | 461 | 1166 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Intern laptop · Unifolio data profile | 249 | 461 | 432 | 63 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm.mu | 6 Feb | 681 | 461 | 163 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td.sm.mu | Yesterday | 844 | 461 | 157 | 63 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td.r | 21 files | 1001 | 461 | 229 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r |  | 1230 | 461 | 185 | 63 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.btn.o.s | Revoke | 1337 | 473 | 68 | 32 | 13px/600 | 18.85px | --ui-text | --ui-elevated | 1px solid --ui-disabled-border | 9px | 0px 12px | 7px |
| tr |  | 249 | 524 | 1166 | 41 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 0px | normal |
| td.b6 | Old laptop | 249 | 524 | 432 | 41 | 13px/600 | 18.85px | --ui-text | – | – | 0px | 11px 10px 11px 20px | normal |
| td.sm.mu | 12 Jan | 681 | 524 | 163 | 41 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td.sm.mu | – | 844 | 524 | 157 | 41 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 11px 10px | normal |
| td.r | 0 files | 1001 | 524 | 229 | 41 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| td.r |  | 1230 | 524 | 185 | 41 | 13px/400 | 18.85px | --ui-text | – | – | 0px | 11px 10px | normal |
| span.sm.mu | Revoked 1 Feb | 1324 | 537 | 81 | 16 | 12.5px/400 | 18.125px | --ui-text-muted | – | – | 0px | 0px | normal |

## Mockup a2c-1: markup, word for word

```html
<div class="app"><!-- live sidebar --><div class="mc"><header class="tb"><div class="seg"><span class="">This month</span><span class="">History</span><span class="on">Collector</span></div><span class="ob sel" style="width:300px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M3 10h18M8 3v4M16 3v4"></path></svg>December 2026 files<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></span></header><div class="pg"><div class="ph"><div><h1>Collector</h1><div class="sub">The Chrome extension that sends the files you download. It never reads anything else.</div></div></div><div class="cd" style="display:flex;align-items:center;gap:16px;margin-bottom:16px"><span style="color:var(--pos-text)"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"></path></svg></span><div style="flex:1"><div class="h3">This browser</div><div class="sm mu" style="margin-top:2px">The Collector is installed. It is not connected yet.</div></div><span class="btn s"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"></path><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"></path></svg>Connect this browser</span></div><div class="ban b-i" style="margin-bottom:16px"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"></path></svg><div><b>What connecting does.</b> Gives this browser its own key. The key can read the due list and send files. It cannot see users, portfolios or other Admin pages. It ends after 90 days, or when you revoke it here.</div></div><div class="cd" style="padding:0"><table><thead><tr><th style="padding-left:20px">Browser</th><th>Connected</th><th>Last used</th><th class="r">Files this month</th><th></th></tr></thead><tbody><tr><td style="padding-left:20px" class="b6">Work laptop · Unifolio data profile</td><td class="sm mu">5 Feb</td><td class="sm mu">Today 10:42</td><td class="r">62 files</td><td class="r"><span class="btn o s">Revoke</span></td></tr><tr><td style="padding-left:20px" class="b6">Intern laptop · Unifolio data profile</td><td class="sm mu">6 Feb</td><td class="sm mu">Yesterday</td><td class="r">21 files</td><td class="r"><span class="btn o s">Revoke</span></td></tr><tr><td style="padding-left:20px" class="b6">Old laptop</td><td class="sm mu">12 Jan</td><td class="sm mu">–</td><td class="r">0 files</td><td class="r"><span class="sm mu">Revoked 1 Feb</span></td></tr></tbody></table></div></div></div></div>
```
