# Packet a4-run3: open the fund page on the tab named in the link (news links)
**Worker:** Antigravity. **Folder:** `C:\Users\Dell\ag-q-a4` **Branch:** `batch/q-a4-nav-explore-ui`. No shell commands. Same rules as the earlier A4 packets.
The back end now gives templated news items the link `/explore/funds/<id>?tab=portfolio` (the Holdings tracker lives in the fund page's `portfolio` tab). The fund page keeps its active tab in local state only, so the link opens the default tab.
1. In `frontend/src/features/explore/ExploreFundPage.tsx` (and its tab hook if separate) read the `tab` query parameter once on first render: when it equals one of the page's tab keys, that tab starts active; an unknown or missing value keeps today's default. Do not change the URL as the user switches tabs (no new history entries).
2. `UpdatesList.tsx`: a news item whose `url` starts with `/` is an in-app link (use the router link, same tab); any other `url` keeps opening in a new tab as it does now. (A4-2 made the rows clickable; keep that.)
Tests: `fund_page_opens_tab_from_query` (portfolio), `fund_page_unknown_tab_uses_default`, `updates_item_internal_url_uses_router_link`. All other tests stay unchanged.
Report block: DONE or BLOCKED; files changed; test files written.
