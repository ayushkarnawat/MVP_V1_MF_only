# Mira: Front End Packets (Antigravity)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Antigravity writes code and tests with file tools only; Claude runs, checks the look and commits.

**Goal:** Every Mira screen, looking exactly like the approved pictures.

**Architecture:** One feature folder, `frontend/src/features/mira/`, loaded only when first opened. Screens are React versions of ready-made markup, styled by one ready-made CSS file. A hidden gallery page shows every approved state from fixtures, so a program can compare each one with the approved measurements before the server exists.

**Tech Stack:** React, TypeScript, Vite, Vitest, Testing Library, Radix Dialog (installed). One new package, in F8 only, after the owner's yes.

**Spec:** `Docs/orchestration/2026-12-26-mira-ai-plan-v2.html`. The look: `Docs/orchestration/mira-reference/` (read its README first).

## Global Constraints

- **What wins:** the markup in this packet, then `mira.css`, then the pictures, then your own judgement. **Do not redesign, add, rename, merge or "improve" anything.** If something is not shown, leave it out and say so in the report.
- **Same tags, same classes, same nesting, same order, same texts** as the markup, letter for letter, with its `·`, `’`, `“ ”`, `−` and `₹`. The checking program compares them one by one. A wrapper `div` that is not in the markup is a mistake. Leave out only what belongs to the plan page: parts with class `mira-off` or `mira-again`, and `onsubmit`, `tabindex="-1"` and `readonly` on controls that work in the app.
- `mira.css` and `mira-app.css` are copied into `features/mira/` as they are. No other styling: no Tailwind classes, no inline style except the values the markup itself has inline. If a value seems wrong, report it.
- Light and dark both come from the CSS. Never write a colour.
- Every screen named under **Screens** becomes one gallery case with the same name, in `features/mira/fixtures/<name>.ts`, typed by `types.ts` (the Contracts). Texts in a fixture come from the markup.
- Real texts come from the server in the user's language. The few fixed ones (buttons, labels, errors) live in `copy.ts`, each in `en` and `hi`; Hindi is given in the packet or marked `TODO_HI` for Claude, never made up.
- Money and dates arrive ready to show. Never add, subtract or round on the client. `bar` and chart points are only for drawing.
- Server text is shown as text. No `dangerouslySetInnerHTML`. `**bold**` in a sentence becomes `<b>` through `BoldText`.
- Mira makes no sound unless a voice chat is open or "Read aloud" was tapped. No analytics call carries a question, an amount or a name.
- Keyboard: every control reachable, `Esc` closes the top layer and gives focus back. New answers go to one `aria-live="polite"` region. Charts carry their `plain` text.
- `prefers-reduced-motion`: everything appears at once.
- Existing pages keep their look and words. You add only `data-mira-card` names and swap the "coming soon" dialog.
- **File tools only: no shell, no npm, no tests, no git.** Touch only the files the packet names. No new package.
- Tests: Vitest beside each part. `// [RF]` marks the ones that pin the Review Focus.
- Also read `Docs/orchestration/ui-common-rules-antigravity.md`. Report in 10 lines, in one code block.

**How Claude checks each packet:** types, lint and tests in WSL; then for each screen `python Docs/orchestration/mira-reference/check_look.py <name> "http://localhost:5199/__mira?case=<name>"`, which must say `0 differences`; then one overview picture in light and one in dark next to the approved ones; then phone width 390 against the `phone-…` pictures. A packet is not done with a difference left.

## Review Focus

See the master plan. For the screens, pinned by `// [RF]` tests: a double tap on yes (F7); a reply that never comes or breaks off half way (F1); a fund name of 90 letters and an amount of ₹99,99,99,999 (F2); a block type this version does not know (F2); the family selector changed while Mira is answering (F1).

---

## Packet F1: The panel, the gallery and every door into Mira

**Files:** Create in `frontend/src/features/mira/`: `index.ts` (lazy exports), `types.ts` (the Contracts, copied whole), `miraApi.ts`, `MiraProvider.tsx`, `MiraPanel.tsx`, `PanelHeader.tsx`, `Composer.tsx`, `ContextChips.tsx`, `StartView.tsx`, `StepsLine.tsx`, `Highlight.tsx`, `Toast.tsx`, `BoldText.tsx`, `Icons.tsx`, `copy.ts`, `cards.ts`, `mira.css`, `mira-app.css`, `gallery/{Gallery.tsx,cases.ts}`, `fixtures/{m1,m2}.ts`, and tests. Modify: the router (route `/__mira`, only when `import.meta.env.DEV`), `shell/layout/TopBar.tsx`, `shell/index.ts`, `features/home/HomePage.tsx`, `features/mutual-funds/frame/MutualFundsFrame.tsx`, `features/mutual-funds/overview/OverviewPage.tsx`, `features/individual-fund/insights/SmartInsightsCards.tsx`, `features/planning/PlanningPage.tsx`, the shell's page wrapper (`data-mira-page`), the mobile shell's top bar. Delete `shell/mira/MiraComingSoonDialog.tsx` and its test when nothing uses it.

**Screens:** m1, m2
**Pictures:** phone-screens-1, phone-screens-7

**Interfaces:** Produces:

```ts
export function useMira(): { status: MiraStatus | null; openMira(o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string }): void; close(): void; isOpen: boolean };
export const askMira: (body: TurnIn, h: { onStep(text: string): void; signal: AbortSignal }) => Promise<Turn>;   // stream, falls back to plain JSON
export interface GalleryCase { name: string; page?: string; chips: Chip[]; turns: Turn[]; briefing?: Briefing; sheet?: WideSheet; job?: Job; marks?: Mark[]; toast?: Toast }
export type Mark = { kind: "lit" | "pointer" | "circle" | "fill"; box: [number, number, number, number]; label?: string };
```

**Behaviour**
- Ask Mira in the top bar opens the panel (440 px, 12 px from the edges); the button hides while it is open. Under 768 px it fills the screen; between 768 and 1279 it lies over the page; from 1280 the page narrows by 464 px.
- Doors: Home "Understand today's change" opens with that question asked. Overview "Analyse with Mira" and the fund page's "Ask Mira a follow-up" pass their page, fund and card. Planning passes the scenario.
- `status` 404 (`not_enabled`): the button shows today's "coming soon" words in a small `Toast`, nothing else. `consent_needed`: the consent view (F12); until F12, a sentence and a link to Data & privacy.
- `StartView` is m2: greeting, "Your week" from the last briefing (hidden when there is none), questions for this page.
- `mode: "quick"` shows the quick-mode line of `phone-screens-7` above the box, nothing else changes. An empty portfolio or an import still running is a normal reply from the server.
- `Composer`: 500 characters, the count appears from 450; Enter sends, Shift+Enter a new line; while Mira answers, the send button is Stop. `StepsLine` shows the server's steps, never typing dots alone.
- Changing the family selector starts a new conversation and says so in one line.
- `Highlight` outlines the element with that `data-mira-card` and scrolls it into view; it goes when the next question starts.
- The gallery puts `<div class="mira-shot"><div class="mira-stage">` around a case (add `mira-live` for names starting `live-`), and `Mark`s at their given boxes. In the app the wrapper is `<div class="mira-shot mira-app"><div class="mira-stage">` in a portal on `body`.

- [ ] **Step 1: Write the tests**

```tsx
it("opens from the top bar, hides the button, gives focus back on Esc")
it("opens from all five doors with their page and card")
it("shows each step, then the answer, and announces the answer once")
it("a stream that stops half way shows one line and a Try again button")      // [RF]
it("no reply for 20 seconds shows the same line")                             // [RF]
it("switching the family member drops the running answer")                    // [RF]
it("not_enabled keeps today's words"); it("the gallery route is missing in a production build")
it("every name in cards.ts is on a page")                                     // reads the source files
it("no import of MiraComingSoonDialog is left")
```
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks above, commit `feat(mira-ui): panel and gallery`.

## Packet F2: The answer blocks and the receipt

**Files:** Create `AnswerBlocks.tsx`, `blocks/{Sentence,Figure,Rows,Chart,Quote,Missing,NextRow}.tsx`, `blocks/charts/{Waterfall,Split,Lots,Compare,Line,Sure}.tsx`, `ReceiptSheet.tsx`, `Feedback.tsx`, fixtures, tests.

**Screens:** m3, m4, m5, m6, m7, m8, m9
**Pictures:** phone-screens-2, phone-screens-6, phone-screens-7

**Which block draws which markup**

| Block | Markup |
|---|---|
| `sentence` | `p` (`small` → `p.mira-sm`) |
| `figure` | `div.mira-num` (`up` adds `mira-p`), caption in the `p` before it |
| `rows` `facts` / `lines` / `bars` / `overlap` | `div.mira-fact` (m4) / `div.mira-ln`, last one `mira-t` (m5) / `div.mira-fr` (m3) / `div.mira-ovb` (m8) |
| `rows` `table` / `checks` / `steps` / `timeline` / `cards` / `fields` / `opposite` | `div.mira-tb` (n6) / `div.mira-cl` with `mira-ck` (x1) / `div.mira-stps` (j1) / `ol.mira-tl` (k2) / `div.mira-sg` (k4) / `div.mira-edt` (j4) / `div.mira-opp` (x2) |
| `chart` `waterfall` / `split` / `lots` / `compare` / `sure` | the `svg` in m3 / `div.mira-alw` / `div.mira-lots` / `div.mira-hb` / `div.mira-sure` |
| `quote` | `div.mira-qt` (note), `div.mira-docu` (paper) |
| `missing` | `div.mira-miss` |
| `next` | `div.mira-foot` with `span.mira-chk` (foot), `div.mira-lgb` (pills). `primary` adds `mira-s` |

**Behaviour**
- Tabs in m3 (Family, Rohan, Papa, Meera) ask the same question for that person; the old figures stay until the new ones come.
- The slider in m6 sends the same what-if 300 ms after the last move, cancels the older call, and never works a figure out itself.
- "Show the working" opens `ReceiptSheet` over the panel: formula in words, inputs, dates, rule version, what was left out, "Newer data is available", Save as PDF.
- `Feedback`: helpful or not, then up to four fixed reasons. It never blocks the next question.
- An unknown block type shows its `plain` text.

- [ ] **Step 1: Write the tests**

```tsx
it.each(CASES)("%s has the same tags, classes and texts as its markup file")     // reads mira-reference/markup
it("unknown block shows plain text")                                            // [RF]
it("long fund name wraps and ₹99,99,99,999 does not push the row out")          // [RF]
it("only the last slider move is shown"); it("server text with <b> shows as text")
it("every chart has its plain text"); it("receipt opens, traps focus and closes to the same button")
```
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F3: Mira thinks: the pop-up, the detective, conversation, suggestions

**Files:** Create `BriefingPopup.tsx`, `BriefingCard.tsx`, `Talk.tsx`, `KnowsAboutYou.tsx`, fixtures, tests. Modify `features/home/HomePage.tsx` (one card).

**Screens:** k1, k2, k3, k4, k5, k6, k7, k8, live-open-away-long, live-open-why, live-open-what-to-do
**Pictures:** phone-live-open, phone-screens-4

**Behaviour** (`behaviour/openlive.js` shows it)
- The pop-up drops in on Home, under Ask Mira, 600 ms after the page is ready, once a visit, only when `GET /mira/briefing` has one. **It never makes a sound and never takes the focus.** `role="status"`. It does not appear while a dialog is open.
- "What should I do?" and "How do you know?" open the panel with the briefing on top and the answer below. "Talk about it" opens the panel with the cursor in the box. "Not useful" closes it and shows "Noted. Less like this." The cross only closes it.
- k2's steps appear one by one, 380 ms apart, as they arrive.
- k3 is a conversation: `p.mira-me`, `p.mira-mi`, a quoted note inside. Figures show first, words after; words never appear before the server has checked them.
- k6: Right, Change, Forget act at once and can be undone from the toast.
- `test_version` true: the header says "AI, test version" (k7, k8). Suggestions carry "Makes sense" and "Does not".
- The Home card shows the last briefing for the rest of the day.

- [ ] **Step 1: Write the tests:** the markup comparison for each case, and: `shows once a visit, not again after a reload`; `does not take focus or play sound`; `204 shows nothing`; `two quick taps ask once`; `a failed check shows the figures without words`; `k5 has no recommendation words beside the list`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F4: 1,000 lives

**Files:** Create `lives/{LivesView,Dots,GoalPicker,LivesPanel,AllGoals,OneLife,OwnGoal}.tsx`, `livesApi.ts`, fixtures, tests.

**Screens:** live-lives-college, live-lives-one-life, live-lives-retirement, live-lives-all, live-lives-own-ask, live-lives-own-card
**Pictures:** phone-live-lives

**Behaviour** (`behaviour/deepdemo.js`: `place`, `paint`, `move`, `tell` show the drawing; **do not copy its sums**, all figures come from `POST /mira/lives`)
- The card with the dots lies where Home's wealth chart is (`div.mira-crd`), the sliders in the panel. Dots are drawn on a canvas, 670 × 360, double density, green for reached and grey for not, moving to a new place in 520 ms.
- A tap or arrow keys choose a dot, and `POST /mira/lives/one` tells its story. "An unlucky life", "A middling life", "A lucky life" choose one for you.
- "+ Your own" asks "What are you saving for?", reads the sentence through the server, and shows the card to correct (cost today, when, cost by then) before anything is added.
- All together: a tick and an earlier/later step for each goal; college has no step. "Try that" applies "What helps most".
- Sliders send 250 ms after the last move; the old dots stay, slightly faded, until the new ones come.
- The canvas has a text version: the three tiles and one sentence.

- [ ] **Step 1: Write the tests:** markup comparison for each case (canvas left out), and: `1,000 dots are drawn from the columns`; `keyboard walks the dots`; `goal that cannot move has no step`; `not enough history shows the missing block and no dots`; `an own goal is not added before yes`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F5: The you who did nothing, and family against itself

**Files:** Create `WideSheet.tsx` (header, `mira-wl`, `mira-wr`, on Radix Dialog), `charts/TwoLines.tsx`, `SecondYou.tsx`, fixtures, tests.

**Screens:** x1, x2

**Interfaces:** Produces `WideSheetView({ sheet, onDo, onField, onSlider, onClose })`, used by F7, F8 and F9. It draws `left` and `right` with `AnswerBlocks`.

**Behaviour:** x1 opens only from a question or a button, never by itself. "Show all 14" lists every decision, good ones too. x2 is a normal turn; "You are both right" sends the reaction and the turn folds to one line. "Write to Papa" shows a draft to copy; Mira sends nothing. On a phone the sheet fills the screen, left part first.

- [ ] **Step 1: Write the tests:** markup comparison, and: `focus stays inside and returns`; `Esc closes only the sheet`; `the two lines are told apart without colour` (dashed and solid, both named).
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F6: Circle to ask

**Files:** Create `circle/{CircleLayer.tsx,pick.ts,RangeHandles.tsx}`, fixtures, tests. Modify the ten charts of task C9, each with one `<CircleLayer chart="…" series={…} toX={…} />`: `components/ui/charts/line-area-chart.tsx`, `features/history/HistoryChart.tsx`, `features/real-estate/RealEstateGrowthChart.tsx`, and the others named in the run note.

**Screens:** n4, live-circle-start, live-circle-circled, live-circle-handles
**Pictures:** phone-phonesnew-2, phone-live-circle

**Interfaces:** Produces `pickRange(shape: [number, number][], series: { key: string; points: { x: number; y: number; at: string }[] }[]): { series: string; from: string; to: string } | { ask: string[] }`. The line with most of its points inside the shape wins; if the second has over 80% of the first, ask which.

**Behaviour:** The layer sleeps until the small button on the chart is pressed (T2's picture `ci1`), a long press on a phone, or `C` on the focused chart. "Circle one for me" picks the biggest move. Draw, tap two points, or use arrow keys with Shift. After an answer, the two sliders in the panel and two handles on the chart move either end. Scrolling the page with a finger still works when the layer sleeps. `behaviour/demos.js` shows the drawing.

- [ ] **Step 1: Write the tests:** markup comparison, and: `picks the right line among three close ones` (the 30 sample circles in the packet's fixture); `close call asks which line`; `circle outside the lines says so`; `keyboard gives the same range`; `chart behaves as before when asleep` (its own tests pass unchanged).
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F7: Hand it over: jobs, the drawer, just say it, Undo

**Files:** Create `jobs/{JobCard,Drawer,PaperTile,FieldsCard,SafePassword,DropAnywhere,Activity}.tsx`, `jobsApi.ts`, fixtures, tests. Create `frontend/public/manifest.webmanifest` (Android Share menu; link it in `index.html`), the shell (drop area).

**Screens:** j1, j2, j3, j4, live-drawer-start, live-drawer-sorted, live-drawer-done, live-say-card, live-say-saved
**Pictures:** phone-live-drawer, phone-live-say

**Behaviour**
- Files can be dropped anywhere while Mira is open, chosen, or shared from Android. One file goes to the panel (j1), two or more open the drawer sheet.
- In the drawer each paper flies to its place as the server names it, 260 ms apart (`behaviour/demo2.js`). "Nothing is saved until you say yes" stays in the header. A paper with a question shows its choices.
- `SafePassword` is a separate box outside the message list, `type="password"`, `autocomplete="off"`. Its value goes only to `PATCH /mira/jobs/{id}`, and is wiped after sending, on close and on error.
- j4: every field can be tapped and changed with the control for its kind; the unsure one is marked (`mira-w`) and named in the yellow box. Yes is off while something is missing.
- Yes: the button locks at the first tap and shows the running step. `changed` shows the new preview with "Something changed since. Please look again."
- Done: the toast with Undo for 10 seconds; Activity keeps Undo afterwards. Closing the page during a job is safe: `GET /mira/jobs` brings it back.
- Activity uses T2's picture `act1`.

- [ ] **Step 1: Write the tests:** markup comparison, and: `two taps on yes send one request` `// [RF]`; `yes after a lost connection asks for the job before sending again` `// [RF]`; `password is not in state, storage, messages or errors after sending`; `wrong password asks again`; `21 files says 20 at most`; `drop on another page while Mira is closed does nothing`; `undo shows what came back`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F8: Check an order, the month, why they do not match, pictures

**Files:** Create `sheets/{OrderCheck,MonthView,CompareApps}.tsx`, `pictures/{PictureReader.tsx,readWorker.ts,CheckTable.tsx}`, fixtures, tests. Modify `package.json` (PaddleOCR's browser package and its runtime, exact versions in the run note, **only after the owner's yes**).

**Screens:** j6, j10, j11, n6, live-check-sell, live-check-buy, live-check-sip, live-check-payment
**Pictures:** phone-live-check

**Behaviour**
- A picture is read on the device, in a worker, loaded only when someone adds the first picture, from our own site. "Read on this device" shows only when that is true. If it cannot run, ask before sending the picture to the server.
- Only the words and their places are sent. PAN, card and account numbers are masked before that. Hidden photo details never leave.
- j10: every box on the left can be tapped and corrected; the right side checks again. The payment picture shows no digits.
- j11: the days are buttons; a day filters the list. Arrows change the month. "Add a payment" opens the fields card of F7.
- n6: unclear cells are marked and must be confirmed one by one.

- [ ] **Step 1: Write the tests:** markup comparison, and: `the reader is not in the first download` (build check by Claude); `no request holds the picture`; `card and PAN digits are masked before sending`; `yes is off while a cell is unclear`; `correcting the fund checks again`; `a month without payments`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, the same 24 made-up pictures as in the laptop test, commit.

## Packet F9: Pitch Check and the Promise Book

**Files:** Create `pitch/{PitchCheck,Claims,WhatYouWereTold}.tsx`, `promises/PromiseBook.tsx`, fixtures, tests. Modify the router (`/vault/promises`), the Vault page (one link).

**Screens:** n1, n2, n3, live-pitch-result
**Pictures:** phone-phonesnew-3, phone-live-pitch

**Behaviour:** Paste, photo, PDF or own words. Claims are marked in the text (`mark`) with numbers that match the checks. The slider and the five in the live screen send `PATCH /mira/pitches/{id}` 300 ms after the last move. "Save to Promise Book" is one tap with a toast. The book lists promises on the left and one on the right; `differs` shows the two texts side by side with the page number, and the countdown only when `return_by` comes. "Copy the 4 questions" copies. "Draft a message to the insurer" shows a text to copy. Mira sends nothing.

- [ ] **Step 1: Write the tests:** markup comparison, and: `a mark and its check have the same number`; `overlapping claims do not break the text`; `no verdict word in copy.ts`; `pitch text with HTML shows as text`; `no countdown without a date`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F10: Show me where

**Files:** Create `pointer/{Pointer.tsx,path.ts}`, fixtures, tests. Modify the pages in `cards.ts` that still miss their `data-mira-card`.

**Screens:** j5, live-say-take-me-there

**Behaviour:** `Do.open` goes to the page, waits up to 5 seconds for the card, scrolls to it, draws the dashed path and moves the pointer in 900 ms, then outlines the real button. The user presses it, or says "go": then Mira presses only links and tabs, never a button that saves, deletes, consents or signs (`data-mira-go="no"` or `type="submit"` stops it). The path follows a resize and goes at the first click.

- [ ] **Step 1: Write the tests:** markup comparison, and: `a missing card says where to look in words`; `"go" never presses a submit button`; `every name in cards.ts exists on its page`; `reduced motion shows the outline at once`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F11: English or Hindi, and voice

**Files:** Create `LanguageMenu.tsx`, `voice/{TalkButton,Heard,VoiceChat,recorder.ts,speak.ts}.tsx`, fixtures, tests. Modify `index.html` or the font file (Noto Sans Devanagari, 500 and 600, only for Devanagari letters, loaded with the menu), Profile (language).

**Screens:** j12, live-lang-english, live-lang-hindi, n5
**Pictures:** phone-phonesnew-1, phone-live-lang

**Behaviour**
- The menu sits in the panel's header. A change redraws fixed texts at once and asks the server for the last answer in the other language. Amounts and fund names stay.
- `TalkButton`: hold to talk, or press once to start and once to stop. 30 seconds at most. n5 shows what was heard as chips that can be corrected; the question goes only after 1.5 seconds without a tap, or at once with Enter. **The answer is written, silent.**
- `VoiceChat` (T2's picture `vc1`) opens only from its own button, is the only place that speaks by itself, shows "Voice is on", and is silent the moment it closes, the page changes or the tab hides.
- "Read aloud" ("Bolkar sunao") uses the device's own voice for that language only if it works offline (`localService`), else `POST /mira/speak`.
- The microphone is asked for at the first press, never before.

- [ ] **Step 1: Write the tests:** markup comparison, and: `no sound outside a voice chat` (speak is never called in any other case); `closing stops the sound at once`; `microphone refused shows how to type`; `31st second stops the recording`; `every key in copy.ts has both languages`; `a correction before sending changes the question`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, commit.

## Packet F12: Settings, consent, saved chats, Admin

**Files:** Create `settings/{MiraSettings,Memories,SavedChats,Reminders}.tsx`, `ConsentView.tsx`, `frontend/src/admin/features/mira/{MiraAdminPage.tsx,miraAdminApi.ts,copy.ts}`, fixtures, tests. Modify the Data & privacy page (one card), `admin/lib/adminNav.ts`, `admin/AdminApp.tsx`.

**Screens:** m10, m11
**Pictures:** phone-screens-3, phone-screens-5

**Behaviour**
- m10 is one card in Data & privacy. Every switch saves at once and says so; turning "Mira may read" off asks once, and names what is deleted.
- `ConsentView` (T2's `co1`) is what the panel shows until the user agrees. Journal and Vault are separate and off. No box is ticked beforehand. Wording from T3, letter for letter.
- `SavedChats` (T2's `sc1`): off by default; 30, 90 or 365 days; delete one or all.
- m11 uses today's admin parts (`frontend/src/admin/ui/`). Switches ask before turning anything on. A second tab shows the suggestions record of A10. No question text anywhere.

- [ ] **Step 1: Write the tests:** markup comparison, and: `nothing is ticked beforehand`; `a failed save puts the switch back`; `admin shows "under 5" as text`; `testers are chosen from a list, never typed as an email`.
- [ ] **Step 2: Build it.** **Step 3 (Claude):** checks, then the whole gallery in light and dark, 390 and 1440 px, by keyboard, commit.
