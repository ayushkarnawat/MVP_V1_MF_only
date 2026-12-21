# Packet A: import summary list (QA plan item 5, option A)

Worker: Antigravity (Gemini). Frontend only. Plan: `Docs/orchestration/2026-12-21-qa-stakeholder-fixes-plan.html`, item 5 (open it and look at the two dialogs side by side; your result must look like the right-hand one, "Proposed, option A").

Branch: `batch/qa3-ui`. Folder: `C:\Users\Dell\ag-qa3-ui`. Base: `leapswitch-redesign` (already includes the deployed `qa-fixes-rc2`).

## The problem

After a statement import, the "statement is in" dialog joins every new fund name with commas into one bold right-aligned line (`current.new_funds.join(", ")` in `frontend/src/components/mf/ChangeSummaryDialog.tsx`, the row with `data-testid="mf-fr-cs-row-new-fund"`). With 12 funds it is an unreadable block.

## Files you may change (only these)

1. `frontend/src/components/mf/ChangeSummaryDialog.tsx`
2. `frontend/src/components/mf/ChangeSummaryDialog.module.css`
3. `frontend/src/components/mf/ChangeSummaryDialog.test.tsx`
4. `frontend/src/lib/freshness/freshnessCopy.ts` (three new strings, below)

Do NOT touch the data type, the backend, `PostImportNotice.tsx`, or any other dialog. The dialog still receives names only (`new_funds: string[]`). No amounts, no units.

## Exact result

Inside the existing dialog (same 500 px width, same title, same subtitle, same "Since the last statement" eyebrow, same "New transactions" row, same "Value change" row, same missing-folio banner, same Done button), replace ONLY the single "New fund" row with this block, placed between the "New transactions" row and the "Value change" row:

```
[wrapper]  padding 10px 0, border-bottom 1px solid var(--ui-divider), same as a row
  [heading line]  flex, space-between, baseline, font-size 13.5px, margin-bottom 8px
      left : "New funds (12)"      weight 600   (N = new_funds.length)
      right: "scroll for more"     font-size 11.5px, colour var(--ui-text-muted)   (only when N > 6)
  [list box]  max-height 228px, overflow-y auto,
      border 1px solid var(--ui-divider), border-radius 10px, background var(--ui-card)
      one item per fund, in the given order:
        flex, gap 10px, align-items flex-start, padding 8px 12px,
        border-bottom 1px solid var(--ui-divider) (none on the last item),
        font-size 13px, line-height 1.35, normal weight, left aligned, text wraps
        a dot before the name: 6px x 6px circle, background var(--pos-text), flex none, margin-top 6px
  [note line]  font-size 11.5px, colour var(--ui-text-muted), margin-top 6px
      text: "Names as in your statement. Amounts and units are in Portfolio."
```

Rules:
- Heading always reads "New funds (N)", also when N is 1 ("New funds (1)"). The old label "New fund" is no longer shown.
- With 1 to 6 funds the list box shrinks to fit its rows and shows no scrollbar and no "scroll for more". With more than 6 it stops at 228 px and scrolls inside the box; the dialog itself must not grow taller.
- When `new_funds` is empty, render nothing for this block (same as today).
- Long names wrap inside the item; never truncate with an ellipsis and never widen the dialog.
- Use semantic markup: the box is a `<ul>` with `aria-label` equal to the heading text, each fund a `<li>`. The dot is `aria-hidden`. Keep `tabIndex={0}` on the `<ul>` only when it can scroll (N > 6) so keyboard users can scroll it.
- Dark mode must work with tokens only. No hard-coded colours. (The plan mockup used #FAFAFA for the box; use `var(--ui-card)`, the nearest existing token.)
- Keep `data-testid="mf-fr-cs-row-new-fund"` on the wrapper. Add `data-testid="mf-fr-cs-new-fund-item"` on each `<li>`.
- Keep the rest of the dialog byte-for-byte unchanged: title, subtitle, eyebrow, "New transactions", "Value change" (sign and colours), missing-folio banner, Done button, focus handling, multi-member paging.

## Copy (the only new words; add to `FR` in `freshnessCopy.ts`, do not reword anything else)

```ts
newFunds: (n: number) => `New funds (${n})`,
scrollForMore: "scroll for more",
newFundsNote: "Names as in your statement. Amounts and units are in Portfolio.",
```

Remove `newFund` from `FR` only if nothing else uses it (search first; if used elsewhere, leave it).

## Tests (update `ChangeSummaryDialog.test.tsx`)

- 12 funds: heading "New funds (12)", 12 `<li>`, "scroll for more" present, note present, `<ul>` focusable.
- 3 funds: heading "New funds (3)", 3 `<li>`, NO "scroll for more", `<ul>` not focusable.
- 1 fund: heading "New funds (1)".
- 0 funds: no block at all.
- A very long name stays inside the `<li>` (no truncation attribute).
- Existing tests for title, subtitle, transactions, value change, missing folios, nothing-new and paging must still pass unchanged (update only assertions that looked for the old comma-joined row).

## Check commands (WSL only; do not run npm from Windows)

Lane name for the script is `ag-qa3-ui`. This laptop's clones live under `C:\Users\Dell\`, so first:

```
wsl.exe -d Ubuntu -- bash -lc 'export UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell; bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ag-qa3-ui test components/mf/ChangeSummaryDialog.test.tsx'
```

Then the same command with `types` and `lint` (no path). All three must pass. If the script cannot find `~/cr6-fe` (the node_modules mirror), STOP and report BLOCKED with the exact message; do not install anything.

## Visual proof (required)

Run the app or Storybook if available and open the dialog with 12 funds, 3 funds and 1 fund, in light and dark mode. Attach three screenshots (12 funds light, 3 funds light, 12 funds dark). It must match the right-hand mockup in plan item 5: same widths, same row spacing, green dots, scroll box with a thin border.

## Done means

- Only the four files above changed; `git diff --stat` shown in your report.
- The three checks pass, with the command output pasted.
- Screenshots attached.
- Commit on `batch/qa3-ui` with message `fix(mf): import summary shows new funds as a list` and report the commit hash. Do not merge, do not push to `leapswitch-redesign`.
- If anything in this packet cannot be done exactly, stop and say which line. Do not improvise copy, colours or layout.
