# Staging deploy record: mf-rc3 and mf-rc4 (14 Dec 2026)

Base: staging ran `debt-rc3` (`f2f42fe3`, Alembic 0071). Branch `fix/mf-rc3` (worktree `D:\unifolio-fe-mf`), pushed.

| Tag | Commit | What | Deployed |
|---|---|---|---|
| `mf-rc3` | `b0ec350f` | Admin never blank (Loading text, 20 s call limit, root error boundary with the technical reason); Journal "Worth noting" strip mounted; Journal inside the Mutual Funds frame; Vault duplicate "Data as on" strip removed | Front end only, `deploy-redesign.sh` exit 0, 14:07 IST; new admin bundle live |
| `mf-rc4` | `54811409` | Caddy: page HTML (`index.html`, `admin.html`, deep links) sends `Cache-Control: no-cache`; `/assets/*` stays cacheable. Applies to admin, main and redesign hosts | Real Caddy validated ("Valid configuration"); caddy container recreated only; backend and worker untouched (up 4 days) |

## Checks
Site, API, admin and `ls-staging` all 200. Cache headers: `no-cache` on all three page hosts and on deep links; none on hashed assets. Admin page renders and the Send button works. Full front-end suites 3207 of 3209 passed (the 2 failures passed alone: timeouts under load); types clean; lint 0 errors.

## Findings of this round
- **Blank admin after the code could not be reproduced.** The server answered `/me` and `/today` with 200 on 4 and 10 Dec. The real admin bundle, the real permission list and a real-size payload rendered correctly in a real browser. One real cause was found and fixed: with no cache header, a browser kept an old page for days after a deploy and then loaded stale or missing files (seen live in the Browser pane: it served the old script until forced to reload). A hard refresh (Ctrl+F5) clears an already-cached copy once.
- Journal and Vault: see `2026-12-14-tax-engine-review.md` (tax) and the Opus review summary in the session; the Worth noting bar was built but never placed on the page (no task owned it).
- Mirror repair: the test mirror lacked `@tiptap/*`, `@radix-ui/react-popover` and `@testing-library/dom`; installed, so the Journal editor tests now run.

## Not verified
Journal and Vault live pages (need a sign-in as a test user); the owner's admin sign-in with a real code; consent publishing; `Worth noting` has data only if the import step or nightly job wrote events in the last 31 days.
