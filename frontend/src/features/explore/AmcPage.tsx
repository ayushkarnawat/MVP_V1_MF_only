import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { shortCategory } from "@/features/individual-fund/fundFormat";
import { paths } from "@/shell/nav/paths";
import type { AmcPageProps } from "./AmcPage.props";
import { AmcHeader } from "./components/AmcHeader";
import { CompareTray } from "./components/CompareTray";
import { EmptyState } from "./components/EmptyState";
import { Pagination } from "./components/Pagination";
import { RankedFundTable } from "./components/RankedFundTable";
import type { ListSortKey } from "./components/RankedFundTable.props";
import { StaleNotice } from "./components/StaleNotice";
import { exploreCopy as copy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import { useExploreScope, withScope } from "./useExploreScope";
import type { AmcDirectory, CategoriesResult, ExplorePlan, FundList } from "./types";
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

export function AmcPage(_props: AmcPageProps) {
  const { amcKey = "" } = useParams<{ amcKey: string }>();
  const [searchParams, setSearchParams] = useSearchParams();

  const [seen, setSeen] = useState({ key: "", score: false });
  const seenNow = seen.key === amcKey ? seen : { key: amcKey, score: false };
  const [lastList, setLastList] = useState<{ key: string; data: FundList } | null>(null);
  const [lastSummary, setLastSummary] = useState<{
    key: string;
    summary: AmcDirectory["rows"][number];
    asOf: string | null;
  } | null>(null);

  const plan = parsePlan(searchParams.get("plan"));
  const requestedSort = parseSort(searchParams.get("sort"));
  const sortHidden = requestedSort === "score" && !seenNow.score;
  const sort = sortHidden ? DEFAULT_SORT : requestedSort;
  const dir = sortHidden ? FIRST_DIR[DEFAULT_SORT] : parseDir(searchParams.get("dir"), sort);
  const page = parsePage(searchParams.get("page"));

  const scope = useExploreScope();
  const amcsSection = useExploreSection<AmcDirectory>(withScope(`/explore/amcs?plan=${plan}`, scope));
  const categoriesSection = useExploreSection<CategoriesResult>(withScope("/explore/categories", scope));
  const listPath = withScope(`/explore/amcs/${encodeURIComponent(amcKey)}/funds?plan=${plan}&sort=${sort}&dir=${dir}&page=${page}&size=${PAGE_SIZE}`, scope);
  const listSection = useExploreSection<FundList>(listPath);

  const listData = listSection.status === "ready" ? listSection.data : null;
  if (listData) {
    const score = seenNow.score || listData.rows.some((row) => row.score !== null);
    if (seen.key !== amcKey || score !== seen.score) {
      setSeen({ key: amcKey, score });
    }
    if (lastList?.data !== listData) setLastList({ key: amcKey, data: listData });
  }
  const shown: FundList | null = listData ?? (lastList?.key === amcKey ? lastList.data : null);

  const scoreVisible = seenNow.score;
  const readySummary =
    amcsSection.status === "ready"
      ? amcsSection.data?.rows.find((row) => row.key === amcKey)
      : undefined;
  if (readySummary && lastSummary?.summary !== readySummary) {
    setLastSummary({ key: amcKey, summary: readySummary, asOf: amcsSection.data?.as_of ?? null });
  }
  // A plan change sends the directory call back to loading; keep the header mounted from the
  // last loaded summary so the plan chips don't unmount and drop keyboard focus.
  const keptSummary = amcsSection.status === "loading" && lastSummary?.key === amcKey ? lastSummary : null;
  const amcSummary = readySummary ?? keptSummary?.summary;
  const summaryAsOf = readySummary ? (amcsSection.data?.as_of ?? null) : (keptSummary?.asOf ?? null);
  const notFound = amcsSection.status === "ready" && !amcSummary;

  const totalPages = shown && shown.size > 0 ? Math.ceil(shown.total / shown.size) : 0;
  const overshoot =
    listSection.status === "ready" && shown !== null && shown.total > 0 && totalPages > 0 && page > totalPages;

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
    if (amcsSection.status === "error") amcsSection.retry();
  }

  const sortOptions: ListSortKey[] = [
    "ret_3y",
    "ret_1y",
    "ret_5y",
    "cost",
    "size",
    "name",
    ...(scoreVisible ? (["score"] as const) : []),
  ];

  const categoryMap: Record<string, string> = {};
  if (categoriesSection.status === "ready" && categoriesSection.data) {
    for (const cat of categoriesSection.data.rows) {
      categoryMap[cat.key] = shortCategory(cat.name);
    }
  }
  const categoryNames: Record<string, string> = {};
  if (shown) {
    for (const row of shown.rows) {
      if (row.category_key) {
        categoryNames[row.category_key] = categoryMap[row.category_key] ?? "";
      }
    }
  }

  const planLabel = plan === "regular" ? copy.category.planRegular : copy.category.planDirect;
  const showTable =
    !notFound &&
    (listSection.status === "ready" || listSection.status === "loading") &&
    shown !== null &&
    shown.total > 0;
  const rowsLoading = listSection.status === "loading" || overshoot;
  const listAsOf = formatDisplayDate(shown?.as_of);
  const footnotePlan =
    shown?.plan === "regular" ? copy.category.planRegular : shown ? copy.category.planDirect : planLabel;

  return (
    <div
      data-testid="ex-amc-page"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      {/* X3-12: the compare tray strip sits at the top of every Explore list page; it renders nothing when empty. */}
      <CompareTray />
      {amcSummary && (
        <AmcHeader
          name={amcSummary.name}
          fundCount={amcSummary.fund_count}
          plan={plan}
          onPlan={(nextPlan) => updateParams({ plan: nextPlan, page: 1 })}
          asOf={shown?.as_of ?? summaryAsOf}
          totalAum={amcSummary.total_aum}
          averageRet3y={amcSummary.average_ret_3y}
        />
      )}

      {amcsSection.status === "error" && listSection.status !== "error" && (
        <div data-testid="ex-amc-error">
          <SectionState status="error" label={copy.category.crumbRoot} onRetry={amcsSection.retry}>
            {null}
          </SectionState>
        </div>
      )}

      {amcsSection.status === "unavailable" && listSection.status !== "unavailable" && (
        <div data-testid="ex-amc-unavailable">
          <SectionState status="unavailable" label={copy.category.crumbRoot} reason={amcsSection.reason}>
            {null}
          </SectionState>
        </div>
      )}

      {notFound && (
        <div
          data-testid="ex-amc-not-found"
          role="region"
          aria-label={copy.amc.notFoundTitle}
          style={{ display: "grid", gap: "var(--space-3)" }}
        >
          <EmptyState title={copy.amc.notFoundTitle} description={copy.amc.notFoundDescription} />
          <Link
            to={paths.explore.root()}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
            style={{
              justifySelf: "start",
              color: "var(--ui-text)",
              fontSize: "var(--type-body-size)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            {copy.category.crumbRoot}
          </Link>
        </div>
      )}

      {!notFound && (
        <>
          {listSection.status === "loading" && !showTable && (
            <div data-testid="ex-amc-loading">
              <SectionState status="loading" label={copy.category.colFund}>
                {null}
              </SectionState>
            </div>
          )}

          {listSection.status === "error" && (
            <div data-testid="ex-amc-error">
              <SectionState status="error" label={copy.category.colFund} onRetry={retryProblems}>
                {null}
              </SectionState>
            </div>
          )}

          {listSection.status === "unavailable" && (
            <div data-testid="ex-amc-unavailable">
              <SectionState status="unavailable" label={copy.category.colFund} reason={listSection.reason}>
                {null}
              </SectionState>
            </div>
          )}

          {listSection.status === "ready" && shown !== null && shown.total === 0 && (
            <div data-testid="ex-amc-empty">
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
                  data-testid="ex-amc-sort"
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
                <div data-testid="ex-amc-stale" role="status">
                  <StaleNotice asOf={shown.as_of} />
                </div>
              )}

              <div data-testid="ex-amc-table" aria-busy={rowsLoading} style={{ overflowX: "auto" }}>
                <RankedFundTable
                  rows={shown.rows}
                  total={shown.total}
                  sort={{ key: sort, dir }}
                  onSort={handleColumnSort}
                  rankVisible={false}
                  showRank={false}
                  scoreVisible={scoreVisible}
                  secondLine="category"
                  categoryNames={categoryNames}
                  idPrefix="ex-amc"
                  ariaLabel={amcSummary?.name}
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
                  data-testid="ex-amc-footnote"
                  style={{
                    margin: 0,
                    fontSize: "var(--type-caption-size)",
                    lineHeight: "var(--type-caption-line-height)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {copy.category.footnote.replace("{plan}", footnotePlan).replace("{date}", listAsOf)}
                </p>
                <div data-testid="ex-amc-pagination">
                  <Pagination
                    page={Math.min(page, totalPages)}
                    pages={totalPages}
                    onPage={(nextPage) => updateParams({ page: nextPage })}
                  />
                </div>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
