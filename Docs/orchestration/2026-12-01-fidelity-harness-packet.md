# Antigravity packet: screen-check (fidelity) harness, master plan Task M3

**Worker:** Antigravity, three lanes (A core, B cases, C cases) · **Cut from:** `batch/fe-all` (every plan's built front end merged) · **Branches:** `ag/fid-core`, `ag/fid-b`, `ag/fid-c` in clones `C:\Users\Dell\ag-fid-1`, `-2`, `-3`.
**Status:** RELEASED 1 Dec 2026. A throwaway tool: lives in `frontend/fidelity/` (outside `src/`), is never part of the release build, and is never merged to `mf-candidate`.

## 1. Goal
Claude must compare every built screen with its mockup state, light and dark, at 1440x810 (and 1280x600, 1536x730). A harness page renders each built component with the red tests' invented data, one case per mockup state, so a script can screenshot it and measure it beside the reference. Claude runs the scripts; you write the files. You cannot run anything.

## 2. The shared contract (all three lanes code against this; lane A creates it)
`frontend/fidelity/types.ts`:
```ts
import type { ReactNode } from "react";
export interface FidelityCase {
  id: string;        // "<set>/<NN>", exactly the manifest key, e.g. "NT/01", "AD/03", "OV/12"
  set: string;       // mockup set key, e.g. "NT"
  state: number;     // state number in that set
  render: () => ReactNode;   // the built component(s) with fixture data, wrapped with withApp(...)
  clicks?: string[];         // CSS selectors clicked in order after render (e.g. to open a popover, dialog or menu); the page waits ~300 ms after each click, then the screenshot is taken
}
```
`frontend/fidelity/withApp.tsx` exports `withApp(node: ReactNode, opts?: { path?: string; scope?: Partial<ScopeValue>; openImport?: () => void }): ReactNode`. It wraps `node` in a `MemoryRouter` (initial entry `opts.path ?? "/home"`), `RegistryContext.Provider` with `buildRegistry()`, and `TestScopeProvider` (all exported by `src/shell/testing.tsx`, `src/shell/registry/*`), plus any provider a component needs to render (auth context, notifications store: read the component's own test for what it mocks and provide a plain value instead of a mock). No network: every data call a component makes must be answered by the fixture (lane writes a tiny in-file stub of the `api` module's functions as that component's own test does with `vi.mock`, using plain functions that return the fixture).
Case files: `frontend/fidelity/cases/<area>.tsx`, each `export const cases: FidelityCase[] = [ ... ]`. The page auto-imports every file in `cases/` with `import.meta.glob("./cases/*.tsx", { eager: true })`.

## 3. Lane A (core), branch `ag/fid-core`, clone `C:\Users\Dell\ag-fid-1`
Create: `frontend/fidelity/{index.html, main.tsx, types.ts, withApp.tsx, vite.fidelity.config.ts, tsconfig.fidelity.json, README.md}`.
- `main.tsx`: reads `?case=<id>&theme=light|dark`; `?list=1` prints the JSON array of case ids; otherwise renders that case's `render()` inside a `div#fidelity-root` of width 1440px (the mockup canvas), after setting the app's theme exactly the way the app does it (read `frontend/src/shell/theme/` and the existing theme toggle; set the same attribute or class on `<html>`). Imports the app's global stylesheet the way `src/main.tsx` does.
- `vite.fidelity.config.ts`: `root: "fidelity"`, same `@` alias and React plugin as `frontend/vite.config.ts`, server port 5199, `fs.allow` the repo's `frontend` folder. Add NOTHING to `frontend/package.json`, `tsconfig.json` or `vite.config.ts` (the release build must not see the harness): `tsconfig.fidelity.json` is its own file.
- Also create `frontend/fidelity/capture.py` and `compare.py` (Python 3, Playwright sync API, the same style as `Docs/orchestration/mf-mockups/render.py`, whose tree format you must reuse: for every visible element `tag, class, own text, box x y w h, computed font-size, font-weight, line-height, color, background-color, border, border-radius, padding, gap`). `capture.py <base-url> <out-dir> [--case ID ...] [--themes light,dark] [--sizes 1440x810,1280x600,1536x730]` opens each case, waits until `#fidelity-root` has children and network is idle, writes `<out>/<set>/<NN>.<theme>.<WxH>.png` and `.tree.json`. `compare.py <out-dir> <mockups-dir>` pairs each case's 1440x810 tree with `<mockups-dir>/<set>/<NN>-<slug>.tree.json` (match the slug by the number prefix) and prints, per case, an exact list: element text missing or different (verbatim), font-size or weight differences, colour differences, element order, boxes off by more than 2px at 1440 (selector, expected, found). Text first, then geometry. No judgement words: only the list.
- Cases from lane A: `cases/nt.tsx` (set NT states 1, 2, 3: bell popover, notifications page, settings), `cases/fr.tsx` (sets FR and 04: Home chip and popover and update menu and slim bar, analytics pill and bar, Family Members last-statement cell, change summary dialog), `cases/fh.tsx` (sets FH and 06: Folio health page, counts, what-we-check dialog, fix drawer states, toast).

## 4. Lane B cases, branch `ag/fid-b`, clone `C:\Users\Dell\ag-fid-2`
Create only `frontend/fidelity/cases/journal.tsx` (set 02 states 1 to 13 as built: workspace, suggestions, pre-filled draft, note-this, import line, type menu, custom type, template and insert menu, review due, version history, search, first visit; NOT 14), `cases/overview.tsx` (set OV states 1 to 12) and `cases/xray.tsx` (set XR states 1 to 12 and set TP state 2). Import `FidelityCase` and `withApp` from `../types` and `../withApp` even though they are created by lane A (type errors until merged are expected). Use each component's own red-test fixture files; a state with no built component yet is skipped (list skipped states in the report).

## 5. Lane C cases, branch `ag/fid-c`, clone `C:\Users\Dell\ag-fid-3`
Create only `frontend/fidelity/cases/admin.tsx` (set AD states 1 to 18 as built: sign-in, Today, Jobs, data quality, pipelines, intake, source checks, settings, reference, flags, MF Central, users, privacy, email, content, system, audit; skip those not built), `cases/family.tsx` (sets A and AM: tile, dialog states, success step, no-statements cards, step bar, picker) and `cases/contacts.tsx` (set C states 1 to 6, plus the fund-houses view as case `C/07`). Same import rule as lane B.

## 6. Rules for every lane
- Allowed files: only the ones named for your lane. Forbidden: everything under `frontend/src/**` (never edit an app file to make a case work: report what is missing), `backend/**`, `package.json`, any `*.test.*`.
- Case data is the invented data of the fixtures (names Rahul, Priya, Asha, Arjun; fund names Alpha, Beacon, Crest; family Sharma). No real data.
- One case per mockup state, in the state's own condition (e.g. a popover case renders it open; a dialog case renders it open).
- Every case id must exist in `Docs/orchestration/mf-mockups/manifest.json` (set + number).
- Run no shell commands. Claude runs everything.

## 7. Report block
```
ANTIGRAVITY REPORT: fidelity <lane A|B|C>
Files created: <list>
Cases written: <ids>
States skipped (no built component): <ids and why>
Things the app lacked that a case needed (not edited): <list>
Open questions: <none, or list>
```


## 8. Corrections after the first real capture (1 Dec)
- A case whose state is an OPEN popover, dialog, menu, drawer or expanded panel must set `clicks` so that state is on screen (e.g. NT/01: `["[data-testid=\"mf-nt-bell\"]"]`). The screenshot must show what the mockup shows.
- `compare.py` is CASE-driven, not reference-driven (the mockup is a whole page; a case renders only the component): for every text element in the case's tree find the same text in the reference tree; report `TEXT_NOT_IN_REFERENCE` (text differs or is extra), then for matched pairs the style differences (font-size, font-weight, line-height, color, background-color, border, border-radius, padding, gap; the same box width and height within 2px). Region: the union of the matched reference elements' boxes; report `REFERENCE_TEXT_MISSING` for reference elements with own text inside that region that no case element matched. Never report reference elements outside the region.
