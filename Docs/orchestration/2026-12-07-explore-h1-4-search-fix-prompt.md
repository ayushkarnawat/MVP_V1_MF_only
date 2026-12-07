# X1-5 search: review fixes (G1, 7 Dec 2026)

Decisions are made here so nothing needs to stop. Everything below is yours to implement; keep the green tests green and add a test for each item.

1. `_other_groups` must not load whole tables. Push every name predicate into SQL (normalised LIKE on the same tokens as the funds search; `amc_name` distinct for fund houses; manager and stock names matched in SQL, each group `LIMIT` 5 plus a count) and keep the bounds (latest manager period per scheme, latest written holdings batch per scheme). Fund houses stay on. `INCLUDE_MANAGER_AND_STOCK_GROUPS` now defaults to **False** (the timing is unmeasured; Claude measures on staging and turns it on); the tests that cover managers and stocks set it True.
2. The route becomes a plain `def` (FastAPI runs it in the threadpool): the work is synchronous and must not block the event loop on every keystroke. Keep `test_async_search` valid.
3. `best_match`: one pass building a dict of the best-ranked scheme per family.
4. No large `IN` lists: expand a family with a subquery or join on the original condition; return the similarity score in the first query.
5. Postgres: use `<%` (or `SET LOCAL pg_trgm.word_similarity_threshold = 0.3` plus `<%`) so the GIN trigram index is usable; keep it behind the dialect guard; SQLite path unchanged. Say in the report which statements need the Postgres run.
6. A family the household holds appears as held even if the held scheme row is inactive or merged: prefer the held row regardless of `is_active`.
7. Low: align the `stale` flag with the fund page's staleness rule (find it in `app/services/fund_page`); order fund houses, managers and stocks by `fund_count` descending, then name, before truncating.

Never commit. Status words as in the common rules. Reply with the CODEX REPORT block only.
