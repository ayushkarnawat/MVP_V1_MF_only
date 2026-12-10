# Gold and Real Estate: first execution program, scope and dependencies

*10 Dec 2026. Status: **reviewed by three independent Opus reviews (reports in `review/`), review fixes applied**.
This is the document the intern turns into execution plans. It states what is in, what is out, what each part is
built from, what still needs a human and why, the estimate, and the entry conditions. Source of truth for
requirements: `prds/PRD-07-Gold-Tracker.md` and `prds/PRD-08-Real-Estate-Tracker.md` (section 11 of each lists the
IDs added by the review); for data, engines and conventions: `specs/2026-11-23-gold-real-estate-data-model-and-engines.md`
(**read its section 12 first**).*

## 1. The scope statement, confirmed with corrections

The owner's draft: *"This program covers F, G1, G2, R1, R2, X and the typed-rate Ready Reckoner card plus Delhi;
demat import and silver stay out."* The Opus consistency review confirmed it is right, with these corrections:

1. **The typed-rate Ready Reckoner card is R1, not R3.** Only the **Delhi table** (hand-keyed, 8 categories) is the
   small R3-lite part of this program.
2. **The estimate was too low.** The 78 to 96 dev-day figure under-counted. Bottom-up, with integration and
   operations work included, it is **125 to 155 dev-days** (section 3). The earlier 103 to 124 left out platform
   integration, data loads, regression and release gates.
3. **Requirement IDs were incomplete.** RR-35 and RR-36 had no phase; GR-7 and GR-27 were split with no sub-IDs;
   RR-13a was missing from the phase table. All fixed in the PRDs.
4. **Two owner decisions were added on 10 Dec:** consent is **both** a separate feature consent and a Privacy Policy
   wording update; a property value follows the index **continuously from the typed value's date** (no jump at
   12 months).

### In the program

| Phase | What | Requirement IDs |
|---|---|---|
| **F** Foundation | Asset spine tables, owners, cash flows, valuations, liabilities, XIRR adapter, net-worth aggregator, route flips and feature flags, `app_settings` keys, notification kinds, lifecycle hooks (erasure, export, member removal, merge), consent plumbing, fixtures | spec sections 2, 7, 10 and 12.F; GR-38, GR-40 (plumbing), RR-41 |
| **G1** Gold core | Unifolio gold rate engine, history and daily job; RBI anchor reader; SGB master seeded from the RBI-derived CSV; four-type add flow; valuation, returns, XIRR; dashboard; allocation; benchmark card; net-worth feed; unit splits | GR-1 to GR-6, GR-7a, GR-8, GR-9, GR-12 to GR-20 (incl. GR-18a), GR-26, GR-27a, GR-28, GR-31 to GR-37 |
| **G2** Gold depth | No-bill paths, locker list, quick capture, automatic SGB redemption (with confirmation) and reminders, sale, exchange, pledge, Past holdings, same money in gold, this month, second allocation lens, pre-2007 estimates | GR-7b, GR-7c, GR-10, GR-11, GR-21 to GR-25, GR-27b, GR-29, GR-30, GR-39, GR-41 (GR-42, GR-43 optional) |
| **R1** Property core | PIN directory, 4-field add flow, stamp-duty estimate (Maharashtra and Delhi seeded), valuation history and update sheet, growth, ownership, net value, **NHB index estimate**, **typed-rate Ready Reckoner card**, rate per sq ft, feed to net worth, cards, duplicate warning | RR-1 to RR-6, RR-8 to RR-11, RR-14 to RR-16, RR-25 to RR-28, RR-33, RR-37, RR-39 |
| **R2** Income and debt | Rent ledger and renewal check, expenses, yields, loans and solver, total return with rent, dashboard, filters, growth chart, follow-the-index, one-tap confirm, update reminders, quick capture, past properties, borrower share | RR-7, RR-12, RR-13, RR-13a, RR-17 to RR-24, RR-29 to RR-32, RR-34, RR-38, RR-40 |
| **R3-lite** | **Delhi Ready Reckoner table**, hand-keyed, zone picker on the RR-27 card | part of RR-27 |
| **X** Cross-cutting | Investments rows, Home allocation merge with "By source" (gold-fund dedupe), Add Data entry, empty states, disclaimers and index wording, consent copy, data-sources page (RBI, NHB, India Post GODL-India attribution), Home and Investments regression, QA, docs (ADR-008, schema doc) | RR-35, RR-36, GR-40 (copy), PRD-07 section 5.6 follow-through |

### Out of the program (on purpose)

- **Demat statement import** (gold ETFs and SGBs from NSDL or CDSL): the real layout is not published; manual entry
  (2 fields for an SGB) is the promised path. Backlog test: section 5.
- **Silver and digital gold** (owner answer N4: after gold is live).
- **IBJA licence or any paid price or property data**: optional upgrades behind the provider interface.
- **More Ready Reckoner states** (Maharashtra is lookup-only; Haryana and UP are scanned Hindi; Karnataka untested).
- **Loan-certificate parsing**, **area rates from users' own values** (N5).
- **Document uploads** (notes only; the Vault is the future home: spec 12.F.10) and **a new admin screen** (the admin
  site, `app_settings` and feature flags already exist: spec 12.F.3).

## 2. Why "by hand" items are not blockers: the intern's question, answered

The intern asked why the plan relies on NSDL or CDSL files, RBI DBIE and the SGB spreadsheet, by hand, and
whether it can be done without them. Each was checked on 1 and 10 Dec. **None of them is a dependency of the
program.**

| Item (as in the 21 Nov plan's Phase 0 row) | Why it was there | What we found | Status |
|---|---|---|---|
| **(a) Open a real NSDL and CDSL statement through casparser** | To learn whether gold ETFs and SGBs held in demat can be imported in bulk | The real layout of an SGB line is **not published anywhere public**. casparser 1.3.0 was read and run on third-party fixtures and synthetic variants: a gold ETF line parses (as a fund-type row); an SGB row is read as an equity row. Synthetic files prove the library, not the depository's layout. | **Not a dependency.** Demat import is out. Backlog: a teammate with a demat account (one gold ETF unit costs about ₹100 to 150) runs a 15-minute local script on their own statement. |
| **(b1) Open RBI DBIE by hand** | The RBI House Price Index city series | RBI's city series sits behind an encrypted client. **The index estimate is built on NHB RESIDEX**, which a script reads (980 rows for 5 cities in `research/data/`; Pune 51 quarters from Jun 2013). RBI's all-India headline is scriptable from press-release HTML. | **DBIE dropped.** RBI city series is an optional manual cross-check. |
| **(b2) The RBI "Outstanding SGBs" spreadsheet** | To seed the SGB series master | It returns a bot-check page to a script. **All 67 tranches were rebuilt from RBI's HTML press releases** and **all 67 ISINs match** NSE's public list (draft `research/data/2026-12-10-sgb-series-draft.csv`; 55 of 67 issue dates cross-confirmed, 12 flagged for a one-hour check). | **Spreadsheet dropped.** Seed once, freeze. NSE's reuse terms for the list are unconfirmed (a one-off manual seed of 67 public identifiers is low risk; email NSE). |
| **(c) Calibrate against IBJA's xls** | To prove the in-house gold rate | Done without IBJA: calibrated on RBI's SGB prices (official IBJA 3-day averages). **Median error 0.14%, re-verified on all 28 anchors read from RBI's raw HTML.** Live check against IBJA's public closing rates 4 to 9 Dec: within 0.4%. Honest ranges: up to 0.88% when freshly calibrated. | **Done.** |
| **(d) Email IBJA for price and display permission** | To use IBJA as the price source | Not needed for the build. | **Optional upgrade.** |

What genuinely still needs a human, and only that:

| Human step | Who | Effort | Blocks the build? |
|---|---|---|---|
| Send the drafted emails (NHB and RBI: permission to show derived estimates; NSE: ISIN list reuse; IGR; AMFI; optional IBJA) | Owner | 1 hour | **No**, except: **no NHB-based estimate goes to production without NHB's written yes** (spec 12.C.8) |
| Review the 12 flagged SGB cells (tranche 66 first: it is the fixture's Series III) | One person | 1 hour, once | Before the SGB master loads |
| Glance at each new RBI headline release | Ops | 5 min a quarter | No |
| Key the Delhi table | One person | 1 to 2 days, yearly check | Only the Delhi zone picker |
| Counsel review: licence wording, DPDP notice and consent copy, **minors' gold** | Owner | already a go-live step | Before launch |
| The 15-minute demat test | A teammate with a demat account | Backlog | No |

**The owner's Downloads folder** holds two MF Central CAS files and a CDSL "BO details" PDF. None is a demat holdings
statement; none was opened.

## 3. Estimate (bottom-up, dev-days)

One engineer working test-first with Codex doing boilerplate. Ranges are ±25% already and contain no extra
contingency.

| Phase | Requirement work | Notes |
|---|---|---|
| F | 9 to 11 | spine, hooks, plumbing |
| G1 | 20 to 25 | most uncertain: rate history to 2007, 14 historical unit breaks, ops gates |
| G2 | 18 to 22 | |
| R1 | 22 to 26 | uncertain: PIN and NHB loaders, stamp-duty coverage |
| R2 | 22 to 25 | |
| R3-lite (Delhi) | 2 to 3 | |
| X | 10 to 12 | uncertain: changes to screens already reviewed |
| **Requirement work** | **103 to 124** | |
| Platform integration (notifications, job catalog, `app_settings`, privacy export, consent wording, deletion/merge/Head tests for 10 tables, dual-dialect migrations) | +6 to 9 | |
| Data loads and ops (PIN directory about 1.6 lakh rows, three NHB base years chain-linked, about 200 anchors backfilled to 2007 incl. pre-2015 RBI statistics, stamp-duty seed, alerts) | +4 to 8 | |
| Home and Investments regression against reviewed MF goldens, gold dedupe | +3 to 5 | |
| Fixture authoring and frontend goldens (spec 12.B.9) | +2 to 3 | |
| Two milestone deploy guides and records, one QA round, Opus gates (the M1 to M4 pattern) | +5 to 8 | |
| **Program total** | **about 125 to 155** | **14 to 18 calendar weeks with two engineers after F; 25 to 31 weeks with one** |

## 4. If the owner wants it shorter (cut order, each independent)

1. Same money in gold (GR-29, 2 days), this month line (GR-30, 0.5).
2. Old-gold exchange (GR-24, 1.5), locker list (GR-10, 1.5).
3. The **sale action** (GR-23, about 1 day). The Past holdings list stays: automatic SGB redemption (GR-21) needs it.
4. Rate per sq ft value mode (0.5), total return with rent (RR-17, 1.5).
5. Optional GR-42 and GR-43; the Delhi table (2 to 3).

These total about **10 to 12 days**, not enough to change the calendar much: the Unifolio gold rate, the NHB index
estimate and the four add flows are what make adding data effortless and should not be cut.

## 5. Backlog, not in the program

- The 15-minute demat test (script in `research/2026-12-01-spike-0a-demat-statements-gold-lines.md`; findings in
  `research/2026-12-10-spike-0a-v2-demat-public-samples.md`).
- A successor calibration source for the gold rate before about 2030 (RBI's last SGB matures 21 Feb 2032, and gaps
  between RBI price notices will widen from about 2028).
- Further Ready Reckoner states; IBJA licence; silver and digital gold; N5; minors' gold consent model.

## 6. Entry conditions and the codebase as of 10 Dec

*(From the Opus codebase review; details and evidence in `review/2026-12-10-opus-review-B-codebase-reconciliation.md`
and spec 12.F.)*

**Base branch.** Cut `batch/gre-f` from the Explore integration line (`batch/x4` / tag `explore-rc`, Alembic 0083)
**after** it has merged `batch/debt-fixes-2` (`debt-rc3`). Do not base on `leapswitch-redesign` (docs only, code at
0054) or on `mf-rc`/`debt-rc3` alone (no Explore jobs; `explore-nav-topup` is needed by the gold rate job). If a newer
release tag exists on day one, the orchestrator names the base. (The `sv2-rc` and `sv2-retire-rc` tags named in recent
commits were not in the reviewed clone: check them first.)

**Migrations.** One linear chain is enforced (`tests/test_migrations.py`: `HEAD_REVISION`, `down_revision = n-1`).
Never write a number into a plan. Each lane drafts `XXXX_gre_<name>.py`; the orchestrator assigns the next free number
at merge, updates `HEAD_REVISION`, and runs the SQLite round trip plus a `tests/functional_postgres` test. Use `String`
plus `CheckConstraint` for categorical columns (not `enum_column`). New consent purposes need `ALTER TYPE ... ADD VALUE`
(see migration 0077).

**Reuse, do not rebuild.** `app_settings` + `KNOWN_SETTING_KEYS` + admin settings (instead of `app_config`);
`feature_flags` `gold` and `real_estate` for rollout; admin reference tabs for SGB series, stamp duty and Delhi rates;
`notifications.notify()` with new kinds for every reminder; `analytics/rbi_release_discovery.py` for RBI notices; the
`source_watch` registry for every outside host; `job_catalog.CATALOG` for every job; `lib/format.ts` (`formatRupees`,
`formatCompactRupees`) and `lib/dataDates.ts` for money and dates; `analytics/xirr.py`; `get_data_user` on every route.

**Integrate with (each needs a test).** Account erasure (`account_deletion.hard_delete_expired_accounts` +
`admin/user_data.USER_DATA`, `_FIELDS`, `_scope`); member removal (`import_/deletion._remove_member`,
`removed_with_last_import`); member merge (`member_merge`, owner shares summed, unique per member); Head of Family (no
data move; respect the member lock); consent (`get_data_user`; **both** a feature consent and the policy wording: owner
decision 10 Dec); disclosure retention (no hard FK into `disclosure_batches`); Home allocation (merge at read time; MF
gold already in Gold) and instrument allocation; the notification preferences screen.

**Day one, verify.** (1) `alembic heads` on the base is a single head and matches `HEAD_REVISION`. (2)
`explore-nav-topup` runs on the VM and gold ETF NAVs for yesterday exist by 07:00. (3) Which gold ETF schemes from HDFC,
ICICI, Kotak and Axis have disclosures in `disclosure_batches` (hand-import houses). (4) The admin site's reference and
settings screens accept a new tab and key. (5) `test_admin_privacy.py`, `test_migrations.py`, `dataDates.test.ts` and the
`source_watch` coverage test pass on the base before any change. (6) ADR-008 and the schema doc are updated to this spec.

## 7. Owner decisions and approvals to collect before or at the start

| # | Decision | Default if the owner does not object |
|---|---|---|
| 1 | Accept ADR-008 (updated 10 Dec; status Proposed) | Accept |
| 2 | Accept the 125 to 155 dev-day estimate and 14 to 18 weeks with two engineers | Accept; revisit after F |
| 3 | Send the outreach emails (NHB and RBI first) | Owner sends this week |
| 4 | Who reviews the 12 SGB cells and keys the Delhi table | Intern, supervised |
| 5 | How to model minors' gold consent (counsel) | Out of the first release: do not offer gold for minors until counsel answers |
| 6 | Real Estate launch behind the NHB gate: if NHB has not said yes by launch, ship without the index estimate (`value_mode = fixed` plus reminders) | Ship without the estimate |

## 8. What the intern writes next

Following the project's usual flow: per-phase execution plans with per-step test files (only touched files are run),
Codex handoff documents per task (model-orchestration skill), a mandatory adversarial review gate before any
Codex-implemented change is done, two milestone deploy guides and records, one combined QA round. Start with phase F;
Gold and Real Estate lanes begin after F merges. Nothing starts building until the owner says go.
