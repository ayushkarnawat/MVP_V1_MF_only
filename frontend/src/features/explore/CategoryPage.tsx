import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { shortCategory } from "@/features/individual-fund/fundFormat";
import { paths } from "@/shell/nav/paths";
import type { CategoryPageProps } from "./CategoryPage.props";
import { CategoryExplainer } from "./components/CategoryExplainer";
import { CompareTray } from "./components/CompareTray";
import { EmptyState } from "./components/EmptyState";
import { FilterChips } from "./components/FilterChips";
import { Pagination } from "./components/Pagination";
import { RankedFundTable } from "./components/RankedFundTable";
import type { ListSortKey } from "./components/RankedFundTable.props";
import { StaleNotice } from "./components/StaleNotice";
import { exploreCopy as copy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import { useExploreScope, withScope } from "./useExploreScope";
import type { CategoriesResult, CategoryFundList, ExplorePlan } from "./types";
import { useExploreSection } from "./useExploreSection";

const PAGE_SIZE = 25;
const DEFAULT_SORT: ListSortKey = "ret_3y";

const SORT_KEYS: readonly ListSortKey[] = [
  "ret_3y",
  "ret_1y",
  "ret_5y",
  "cost",
  "size",
  "name",
  "rank",
  "score",
];

const FIRST_DIR: Record<ListSortKey, "asc" | "desc"> = {
  name: "asc",
  cost: "asc",
  rank: "asc",
  ret_1y: "desc",
  ret_3y: "desc",
  ret_5y: "desc",
  size: "desc",
  score: "desc",
};

const SORT_LABELS: Record<ListSortKey, string> = {
  ret_3y: copy.category.sort3y,
  ret_1y: copy.category.sort1y,
  ret_5y: copy.category.sort5y,
  cost: copy.category.sortCost,
  size: copy.category.sortSize,
  name: copy.category.sortName,
  rank: copy.category.sortRank,
  score: copy.category.sortScore,
};

function formatDisplayDate(iso: string | null | undefined): string {
  const formatted = formatDate(iso);
  return formatted === "—" ? "—" : formatted.replace(/^0/, "");
}

function parsePlan(raw: string | null): ExplorePlan {
  return raw === "regular" ? "regular" : "direct";
}

function parseSort(raw: string | null): ListSortKey {
  return SORT_KEYS.includes(raw as ListSortKey) ? (raw as ListSortKey) : DEFAULT_SORT;
}

function parseDir(raw: string | null, sortKey: ListSortKey): "asc" | "desc" {
  if (raw === "asc" || raw === "desc") return raw;
  return FIRST_DIR[sortKey];
}

function parsePage(raw: string | null): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 && n <= 10000 ? n : 1; // the API 422s above 10000
}

// Only used when the category directory could not be read: "flexi_cap" -> "Flexi Cap", so the page never prints the raw key.
function humaniseKey(key: string): string {
  return key
    .split("_")
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function CategoryPage(_props: CategoryPageProps) {
  const { categoryKey = "" } = useParams<{ categoryKey: string }>();
  const [searchParams, setSearchParams] = useSearchParams();

  // Rank and score columns exist only once the category has shown a non-null value. This is remembered per category (not
  // per page) so that sorting by rank on a page whose rows are all unranked cannot flip the column, and the sort, on and off.
  const [seen, setSeen] = useState({ key: "", rank: false, score: false });
  const seenNow = seen.key === categoryKey ? seen : { key: categoryKey, rank: false, score: false };
  // The last list received for this category, kept so the page does not blank while a new sort, plan or page loads.
  const [lastList, setLastList] = useState<{ key: string; data: CategoryFundList } | null>(null);

  const plan = parsePlan(searchParams.get("plan"));
  const requestedSort = parseSort(searchParams.get("sort"));
  // The API answers 422 for sort=rank or sort=score while that column is off; fall back to the API default instead.
  const sortHidden = (requestedSort === "rank" && !seenNow.rank) || (requestedSort === "score" && !seenNow.score);
  const sort = sortHidden ? DEFAULT_SORT : requestedSort;
  const dir = sortHidden ? FIRST_DIR[DEFAULT_SORT] : parseDir(searchParams.get("dir"), sort);
  const page = parsePage(searchParams.get("page"));

  const scope = useExploreScope();
  const categoriesSection = useExploreSection<CategoriesResult>(withScope("/explore/categories", scope));
  const listPath = withScope(`/explore/categories/${encodeURIComponent(categoryKey)}/funds?plan=${plan}&sort=${sort}&dir=${dir}&page=${page}&size=${PAGE_SIZE}`, scope);
  const listSection = useExploreSection<CategoryFundList>(listPath);

  const listData = listSection.status === "ready" ? listSection.data : null;
  if (listData) {
    const rank = seenNow.rank || listData.rows.some((row) => row.rank !== null);
    const score = seenNow.score || listData.rows.some((row) => row.score !== null);
    if (seen.key !== categoryKey || rank !== seen.rank || score !== seen.score) {
      setSeen({ key: categoryKey, rank, score });
    }
    if (lastList?.data !== listData) setLastList({ key: categoryKey, data: listData });
  }
  const shown: CategoryFundList | null = listData ?? (lastList?.key === categoryKey ? lastList.data : null);

  const rankVisible = seenNow.rank;
  const scoreVisible = seenNow.score;

  const categorySummary = categoriesSection.data?.rows.find((row) => row.key === categoryKey);
  const knownName = categorySummary ? shortCategory(categorySummary.name) : null;
  // The name is hidden while the directory loads; only a failed or unknown lookup falls back to the humanised key.
  const titleName = knownName ?? (categoriesSection.status === "loading" ? null : humaniseKey(categoryKey));
  const planLabel = plan === "regular" ? copy.category.planRegular : copy.category.planDirect;
  const headerAsOf = formatDisplayDate(shown?.as_of ?? categoriesSection.data?.as_of);

  const categoriesProblem = categoriesSection.status === "error" || categoriesSection.status === "unavailable";
  const listProblem = listSection.status === "error" || listSection.status === "unavailable";

  const totalPages = shown && shown.size > 0 ? Math.ceil(shown.total / shown.size) : 0;
  // A page number past the end (an old link, or a plan with fewer funds): move to the last page instead of showing no rows.
  const overshoot = listSection.status === "ready" && shown !== null && shown.total > 0 && totalPages > 0 && page > totalPages;

  function buildParams(patch: Partial<{ plan: ExplorePlan; sort: ListSortKey; dir: "asc" | "desc"; page: number }>) {
    const next = new URLSearchParams(searchParams);
    next.set("plan", patch.plan ?? plan);
    next.set("sort", patch.sort ?? sort);
    next.set("dir", patch.dir ?? dir);
    next.set("page", String(patch.page ?? page));
    return next;
  }

  function updateParams(patch: Partial<{ plan: ExplorePlan; sort: ListSortKey; dir: "asc" | "desc"; page: number }>) {
    setSearchParams(buildParams(patch));
  }

  useEffect(() => {
    if (overshoot) setSearchParams(buildParams({ page: totalPages }), { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- buildParams only reads the values listed here
  }, [overshoot, totalPages, plan, sort, dir, searchParams, setSearchParams]);

  function handleColumnSort(nextKey: ListSortKey) {
    const nextDir = nextKey === sort ? (dir === "asc" ? "desc" : "asc") : FIRST_DIR[nextKey];
    updateParams({ sort: nextKey, dir: nextDir, page: 1 });
  }

  function handleSelectSort(nextKey: ListSortKey) {
    updateParams({ sort: nextKey, dir: FIRST_DIR[nextKey], page: 1 });
  }

  function retryProblems() {
    listSection.retry();
    if (categoriesProblem) categoriesSection.retry();
  }

  const sortOptions: ListSortKey[] = [
    "ret_3y",
    "ret_1y",
    "ret_5y",
    "cost",
    "size",
    "name",
    ...(rankVisible ? (["rank"] as const) : []),
    ...(scoreVisible ? (["score"] as const) : []),
  ];

  const showTable =
    (listSection.status === "ready" || listSection.status === "loading") && shown !== null && shown.total > 0;
  const rowsLoading = listSection.status === "loading" || overshoot;
  const listAsOf = formatDisplayDate(shown?.as_of);
  // The footnote follows the rows on screen, which can be the previous plan's rows while the new plan loads.
  const footnotePlan = shown?.plan === "regular" ? copy.category.planRegular : shown ? copy.category.planDirect : planLabel;

  return (
    <div
      data-testid="ex-cat-page"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      {/* X3-12: the compare tray strip sits at the top of every Explore list page; it renders nothing when empty. */}
      <CompareTray />
      <nav
        data-testid="ex-cat-crumb"
        aria-label={copy.category.crumbLabel}
        style={{
          display: "flex",
          alignItems: "center",
          gap: "var(--space-1)",
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        <Link
          to={paths.explore.root()}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
          style={{ color: "inherit", textDecoration: "none", borderRadius: "var(--radius-sm)" }}
        >
          {copy.category.crumbRoot}
        </Link>
        {knownName && (
          <>
            <span aria-hidden="true">{copy.category.crumbSeparator}</span>
            <strong style={{ color: "var(--ui-text)", fontWeight: "var(--type-h2-weight)" }}>{knownName}</strong>
          </>
        )}
      </nav>

      <header
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-4)",
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "grid", gap: "var(--space-1)" }}>
          {titleName !== null && (
            <h1
              data-testid="ex-cat-title"
              style={{
                margin: 0,
                fontFamily: "var(--font-display)",
                fontSize: "var(--type-h1-size)",
                fontWeight: "var(--type-h1-weight)",
                lineHeight: "var(--type-h1-line-height)",
                color: "var(--ui-text)",
              }}
            >
              {copy.category.title.replace("{name}", titleName)}
            </h1>
          )}
          {categorySummary && (
            <p
              data-testid="ex-cat-subline"
              style={{
                margin: 0,
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {copy.category.subline
                .replace("{count}", String(categorySummary.fund_count))
                .replace("{plan}", planLabel)
                .replace("{date}", headerAsOf)}
            </p>
          )}
          {/* One state at a time: when the list region already shows a failure it carries the retry for both calls. */}
          {categoriesSection.status === "error" && !listProblem && (
            <div data-testid="ex-cat-error">
              <SectionState status="error" label={copy.category.crumbRoot} onRetry={categoriesSection.retry}>
                {null}
              </SectionState>
            </div>
          )}
          {categoriesSection.status === "unavailable" && !listProblem && (
            <div data-testid="ex-cat-subline-unavailable">
              <SectionState status="unavailable" label={copy.category.crumbRoot} reason={categoriesSection.reason}>
                {null}
              </SectionState>
            </div>
          )}
        </div>
        <div data-testid="ex-cat-plan">
          <FilterChips
            options={[
              { value: "direct", label: copy.category.planDirect },
              { value: "regular", label: copy.category.planRegular },
            ]}
            value={[plan]}
            exclusive
            ariaLabel={`${copy.category.planDirect} / ${copy.category.planRegular}`}
            onChange={([nextPlan]) => {
              if (nextPlan === "direct" || nextPlan === "regular") {
                updateParams({ plan: nextPlan, page: 1 });
              }
            }}
          />
        </div>
      </header>

      <CategoryExplainer explainer={shown?.explainer ?? null} />

      {listSection.status === "loading" && !showTable && (
        <div data-testid="ex-cat-loading">
          <SectionState status="loading" label={copy.category.colFund}>
            {null}
          </SectionState>
        </div>
      )}

      {listSection.status === "error" && (
        <div data-testid="ex-cat-error">
          <SectionState status="error" label={copy.category.colFund} onRetry={retryProblems}>
            {null}
          </SectionState>
        </div>
      )}

      {listSection.status === "unavailable" && (
        <div data-testid="ex-cat-unavailable">
          <SectionState status="unavailable" label={copy.category.colFund} reason={listSection.reason}>
            {null}
          </SectionState>
        </div>
      )}

      {listSection.status === "ready" && shown !== null && shown.total === 0 && (
        <div data-testid="ex-cat-empty">
          <EmptyState title={copy.category.emptyTitle} description={copy.category.emptyDescription} />
        </div>
      )}

      {showTable && shown && (
        <section
          style={{
            display: "grid",
            gap: "var(--space-3)",
            padding: "var(--space-4)",
            background: "var(--ui-elevated)",
            border: "1px solid var(--ui-border)",
            borderRadius: "var(--radius-lg)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "flex-end" }}>
            <select
              data-testid="ex-cat-sort"
              aria-label={copy.category.sortLabel.replace("{column}", SORT_LABELS[sort])}
              value={sort}
              onChange={(event) => handleSelectSort(event.target.value as ListSortKey)}
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
              style={{
                padding: "var(--space-1) var(--space-2)",
                borderRadius: "var(--radius-sm)",
                border: "1px solid var(--ui-border)",
                background: "var(--ui-card)",
                color: "var(--ui-text)",
                fontFamily: "var(--font-body)",
                fontSize: "var(--type-caption-size)",
              }}
            >
              {sortOptions.map((optionKey) => (
                <option key={optionKey} value={optionKey}>
                  {SORT_LABELS[optionKey]}
                </option>
              ))}
            </select>
          </div>

          {shown.stale && shown.as_of && (
            <div data-testid="ex-cat-stale" role="status">
              <StaleNotice asOf={shown.as_of} />
            </div>
          )}

          <div data-testid="ex-cat-table" aria-busy={rowsLoading} style={{ overflowX: "auto" }}>
            <RankedFundTable
              rows={shown.rows}
              total={shown.total}
              sort={{ key: sort, dir }}
              onSort={handleColumnSort}
              rankVisible={rankVisible}
              scoreVisible={scoreVisible}
              idPrefix="ex-cat"
              ariaLabel={titleName ? copy.category.title.replace("{name}", titleName) : undefined}
              loading={rowsLoading}
            />
          </div>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "var(--space-3)",
              flexWrap: "wrap",
            }}
          >
            <p
              data-testid="ex-cat-footnote"
              style={{
                margin: 0,
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {copy.category.footnote.replace("{plan}", footnotePlan).replace("{date}", listAsOf)}
            </p>
            <div data-testid="ex-cat-pagination">
              <Pagination
                page={Math.min(page, totalPages)}
                pages={totalPages}
                onPage={(nextPage) => updateParams({ page: nextPage })}
              />
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
