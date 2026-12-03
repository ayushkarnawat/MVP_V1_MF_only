# MF New Features: Owner Decisions (from the 13 batch plans)

> One list of every point the plans could not settle. Claude decided none of these. Each row gives the plan's **default** (what gets built if you say "default"), so you can answer many at once. "Plan" names the batch plan and its conflict number. Section A blocks wave 1 and comes first. Debt-plan questions (Q1 to Q44 of the debt plan) are not here and stay open there.

## A. Wave 1 blockers (answer before wave 1 starts)

| # | Decision | Default in the plan | Plan |
|---|---|---|---|
| A1 | **Answered 1 Dec: option A, `admin.unifolio.in`.** How the Admin panel is served, and its DNS name | One Caddy block on its own address serving the admin build and proxying only `/admin/api/*`; name to be given by you | P1-ad-1 C1 |
| A2 | **Answered 1 Dec: email code only for now, authenticator later (defers Q62's second factor; P1-ad-1 amended).** A small library to draw the authenticator QR code (only `pyotp` is approved) | `segno` (BSD, no dependencies); without it the screen shows the key only | P1-ad-1 C4 |
| A3 | **Answered 1 Dec: stays a table.** `job_runs` "becomes a view" (spec) | Stays a table (a view breaks the additive-migration rule for the old staging link); readers move to `last_success_at` | P1-ad-1 C2 |
| A4 | Crypto-shredding versus 7-day database backups: the wrapped key sits on the row, so a restored backup can open a deleted document | Reword the promise to "unreadable once backups older than 7 days expire"; or keep keys outside the database (more work) | P1-0a 2 |
| A5 | Who builds the monthly reminder job (10th) and the digest | P1-b (job runs daily at 10:00 and acts only on `reminders.day_of_month`); P1-0a gives the kind, digest hold and `register_relevance_check` | P1-0a 3, P1-b 10 |
| A6 | `external_ref` "unique per folio" on the date-partitioned `transactions` table | Unique index `(folio_id, external_ref, date)`, the matcher guarantees one row per id | P1-0b 2 |
| A7 | MF Central quota numbers (agreement not signed) | Placeholders in settings: 2 pulls per member per 30 days, 6 per family per month, budget year from 1 Jan, reserve 500, `budget_low` at 90% | P1-0b 6 |
| A8 | T5 "that folio's new rows are held": all of the folio's rows in that import, or only the ambiguous ones | All of them (literal reading) | P1-0b 10 |
| A9 | **Answered 1 Dec (owner: Claude's recommendation): encrypted.** Contact phone and email | Encrypted with a hash for comparison | P1-c3 |
| A10 | Contacts: where ARNs come from | `folio_facts` (spec) with the live `folios.arn_code` as fallback until P1-0b backfills | P1-c3 |
| A11 | SES feedback check | Verify the SNS signature and topic (no shared secret, no new dependency) | P1-0a 4 |
| A12 | Unsubscribe link | GET shows a confirm page; POST does it (mail scanners prefetch GET) | P1-0a 5 |
| A13 | X-Ray "By fund" view: state 12 draws a table of all funds; live Holdings has no switch | Build state 12 as drawn behind the new switch | P1-c1 1 |
| A14 | X-Ray "percentage points" heat cells and "across all funds" banner | Write % and "across your top 3 funds" (true to the numbers) | P1-c1 6, 7 |

## B. Copy and wording (one answer can cover all)

| # | Decision | Default | Plans |
|---|---|---|---|
| B1 | Gendered words in mockups ("Her last statement", "For her", "her returns"); we store no gender | Neutral: the member's name or "their" | P1-a C9, P1-b 6, P1-c1 4, P1-c2 |
| B2 | "pp" in mockups (AD state 8 `xray.change_pp`, X-Ray sector card) | % everywhere; contract key `xray.change_pct` | P1-ad-1 C5, P1-ad-2 C10, P1-c1 6 |
| B3 | Strings no mockup shows (sign-in and enrolment, Admins screen, dialogs, empties, notification texts per kind, Vault R4 replacements) | Plans mark each `NEW_`; you approve them per packet | all plans |
| B4 | A mockup shows a real mail domain (AD state 12) | Fixtures use `example.test` | P1-ad-2 C10 |
| B5 | Policy values printed in mockups ("once a day" on FR 4) | Not printed; the value lives in settings | P1-b 14 |
| B6 | What-If fixed disclaimer, with the mockup's extra "Nothing here suggests what to buy or sell." | Both sentences (owner gate before release) | P3 11 |

## C. Mockup conflicts and missing drawings

| # | Decision | Default | Plan |
|---|---|---|---|
| C1 | Notifications settings page is drawn three ways (`NT 3`, `FR 10`, `04 7`) | `NT 3` plus the reminder rows of `FR 10` | P1-b 3 |
| C2 | Folio health `06` versus `FH` (4 or 5 tiles, "Seen in" or "Source") | `FH` everywhere; `06` only for the all-good card and toast | P1-b 11 |
| C3 | Summary CAS: today's parser refuses it, yet `FH 8` and `06 4` show one | Keep refusing; those states are not reachable until you decide to accept summary files | P1-b 18 |
| C4 | What-If: no "pick a member" state in set `03` | Plainest member list, new strings | P3 13 |
| C5 | Journal: state 14 contradicts state 5 (the Q64 rethink) | Build 5 and 6 only | P1-c2 |
| C6 | Journal: Timeline, Drafts, Collections, context panel, attachments, Note drawer and top-bar button have no mockup state | Built from shell parts, new strings, fidelity gate skipped for them | P1-c2 |
| C7 | **Answered 1 Dec: build from parts already drawn; new wording approved later.** Contacts: no mockup for the fund-houses view, card menu, "Draft an email", "Note a meeting" | As above | P1-c3 |
| C8 | Admins screen (module 16) not drawn | Plain table and dialogs | P1-ad-1 C6 |
| C9 | Break-glass: roles table needs the Owner's OK; AD state 13 lets Support open it directly | Follow the roles table; grants kept as audit lines | P1-ad-2 C4 |
| C10 | Family Members page: mockup table versus live member cards | P1-a's table design; P1-b adds only the "Last statement" cell | P1-a C3, P1-b 4 |
| C11 | "Data as on" strip on every Mutual Funds tab (`FR 5`, `04 5`) | One row on every tab | P1-b 5 |
| C12 | Bell position (not drawn in `NT 1`) | 40 px button right of "+ Add data", badge capped "9+" | P1-b 7 |
| C13 | Freshness boundary: some mockup rows call 30 or 34 days differently from the 30/35 band | Follow the spec band; mockup numbers are illustrations | P1-a C7, P1-b 16 |
| C14 | Vault: every set shows R4 (connect your email), removed by Q50 | Hidden; replacement strings new | P2-b2 |
| C15 | Tax Information: no layout for income band and residency | Plainest form from the 07 state 5 parts | P2-a |
| C16 | Mockup numbers that do not add up (X-Ray 13 vs 14 changes; What-If year 2 bar) | Fixtures use computed values; named differences at the fidelity gate | P1-c1 8, P3 6 |

## D. Rules, data and scope

| # | Decision | Default | Plan |
|---|---|---|---|
| D1 | **Answered 1 Dec: (b) match silently only when the statement carries a PAN AND the name is an exact match to a manually added member who has no PAN and is not Self; every other case still asks.** People matching: a later statement that matches a manual member | (was: ask) | P1-a C1 |
| D2 | Vault forwarding: "SPF and DKIM must pass" cannot hold for forwarded mail | Require a DKIM pass from the sender's own domain | P2-b2 |
| D3 | Forwarded CAS held 24 hours; no OCR; fund-house to registrar map not yet verified | As stated; map is an Admin setting `vault.registrar_by_amc` | P2-b2 |
| D4 | Vault table names: spec `statement_*` or ledger `vault_requests` | Spec names (ledger updated) | P2-b2 |
| D5 | STT lines: the live parser drops STT and TDS lines with no units | TDS fixed in P2-a; STT stays dropped unless you say store it | P2-a |
| D6 | Tax inputs missing from the CA table: surcharge bands, STT and stamp rates, ELSS lock-in, slab choices; 15% surcharge cap does not apply to slab-taxed debt | Placeholders in the rule table, marked for the CA | P2-a |
| D7 | Inputs behind the Rs 20,940 example | CA to supply; case marked pending | P2-a |
| D8 | Loss set-off order, gifts, segregated units, earlier tax years | Not in v1; shown as "not covered" | P2-a |
| D9 | Exit load and the taxable gain (spec example does not reduce the gain by the load) | Follow the spec example; CA confirms | P3 7 |
| D10 | Exit-load list storage | `app_settings` keys `exit_load.<scheme_id>` (no table) | P3 3, P1-ad-2 |
| D11 | New columns the spec did not list: `household_members.reminders_off_at`, `folios.missing_dismissed_at`; `job_registry`/`job_executions` extras | Add them (additive) | P1-b 17, P1-ad-1 C11 |
| D12 | Per-account monthly reminder day | One global `reminders.day_of_month`, shown read-only | P1-0a 7 |
| D13 | Where "Asha has no statement yet" is raised | Monthly job; `notify_no_statement` available if you want it on add | P1-b 9 |
| D14 | Change summary "Value change" (two valuations per confirm) | Built | P1-b 8 |
| D15 | `xray_changes` notification: who fires it | Not fired in v1 | P1-c1 12 |
| D16 | Demerged and renamed stocks | Dated setting `xray.corporate_actions` | P1-c1 5 |
| D17 | Journal event thresholds the spec does not give | Settings `journal.overlap_rise_pct`, `journal.stock_line_pct`, `journal.silence_months` with plan defaults | P1-c2 |
| D18 | Journal: no category-average service; no scheme change log table; custom type colours have no tokens; five type templates not drawn | Leave those suggestions out; colours from the existing chart tokens | P1-c2 |
| D19 | Folio-health event generator for the Journal: nobody builds it | P1-b adds it after P1-c2 merges (small task) | P1-c2, P1-b |
| D20 | AMC data pipelines: AMC plan puts `/ops/*` behind customer sign-in with the registry in code; spec puts the console in Admin with the registry in data | Admin routes over the intake; registry stays in code for now | P1-ad-2 C1 |
| D21 | Not planned: re-run a failed import step, merge/unmerge members, "Update address" and "Add source" in Admin | Left out | P1-ad-2 C9, C11 |
| D22 | DPDP request due period | 30 days (setting `privacy.due_days`) | P1-ad-2 C6 |
| D23 | Contacts: dismissed suggestions as a JSON column on `users`; who receives a drafted email; phone masking | As in P1-c3 | P1-c3 |
| D24 | Directory verify queue has no "keep old value" action | Add one to P1-c3 | P1-ad-2 C3 |
| D25 | Quota answer `off` (spec: "paused for now" text; contract: flag off means no MF Central word) | No MF Central text when the flag is off | P1-b 15 |
| D26 | T15 folio check digit (open question to MF Central) | Only whitespace normalised | P1-0b 8 |

## E. Tax tab, report and Export (P2-b1, added after the first commit)

| # | Decision | Default | Plan |
|---|---|---|---|
| E1 | 07 state 2 "enter the date and cost" for unknown purchase dates: no table holds what the user enters | Link to the fund page only in v1; entry deferred | P2-b1 |
| E2 | 07 state 4 "See FY 2025-26": no rules exist before 2026-27 | Hide the link until an earlier rule year is loaded | P2-b1 |
| E3 | 07 states say "Download PDF", RX 3 says "Create report" | RX 3 (the newer, decided flow) | P2-b1 |
| E4 | Export "This tab" on Journal, What-If and Vault: RX 1 gives them no sections; no plan builds the Folio health Export section or the Contacts CSV | Those tabs export nothing in v1 | P2-b1 |
| E5 | Report layout ("ITR order" schedule under the 2025 Act) | CA reviews the printed report (gate) | P2-b1 |
| E6 | RX 3 hint banner on every visit or only the first | First visit only | P2-b1 |
| E7 | "—" for an unknown gain against the "no bare dash" rule | Show the reason sentence instead | P2-b1 |
| E8 | Journal Note button on Tax & Gains (P1-c2 hook 9) not drawn in 07 | Leave it out of v1 | P2-b1, P1-c2 |
| E9 | New strings: Vault-full line, report row menu, "Export notes" button | Marked new; you approve per packet | P2-b1 |

## Program decisions (owner, 1 Dec)

- 2 Dec (What-If wording, approved): "Whose funds do you want to test?"; "Set your tax slab to see the tax on debt fund gains."; "That's more than you can sell."; "Choose between 1 and 30 years."; "The split must add up to 100%."; "Pick up to three funds."; "Enter a return between -20% and 30%."; "Choose a family member first."; "We don't have this fund's value on 31 Jan 2018, so we can't work out the tax on these units."; "Working it out…"; "We couldn't work this out." + "Try again"; "Finish the comparison to download it." Stated limits must be checked against the plan.
- 2 Dec (Tax tab wording, approved): "{n} sales can't be counted yet."; "{fund} units were in {member}'s opening balance, so the statement has no purchase date or cost. Upload an older statement that covers the purchase."; "Loading your gains…"; "We couldn't load your gains." + "Try again".

- 2 Dec (Vault): forwarding help line "With forwarding on, it reaches your vault by itself. Otherwise, upload it here and type the same password." (transcript: "lands in"); a locked forwarded file waits 24 hours for the password, then is deleted (unlock accepts the inbox item); the three tutorial videos are made now, built by Claude.

- 2 Dec (Vault, approved): viewer caption "{member} · {registrar} · {period} · came to your forwarding address on {date}"; forwarding setup note "Older statements already in your inbox aren't forwarded by a new filter. Forward them by hand."

- 2 Dec (Vault VX/06, approved): "{file} came in at your forwarding address. The PAN in it doesn't belong to anyone in your family on Unifolio yet, and we don't know folio ••••{last 4}." No part of the PAN is shown.

- 2 Dec (Vault wording, approved): request with forwarding on "Request the statement from the registrar. When it reaches your forwarding address, we file it in your Vault."; off "Request the statement from the registrar. When it arrives in your email, upload it here."; "Remember this password for statements like this"; consent heading "Keep documents in your Vault" with the draft's points; checkbox "I agree to Unifolio storing these documents"; button "Agree and continue"; errors "That password didn't open the file. Check it and try again.", "This file is over 10 MB. Choose a smaller one.", "Your Vault is full. Delete some documents to add more.", "This document is already in your Vault.", "We couldn't upload this file. Try again.", "We couldn't create the request. Try again."

- 2 Dec: the CA has approved the tax rules and cases (owner's statement).
- 2 Dec: Vault statement reading is built against invented samples (tests/fixtures/vault); real CAMS/KFintech layouts are unproven.
- 2 Dec: release Admin without the pipelines screen (AD2-4 deferred to the AMC pipelines work).
- 2 Dec: What-If disclaimer and Vault consent use the recommended wording (Docs/orchestration/2026-12-02-vault-whatif-wording-draft.md); may change later.

- 2 Dec (Vault wording, approved): "Forwarded" replaces "Email sync"; Activity subtitle "What arrived at your forwarding address, and what happened to it."; Created-by-Unifolio line "Reports saved to your Vault appear here. Make a new one from Export in the top bar."; loading "Loading your documents…"; error "We couldn't load your Vault." with "Try again"; empty "No documents yet. Upload a statement or get one from your registrar."
- 2 Dec (privacy requests): 30-day due period (setting privacy.due_days); data export is a ZIP the admin downloads from the Admin panel.
- 2 Dec (D24): add a "keep old value" action to the contacts directory verify queue.
- 2 Dec (break-glass, per spec): 30 minutes for everyone; no 120-minute option.

- 2 Dec (Journal): a dismissed threshold card (stock exposure, small fund) does not repeat for the same subject within the same calendar quarter.
- 2 Dec (Journal): "largest market move this year" needs at least 20 trading days of the year first.
- 2 Dec (tax): equity index funds and ETFs have no tax class yet; it goes to the CA in the tax pack; the Admin override covers it meanwhile.

- 2 Dec (Vault): drop `pan_masked` from `statement_inbox_items`; a waiting statement shows the name only; no part of a PAN is stored.

- 2 Dec (tax engine gate): option (b). P2-a starts now without waiting for the debt plan's W9: fund tax class from today's category rules plus an Admin override (stored as the P2-a plan says); P2-a builds the TDS type; segregated units stay as today; the debt classifier plugs in later. This settles debt Q33 and Q34 for now. CA sign-off still gates the P2-b1 and P3 merges.

- 2 Dec (Journal, sip_changed): one SIP-changed event only when, for the same fund and folio, exactly one SIP stops and exactly one new SIP starts in the following month; every other case (including parallel SIPs) shows stopped and started separately.

- 2 Dec: a CAS arriving after a newer MF Central pull, with no new transactions, is accepted as a facts-only import when it adds missing or richer folio facts (it keeps its own date; never overrides newer status).
- 2 Dec: the Admin modules back end (P1-ad-2) starts now.

- Wave 2 red tests (P1-c2 Journal, P1-ad-2 Admin modules) start now on idle red-test lanes, before the wave 2 gate.
- Postgres-only tests run on staging. Warning borders use `--warn` (no new token). Codex prompts carry 2 to 3 low-risk tasks; 8 Codex and 4 Antigravity lanes.

## Status of earlier rows (1 Dec, later)

- B3 (new wording): **approved as written by the owner, 1 Dec** (`2026-12-01-mf-new-wording-for-approval.md`, 198 strings so far; later-flagged strings follow the same rule).
- C8 (Admins screen): built from drawn parts, all strings NEW_ (in the wording list).
- C14 (R4 connect email in Vault): hidden; replacements are in the Vault plan (not built yet).
- A1 to A14: all defaults in force; A4 (store wording), A6 (id uniqueness), A7 (quota placeholders), A12 (unsubscribe POST) are implemented in the lanes as written.
- D5 (STT): still dropped; owner call open for the tax plan.

## Already settled by Claude (wiring only, no owner choice)

- Every id is `uuid.UUID`; the contracts file is corrected.
- Live paths win over the master plan's guesses: `deploy/leapswitch/scripts/run-job.sh`, `services/dashboard/portfolio_insights.py`, `features/mutual-funds/holdings/` and `.../xray/`; tab id `analytics`, not `other-analytics`.
- P3-x folded into P2-b1 (your call, 1 Dec); merge order P2-a, P2-b2, P2-b1, P3.
- Admin verify-queue names follow P1-c3; P2-a implements P1-ad-2's tax adapters; P1-c2's `create_note` matches P3's call; the one data-export registry is P1-ad-2's `USER_DATA`.
- Who builds: Claude orchestrates in this account (owner, 1 Dec), not the manager's Claude.
- 6 Codex and 4 Antigravity lanes (your call, 1 Dec); Contacts moved to Codex-6.
- 3 Dec: reviews A-E approved; exact wording and rules in orchestration/mf-codex-queue.md ("3 Dec owner decisions A-E").
- 3 Dec: decision I changes D8 for short-term loss against long-term gain (apply in the Tax & Gains tab as What-If does); CA to confirm.
