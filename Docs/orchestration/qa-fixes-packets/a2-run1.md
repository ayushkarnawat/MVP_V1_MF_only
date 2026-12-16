# Packet a2-run1: Consent screen, Home headline and wealth bar, Data sources page

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a2`. **Branch:** `batch/q-a2-home-gold-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** contract-b-wealth.json (Home) and contract-d-gold-stamp.json (Gold, property) in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A2-1, A2-2, A2-6.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 3: Mockup 3 · Consent screen (gold, property, Explore fit) (CHANGED) changed
Items: TX-1
Files (open them): qa-fixes-mockups/mk-3.html, mk-3.png (light), mk-3.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 3 · Consent screen (gold, property, Explore fit) (CHANGED)
- changed
- GC1 / TX-1. No emojis; clearer layout. The same copy is used for Explore fit consent. The sentences are the existing draft wording; the grey helper line under the title is new and optional.
- Raw ** marks show, and the first bullet is split into two misaligned columns. The text is still a draft.
- Before
- **Track your gold and property in Unifolio**
- - Unifolio stores the gold and property details you add what you own, quantities…
- - **Withdrawing deletes all your gold and property data immediately and permanently.**
- After
- Before you add gold or property
- Track your gold and property
- Read this once. You can withdraw at any time from Profile.
- Private to your family; stored only with your consent
- Used for your estimated values and reminders you choose
- Estimates, not valuations, not investment advice
- Never sold, never used for advertising
- Optional: mutual fund tracking is unchanged
- Withdrawing deletes this data permanently
- I agree.
- Privacy Policy
- Not now
- Agree and continue

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill w" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="padding:0;overflow:hidden;max-width:440px">
<div class="" style="padding:18px 20px">
<div class="" style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#6b7280">
<div class="" style="font-size:18px;font-weight:700;margin:4px 0 2px">
<div class="mut" style="font-size:12px;margin-bottom:6px">
<div class="" style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2">
<span class="" style="flex:none;width:30px;height:30px;border-radius:9px;background:#f3f4f6;display:grid;place-items:center">
<span class="" style="font-size:13px">
<div class="" style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2">
<span class="" style="flex:none;width:30px;height:30px;border-radius:9px;background:#f3f4f6;display:grid;place-items:center">
<span class="" style="font-size:13px">
<div class="" style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2">
<span class="" style="flex:none;width:30px;height:30px;border-radius:9px;background:#f3f4f6;display:grid;place-items:center">
<span class="" style="font-size:13px">
<div class="" style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2">
<span class="" style="flex:none;width:30px;height:30px;border-radius:9px;background:#f3f4f6;display:grid;place-items:center">
<span class="" style="font-size:13px">
<div class="" style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2">
<span class="" style="flex:none;width:30px;height:30px;border-radius:9px;background:#f3f4f6;display:grid;place-items:center">
<span class="" style="font-size:13px">
<div class="" style="display:flex;gap:12px;align-items:center;margin-top:12px;padding:10px 12px;border-radius:10px;background:#fafafa;border:1px solid #e8eaed">
<span class="" style="flex:none;width:30px;height:30px;border-radius:9px;background:#f3f4f6;display:grid;place-items:center">
<span class="" style="font-size:13px;color:#111827">
<label class="" style="display:flex;gap:10px;align-items:center;margin-top:14px;font-size:13px">
<span class="" style="width:18px;height:18px;border:2px solid #9ca3af;border-radius:5px;display:inline-block">
<div class="" style="display:flex;gap:10px;justify-content:flex-end;margin-top:14px">
<span class="btn o" style="">
<span class="btn" style="opacity:.5">


## Mockup 12: Mockup 12 · Home headline: whole number, three options (CHANGED) changed
Items: HM-1
Files (open them): qa-fixes-mockups/mk-12.html, mk-12.png (light), mk-12.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 12 · Home headline: whole number, three options (CHANGED)
- changed
- HM-1, owner item 7. Numbers are the synthetic household's: mutual funds ₹1,04,80,872 + gold ₹4,78,400 + property ₹1,80,00,000 = ₹2,89,59,272 (gold rounded to the nearest ₹100 so the rows add up)
- Today the headline is ₹1,04,80,872 (mutual funds only) while the donut says ₹2.90 Cr.
- Option A · whole numbers everywhere
- Your family's wealth
- ₹2,89,59,272
- ▲ change this month (market-priced assets only)
- Mutual funds
- ₹1,04,80,872
- Gold
- ₹4,78,400
- Real estate
- ₹1,80,00,000
- Most exact. Eight-digit numbers get wide in small tiles.
- Option B · recommended
- Your family's wealth
- ₹2,89,59,272
- ▲ change this month (market-priced assets only)
- Mutual funds
- ₹1.05 Cr
- Gold
- ₹4.78 L
- Real estate
- ₹1.80 Cr
- Whole number where it matters (headline, Gold and Real Estate main tiles); compact in small tiles; full value on hover or tap.
- Option C · compact (today's style)
- Your family's wealth
- ₹2.90 Cr
- ▲ change this month (market-priced assets only)
- Mutual funds
- ₹1.05 Cr
- Gold
- ₹4.78 L
- Real estate
- ₹1.80 Cr
- Cleanest, but rounds away about ₹41,000 on the headline.
- In every option the headline includes gold and property (today it shows mutual funds only). The "market change this month" line stays about market-priced assets and carries that label.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill w" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row3" style="">
<div class="box" style="">
<div class="lbl" style="color:#6b7280">
<div class="big" style="">
<div class="mut" style="">
<div class="seg" style="">
<i class="" style="width:36%;background:#166534">
<i class="" style="width:2%;background:#5b9a73">
<i class="" style="width:62%;background:#c3d9ca">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="note" style="">
<div class="box rec" style="border-color:#16a34a">
<div class="lbl" style="">
<div class="big" style="">
<div class="mut" style="">
<div class="seg" style="">
<i class="" style="width:36%;background:#166534">
<i class="" style="width:2%;background:#5b9a73">
<i class="" style="width:62%;background:#c3d9ca">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="note" style="">
<div class="box" style="">
<div class="lbl" style="color:#6b7280">
<div class="big" style="">
<div class="mut" style="">
<div class="seg" style="">
<i class="" style="width:36%;background:#166534">
<i class="" style="width:2%;background:#5b9a73">
<i class="" style="width:62%;background:#c3d9ca">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="note" style="">
<div class="note" style="">


## Mockup 14: Mockup 14 · Wealth by class: one bar instead of three tiles (NEW) new
Items: HM-2
Files (open them): qa-fixes-mockups/mk-14.html, mk-14.png (light), mk-14.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 14 · Wealth by class: one bar instead of three tiles (NEW)
- new
- HM-2, owner item 8. Three options
- Today:
- [Gold 1.7% of tracked wealth · ₹4.78 L of ₹2.90 Cr] [Real Estate 62.3% net of loans] [Not yet tracked: Equity, FDs]
- (donut below says Real Estate 62.4%)
- Option A · remove the strip
- The donut card below already shows every class. Gold and Real Estate rows there become clickable.
- Least clutter, but no quick glance under the headline.
- Option B · recommended
- Where your wealth sits
- ● Mutual funds
- ₹1,04,80,872 · 36.2%
- ● Gold
- ₹4,78,400 · 1.7%
- ● Real estate (net of loans)
- ₹1,80,00,000 · 62.2%
- Each row opens its page. Same numbers as the donut (one formula). Classes not tracked yet are listed in one grey line: "Direct stocks, FDs and bonds, US stocks: coming soon".
- Option C · keep three tiles, fix them
- [Gold ₹4,78,400 · 1.7%] [Real estate ₹1,80,00,000 · 62.2%] [Coming soon: direct stocks, FDs, US stocks]
- Same layout as today with whole numbers and the wrong "Equity" wording fixed.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill b" style="">
<div class="ref" style="">
<div class="box b" style="">
<span class="mut" style="">
<div class="row3" style="margin-top:12px">
<div class="box" style="">
<div class="lbl" style="color:#6b7280">
<div class="note" style="">
<div class="box rec" style="border-color:#16a34a">
<div class="lbl" style="">
<div class="seg" style="">
<i class="" style="width:36.2%;background:#166534">
<i class="" style="width:1.7%;background:#5b9a73">
<i class="" style="width:62.2%;background:#c3d9ca">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="note" style="">
<div class="box" style="">
<div class="lbl" style="color:#6b7280">
<div class="note" style="">


## Tasks (tests are written by you with file tools, then Claude runs them)

### Task A2-1: Shared consent screen (mockup 3; TX-1)
**Files:** Modify `features/assets-shared/AssetConsentScreen.tsx` (line 18 split on ": " removed); create `ConsentScreen.tsx` used by assets now and Explore fit later.
**Data:** consent text from the existing endpoint; `**` already stripped server side, and the component also strips defensively.
**States:** unchecked (agree button disabled), checked, loading, error, withdrawn.
**New wording:** the helper line "Read this once. You can withdraw at any time from Profile." (optional; the owner may drop it) and the small label "Before you add gold or property".
- [ ] Tests: `renders_bullets_without_markdown_marks`, `first_bullet_is_one_column`, `agree_disabled_until_checked`, `withdraw_warning_is_neutral_box_with_bold_text`. Expect FAIL.
- [ ] Build to mockup 3: neutral icon tiles with line icons (no emoji), neutral warning box, right-aligned buttons. Run, PASS, compare, commit.

### Task A2-2: Home headline, class bar, donut (mockups 12 and 14; HM-1, HM-2, HM-3)
**Files:** Modify the Home wealth card, the Gold/Real Estate strip, the Investments donut; create `lib/format.ts` `formatRupeesWhole`.
**Data:** Contract B fixture `contract-b-wealth.json`.
**Decision:** option B of mockup 12 (headline whole number; compact in small tiles; full value on hover) and option B of mockup 14 (one bar, three rows linking to their pages; untracked classes in one grey line "Direct stocks, FDs and bonds, US stocks: coming soon").
- [ ] Tests: `formatRupeesWhole_28959272_is_2_89_59_272`, `headline_shows_total_rupees_whole`, `class_bar_rows_match_contract_values_and_shares`, `donut_total_equals_headline`, `rows_link_to_gold_and_real_estate`, `untracked_line_lists_only_untracked`, `market_change_label_says_market_priced_assets`. Expect FAIL.
- [ ] Implement; remove the three old tiles. Run, PASS, compare 12 and 14 in light and dark, commit.

### Task A2-6: Data sources page (TX-2)
- [ ] Tests: `first_column_has_a_label_on_every_row`, `unloaded_source_says_not_yet_loaded`. Modify `DataSourcesPage.tsx` (line 50). Commit.

---

---
**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
