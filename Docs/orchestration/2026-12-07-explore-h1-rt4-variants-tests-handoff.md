# Handoff: explore-h1-rt4-variants-tests (H1-RT4: red tests for the variant switch X1-20)
**Status:** OPEN (7 Dec 2026, round 5). **Parent:** the packet draft `Docs/orchestration/2026-12-07-explore-x1-20-variants-packet.md` (sections 3 to 6, 9 and 10 are your specification) and the top half of mockup S10 (read it with `python Docs/orchestration/explore-mockups/packet_ref.py S10 1`; build and test only "Choose a variant", never the "in a list: one row per fund" half, which is X2); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-rt4` (new worktree, branch `batch/x1-rt4`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builder:** Antigravity, who gets your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, the packet above, then what is already in your base: `frontend/src/features/explore/` (`exploreCopy.ts` and its test, `types.ts` with `OptionKind`, `fixtures/`, `components/`; the RT3 tests such as `components/FundHeader.test.tsx` and `components/FundFactsBand.test.tsx` are the house style), and `frontend/src/features/individual-fund/types.ts` (the type `FundVariant` and the optional `variants` field of `SummaryResponse`, merged in H1-12; the fixtures under `individual-fund/fixtures/summary_*.json` already carry a `variants` array).

## Your task queue
Write the **red tests, the type-only prop file and the fixtures** for one card. You write **no component implementation**. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE.

1. **Strings first.** Add to `exploreCopy.ts` a new group `variant` with the S10 strings, exact text (the mockup's text, not a paraphrase):
   - `title`: `Choose a variant`
   - `count`: `{count} variants of this fund` (the `{count}` placeholder style of `fitMessages.heldVia`)
   - `plan`: `Plan`; `direct`: `Direct`; `regular`: `Regular`
   - `held`: `You hold the {plan} plan` (`{plan}` is filled with the `direct` or `regular` label)
   - `option`: `Option`; `growth`: `Growth`; `idcwPayout`: `IDCW payout`; `idcwReinvest`: `IDCW reinvest`
   - `unranked`: `Payout (IDCW) and bonus options use the unit price, which does not include payouts. Their returns are shown with this note and they are not ranked.`

   Two labels the mockup does **not** show but the Option switch needs for the API's other option values (the packet's own note says "payout and bonus options"): `bonus`: `Bonus` and `other`: `Other`. They are **not** S10 text. Add them, pin them in a separate test whose name says "(not in S10, awaiting Claude's yes)", and list them under Decisions so Claude can confirm or delete them.

   In `exploreCopy.test.ts`: add `variant: _variant` to the destructuring in the first test (and `expect(_variant).toBeDefined()` beside the others), because that test compares every remaining top-level key against a literal; then add **one exact-match test per key** in the existing style (`it("pins S10 title exactly", ...)`, replacing the placeholders by a sample value for `count` and `held`).
2. **Prop file** `components/VariantSwitch.props.ts`, types only: `Variant` as the packet writes it is the existing `FundVariant` (same four fields); export `export type Variant = FundVariant;` imported from `@/features/individual-fund/types`, and `export interface VariantSwitchProps { variants: Variant[]; current: string; onSelect: (schemeId: string) => void; }`. A prop the packet does not name is not added.
3. **Fixtures** under `frontend/src/features/explore/fixtures/`, each a JSON array of `Variant`, hand-written, scheme ids exactly as below so the test and the fixture agree:
   - `variants_four.json`, stored **out of display order** (Regular Growth, Direct IDCW reinvest, Direct Growth, Direct IDCW payout) to prove the switch sorts: `…00a2` regular growth **held true**; `…00a4` direct idcw_reinvest; `…00a1` direct growth; `…00a3` direct idcw_payout. All four combinations the S10 header shows: plan Direct and Regular, option Growth, IDCW payout and IDCW reinvest, count 4, a held Regular.
   - `variants_direct_only.json`: `…00b1` direct growth, `…00b2` direct idcw_payout; none held (a Direct-only family: one plan, two options).
   - `variants_null_plan.json`: `…00c1` direct growth, `…00c2` regular growth, `…00c3` plan **null** idcw_payout (a scheme whose plan is unknown); none held.
   - `variants_bonus.json`: `…00d1` direct growth, `…00d2` direct bonus; none held.

   (Ids are `00000000-0000-0000-0000-0000000000XX`.) Add `fixtures/variantFixtures.test.ts` in the style of `fundPageStates.test.ts`: each fixture, spliced into the held summary as `{ ...summary_held, variants }`, satisfies `summarySchema`; `variants_four` has exactly four entries, exactly one held and it is plan `regular`; `variants_null_plan` has exactly one entry with `plan === null`; `variants_direct_only` has no `regular` entry.
4. **Tests**: `components/VariantSwitch.test.tsx`, importing `VariantSwitch` from `./VariantSwitch` (a file that does not exist yet), using `render` from `@testing-library/react` (the card is presentational and needs no shell). One `it` per row of the packet's section 6 table, in this order:
   1. **four variants** (`variants_four`, `current` = `…00a1`): `ex-variant-switch` exists and holds a heading named `copy.variant.title` and the text `copy.variant.count` with `{count}` = `4`; `ex-variant-plan` is a `radiogroup` named `copy.variant.plan` whose radios are exactly `Direct`, `Regular` in that order, with Direct checked (`toBeChecked`) and Regular not; `ex-variant-option` is a `radiogroup` named `copy.variant.option` whose radios are exactly `Growth`, `IDCW payout`, `IDCW reinvest` in that order, with Growth checked; then clicking Regular calls `onSelect` once with `…00a2`, clicking IDCW payout calls it with `…00a3` and clicking IDCW reinvest calls it with `…00a4` (from `current` = `…00a1` every one of these combinations exists, so no fallback is pinned); the card text matches neither `/cheaper/i` nor `/better/i` (S10 note 3, no nudge between Regular and Direct); `ex-variant-unranked-note` is absent when the current option is Growth.
   2. **only one plan** (`variants_direct_only`, `current` = `…00b1`): `ex-variant-plan` has `aria-disabled="true"`, holds exactly one radio, `Direct`, checked, and no radio named `Regular` exists; clicking that radio does not call `onSelect`; `ex-variant-option` is not disabled and offers `Growth` and `IDCW payout`; `ex-variant-held-note` is absent (nothing held).
   3. **a variant held** (`variants_four`, `current` = `…00a1`): `ex-variant-held-note` has the text `copy.variant.held` with `{plan}` replaced by `copy.variant.regular`; with the same array re-mapped so only `…00a1` is held, the note names `copy.variant.direct` instead.
   4. **IDCW selected** (`variants_four`, `current` = `…00a3`): `ex-variant-unranked-note` is in the document with exactly the text `copy.variant.unranked`; IDCW payout is the checked option and Direct the checked plan.

   Three pins that are **not** rows of the table, each its own `it` with the reason in the name:
   5. **a plan that is unknown (packet section 5)**: with `variants_null_plan` and `current` = `…00c3`, `ex-variant-plan` offers exactly `Direct` and `Regular` and **neither is checked** (the null-plan scheme is shown under neither value, never guessed), the IDCW payout option is checked, and `ex-variant-held-note` is absent; with `current` = `…00c1` Direct is checked.
   6. **bonus (packet section 6 text "payout and bonus options")**: with `variants_bonus` and `current` = `…00d2`, a radio named `copy.variant.bonus` is checked and `ex-variant-unranked-note` shows `copy.variant.unranked`.
   7. **no family (packet open point 2)**: `variants` `[]` renders nothing: `container` is empty and `ex-variant-switch` is absent.

## What every test must pin
- One `it` per state in the packet's section 6 table, named in plain words; strings by **import from `exploreCopy.ts`**, never literals; test ids exactly as the packet's section 5: `ex-variant-switch` (the card), `ex-variant-plan` and `ex-variant-option` (each **on the radiogroup element itself**), `ex-variant-held-note`, `ex-variant-unranked-note`.
- Prop files (`<Component>.props.ts`) export the props exactly as written in the packet; a prop the packet does not name is not added.
- Components import from their future paths, so the run fails today only because the component files are missing.
- Section 9 of the packet: each switch is a `radiogroup` with `radio` roles, found by role and name, not by class; a disabled group carries `aria-disabled`; selecting calls `onSelect` and nothing else.

## Decisions already made (so you do not stop to ask)
- Tokens only; no literal colour in any test. The mockup wins over the packet where they differ; note the difference.
- Items the packets list as "not built" are asserted **absent**. Here: the "in a list: one row per fund" half of S10, the "4 variants ▾" chip and the "Excludes payouts" pill are not part of this card and are never asserted.
- **The switch shows only the choices the family has**, in a fixed order that does not depend on the array order: plan Direct then Regular; option Growth, IDCW payout, IDCW reinvest, Bonus, Other. The count is the length of `variants`.
- **Mockup difference, noted not hidden:** the S10 list half shows a Regular IDCW payout row but its Option switch also shows IDCW reinvest; the two halves do not describe one family. `variants_four` is built so the header half is whole (both plans, all three options, four variants, a held Regular) and the list half is ignored.
- **Not pinned, listed for Claude:** (a) what a choice does when its combination with the other switch's current value does not exist (for example Regular while on a Direct IDCW payout: the packet says only that "a disabled choice has aria-disabled and a visible reason"); (b) the visible reason's wording (S10 shows no such string, so none is added and none is asserted); (c) the count line for a family of one ("1 variants"). Do not invent behaviour or copy for them; report them.
- Where the switch mounts (the fund page header) is not part of this card; no `ExploreFundPage` or `FundHeader` test is touched.
- If an existing type has another name than the packet's (`Variant` is `FundVariant` in the code), use the real one and say so.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:" with the exact vitest command for your files, `npx tsc -b`, and the expected failure; "Decisions"; strings added to `exploreCopy.ts`; drift found). A missing document or a wrong path is yours to work around and report, not a reason to stop.

For Claude to run (the checker has no `ex-rt4` lane yet; add this line next to `ex-rt3` in `Docs/orchestration/wave-fe-check.sh` first: `ex-rt4) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-rt4/frontend" ;;   # H1-RT4 variant switch red tests`):
- `bash Docs/orchestration/wave-fe-check.sh ex-rt4 test src/features/explore/components/VariantSwitch.test.tsx src/features/explore/exploreCopy.test.ts src/features/explore/fixtures/variantFixtures.test.ts`
- `bash Docs/orchestration/wave-fe-check.sh ex-rt4 types`
- `bash Docs/orchestration/wave-fe-check.sh ex-rt4 lint src/features/explore`

Expected: `exploreCopy.test.ts` and `variantFixtures.test.ts` pass (the strings and fixtures exist); `VariantSwitch.test.tsx` fails as a whole file with a failed import of `./VariantSwitch` (the component is missing) and for no other reason; `types` fails only with "Cannot find module './VariantSwitch'" in the test file; `lint` is clean. Any other failure is a defect in the tests.
