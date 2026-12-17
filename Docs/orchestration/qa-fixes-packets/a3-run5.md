# Packet a3-run5: fund houses and regulators in the grouped contacts are help links, not saved contacts
**Worker:** Antigravity. **Folder:** `C:\Users\Dell\ag-q-a3` **Branch:** `batch/q-a3-mf-pages-ui` (reuse). No shell commands. Same rules as the earlier A3 packets.
Decision (Claude, since no suitable role exists and a new role would ripple through the back end): only the `distributors` group is saved as a contact with the **Add** button. The `houses` and `regulators` rows are help links.
In `frontend/src/features/contacts/ContactsPage.tsx` and `SuggestionStrip.tsx` (and `contactsCopy.ts` only if a string is needed):
1. `houses` and `regulators` items show the name and the `detail` line as today but **no Add button and no role is ever sent for them**. If `detail` starts with `https://` show an **Open** button (a real link, `target="_blank"`, `rel="noopener noreferrer"`); otherwise show the detail as plain text. Use an existing string for the button if the copy file has one for "Open"; otherwise use the single word `Open` and put `TODO(copy): Open` in your report so Claude can get it approved.
2. Keep the per-item and group **Dismiss** that persists (already done). Keep the error handling you added for the distributor Add.
3. Remove the now-unused role mapping for houses and regulators so `tsc -b` stays clean; `distributors` keeps the role it had before this release.
Tests: `houses_and_regulators_have_open_link_and_no_add` (assert no Add button, an Open link with the right href, and that `createContact` is never called for them) and keep your existing distributor tests. All other tests unchanged.
Report block: DONE or BLOCKED; files changed; test files written; any TODO(copy).
