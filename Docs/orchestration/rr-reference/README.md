# Rule Radar reference kit

Plans: `Docs/superpowers/plans/2026-12-26-rule-radar-{master,backend,frontend-packets}-plan.md`.

| File | For | What |
|---|---|---|
| `read_pages.py`, `pages/` | Codex C1 | Patterns and word list, run on the seven pages saved on 23 Dec 2026. Prints the counts the tests use. |
| `common-rules-codex.md` | Codex | Standing rules, base head 0103, line numbers from `f5dac40b`. |
| `radarPage.css` | Antigravity | Copy as it is. Proven on 26 Dec with the app's real admin styles: page, drawer and dialog land within 1 px of the artifact. |
| `measures.md`, `pictures/` | Antigravity, Claude | Exact positions and sizes; 16 screen pictures (light, dark) and 4 emails. |
| `check_look.py` | Claude (M-3) | Compares a captured screen with `measures.md` and prints every difference. Tried on a page built from the real styles, and on one with planted faults. |
| `check_pages_from_server.py` | the manager's Claude | Do the seven pages open from the VM? |

Server check from the staging VM (M-1): not done yet; it is step B6 of `Docs/orchestration/2026-12-26-staging-deploy-guide-lt-sips-rr.md`.
