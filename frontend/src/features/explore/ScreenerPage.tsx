import { useEffect, useId, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { compareDecimalStrings } from "@/lib/decimal";
import { getAmcs, getCategories, getScreener } from "./api";
import { AppliedFilters } from "./components/AppliedFilters";
import { CompareTray } from "./components/CompareTray";
import { EmptyFilterResult } from "./components/EmptyFilterResult";
import { EmptyState } from "./components/EmptyState";
import { ListStaleNotice } from "./components/ListStaleNotice";
import { Pagination } from "./components/Pagination";
import { ScreenerFilters } from "./components/ScreenerFilters";
import { ScreenerTable } from "./components/ScreenerTable";
import type { SortState } from "./components/SortableTable";
import { exploreScreenerPageCopy as copy } from "./exploreCopy";
import {
  DEFAULT_SCREENER_FILTERS,
  SCREENER_HISTORY_YEARS,
  toScreenerQuery,
  type ScreenerFilterValues,
} from "./screenerFilters";
import type { ScreenerResult, ScreenerRisk } from "./types";
import { useDebouncedValue } from "./useDebouncedValue";
import { useExploreScope } from "./useExploreScope";

type SortKey = keyof typeof copy.sortLabels;

const BASE_SORT_KEYS: readonly SortKey[] = [
  "ret_3y",
  "ret_1y",
  "ret_5y",
  "cost",
  "size",
  "name",
];
const ALL_SORT_KEYS: readonly SortKey[] = [...BASE_SORT_KEYS, "score"];
const ALLOWED_SORT_SET = new Set<string>(ALL_SORT_KEYS);
const POSITIVE_DECIMAL_RE = /^\d+(?:\.\d+)?$/;
// API bounds: screener._validate and lists._validate.
const API_COST_MAX = "10";
const API_RETURN_MAX = "500";
const API_PAGE_MAX = 10000;

type ParsedAddress = {
  values: ScreenerFilterValues;
  sort: SortKey;
  dir: "asc" | "desc";
  page: number;
};

function parsePositiveDecimal(raw: string | null, max?: string): string | null {
  return raw !== null && POSITIVE_DECIMAL_RE.test(raw) &&
    (max === undefined || compareDecimalStrings(raw, max) <= 0) ? raw : null;
}

function parseScreenerAddress(params: URLSearchParams): ParsedAddress {
  const category = params.get("category") || null;
  const amc = params.get("amc") || null;
  const plan = params.get("plan") === "regular" ? "regular" : "direct";
  const rawRisk = params.get("risk");
  const risk: ScreenerRisk | null =
    rawRisk === "low" || rawRisk === "moderate" || rawRisk === "high" ? rawRisk : null;
  const costMax = parsePositiveDecimal(params.get("cost_max"), API_COST_MAX);
  const sizeMin = parsePositiveDecimal(params.get("size_min"));
  const ret3yMin = parsePositiveDecimal(params.get("ret3y_min"), API_RETURN_MAX);

  const rawHistory = params.get("history_min");
  const historyNum = rawHistory !== null && /^\d+$/.test(rawHistory) ? Number(rawHistory) : NaN;
  const historyMin = SCREENER_HISTORY_YEARS.includes(historyNum) ? historyNum : null;

  const rawSort = params.get("sort");
  const sort: SortKey = rawSort !== null && ALLOWED_SORT_SET.has(rawSort) ? (rawSort as SortKey) : "ret_3y";
  const dir: "asc" | "desc" = params.get("dir") === "asc" ? "asc" : "desc";

  const rawPage = params.get("page");
  const parsedPage = rawPage !== null && /^\d+$/.test(rawPage) ? Number(rawPage) : 1;
  const page = parsedPage >= 1 && parsedPage <= API_PAGE_MAX ? parsedPage : 1;

  return {
    values: { category, amc, plan, costMax, sizeMin, ret3yMin, risk, historyMin },
    sort,
    dir,
    page,
  };
}

function toSearchParams(
  values: ScreenerFilterValues,
  sort: SortKey,
  dir: "asc" | "desc",
  page: number,
): URLSearchParams {
  const next = new URLSearchParams();
  if (values.category !== null) next.set("category", values.category);
  if (values.amc !== null) next.set("amc", values.amc);
  if (values.plan !== "direct") next.set("plan", values.plan);
  if (values.costMax !== null) next.set("cost_max", values.costMax);
  if (values.sizeMin !== null) next.set("size_min", values.sizeMin);
  if (values.ret3yMin !== null) next.set("ret3y_min", values.ret3yMin);
  if (values.risk !== null) next.set("risk", values.risk);
  if (values.historyMin !== null) next.set("history_min", String(values.historyMin));
  if (sort !== "ret_3y") next.set("sort", sort);
  if (dir !== "desc") next.set("dir", dir);
  if (page > 1) next.set("page", String(page));
  return next;
}

function firstDirFor(key: SortKey): "asc" | "desc" {
  return key === "name" || key === "cost" ? "asc" : "desc";
}

export default function ScreenerPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const sortSelectId = useId();
  const pageRef = useRef<HTMLDivElement | null>(null);

  const scope = useExploreScope();
  const parsed = useMemo(() => parseScreenerAddress(searchParams), [searchParams]);
  const [data, setData] = useState<ScreenerResult | null>(null);
  const [dataKey, setDataKey] = useState<string | null>(null);
  const showScore = data !== null && data.rows.some((row) => row.score !== null);
  // The API rejects sort=score when the list carries no scores, so an address asking for it
  // is only honoured once a loaded answer has scores; until then the default sort is sent.
  const activeSort: SortKey = parsed.sort === "score" && !showScore ? "ret_3y" : parsed.sort;
  const query = useMemo(
    () =>
      toScreenerQuery(parsed.values, {
        sort: activeSort,
        dir: parsed.dir,
        page: parsed.page,
        size: 25,
        ...(scope === "family" ? {} : { scope }),
      }),
    [parsed, activeSort, scope],
  );
  const debouncedQuery = useDebouncedValue(query, 300);
  // an answer is shown as current only for the query that produced it (FIX-FE F5)
  const queryKey = JSON.stringify(query);
  const isCurrent = dataKey === queryKey;

  const [categories, setCategories] = useState<Array<{ value: string; label: string }>>([]);
  const [amcs, setAmcs] = useState<Array<{ value: string; label: string }>>([]);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [retryTick, setRetryTick] = useState(0);
  const pagePastEnd = data !== null && data.total > 0 && data.rows.length === 0 &&
    data.page > Math.ceil(data.total / data.size);

  useEffect(() => {
    // a page past the end moves to the last page (FIX-FE F7)
    if (isCurrent && status === "ready" && pagePastEnd && data !== null) {
      setSearchParams(toSearchParams(parsed.values, parsed.sort, parsed.dir, Math.ceil(data.total / data.size)), {
        replace: true,
      });
    }
  }, [isCurrent, status, pagePastEnd, data, parsed, setSearchParams]);

  useEffect(() => {
    const controller = new AbortController();
    getCategories(undefined, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setCategories(res.rows.map((row) => ({ value: row.key, label: row.name })));
        }
      })
      .catch(() => {
        // Keep Any-only options when categories fail.
      });
    getAmcs(undefined, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setAmcs(res.rows.map((row) => ({ value: row.key, label: row.name })));
        }
      })
      .catch(() => {
        // Keep Any-only options when AMCs fail.
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setStatus("loading");
    getScreener(debouncedQuery, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setData(res);
          setDataKey(JSON.stringify(debouncedQuery));
          setStatus("ready");
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setStatus("error");
        }
      });
    return () => controller.abort();
  }, [debouncedQuery, retryTick]);

  useEffect(() => {
    if (isCurrent && status === "ready" && data !== null && !showScore && parsed.sort === "score") {
      setSearchParams(toSearchParams(parsed.values, "ret_3y", parsed.dir, parsed.page), {
        replace: true,
      });
    }
  }, [isCurrent, status, data, showScore, parsed, setSearchParams]);

  const handleFiltersChange = (nextValues: ScreenerFilterValues) => {
    setSearchParams(toSearchParams(nextValues, parsed.sort, parsed.dir, 1), { replace: true });
  };

  const handleSort = (next: SortState) => {
    const key = ALLOWED_SORT_SET.has(next.key) ? (next.key as SortKey) : "ret_3y";
    setSearchParams(toSearchParams(parsed.values, key, next.dir, 1), { replace: true });
  };

  const handleSelectSort = (nextKey: string) => {
    const key = ALLOWED_SORT_SET.has(nextKey) ? (nextKey as SortKey) : "ret_3y";
    setSearchParams(toSearchParams(parsed.values, key, firstDirFor(key), 1), { replace: true });
  };

  const handlePage = (nextPage: number) => {
    setSearchParams(toSearchParams(parsed.values, parsed.sort, parsed.dir, nextPage));
  };

  const handleResetEmpty = () => {
    setSearchParams(toSearchParams(DEFAULT_SCREENER_FILTERS, parsed.sort, parsed.dir, 1), {
      replace: true,
    });
    pageRef.current?.querySelector<HTMLElement>('[data-testid="ex-screen-filter-category"]')?.focus();
  };

  const sortOptions = showScore ? ALL_SORT_KEYS : BASE_SORT_KEYS;
  const currentSortLabel = copy.sortLabels[activeSort] ?? copy.sortLabels.ret_3y;
  const [sortLabelText, sortGlyph] = copy.sortLabel.replace("{column}", currentSortLabel).split(" ▾");
  // Stable name for the select: the label copy without the chosen column or the glyph.
  const sortSelectName = copy.sortLabel
    .replace("{column}", "")
    .replace("▾", "")
    .replace(/[\s:]+$/, "")
    .trim();
  const isBusy = data !== null && (status === "loading" || !isCurrent || pagePastEnd);
  const countTotal = status === "loading" && data === null ? null : (data?.total ?? null);

  return (
    <div
      ref={pageRef}
      data-testid="ex-screen-page"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      {/* X3-12: the compare tray strip sits at the top of every Explore list page; it renders nothing when empty. */}
      <CompareTray />
      <header style={{ display: "grid", gap: "var(--space-1)" }}>
        <h1
          data-testid="ex-screen-title"
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h1-size)",
            fontWeight: "var(--type-h1-weight)",
            lineHeight: "var(--type-h1-line-height)",
          }}
        >
          {copy.title}
        </h1>
        <p
          data-testid="ex-screen-subtitle"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.subline}
        </p>
      </header>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "auto minmax(0, 1fr)",
          gap: "var(--space-3)",
          alignItems: "start",
        }}
      >
        <ScreenerFilters
          value={parsed.values}
          onChange={handleFiltersChange}
          categories={categories}
          amcs={amcs}
        />

        <div
          aria-busy={isBusy ? "true" : undefined}
          style={{
            display: "grid",
            gap: "var(--space-3)",
            padding: "var(--space-4)",
            borderRadius: "var(--radius-lg)",
            background: "var(--ui-card)",
          }}
        >
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "var(--space-2)",
            }}
          >
            <AppliedFilters
              values={parsed.values}
              categories={categories}
              amcs={amcs}
              total={countTotal}
              onChange={handleFiltersChange}
            />

            <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)" }}>
              <label
                htmlFor={sortSelectId}
                style={{
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {sortLabelText}
                {sortGlyph !== undefined && <span aria-hidden="true"> ▾</span>}
              </label>
              <select
                id={sortSelectId}
                data-testid="ex-screen-sort"
                value={activeSort}
                aria-label={sortSelectName}
                onChange={(event) => handleSelectSort(event.currentTarget.value)}
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  borderRadius: "var(--radius-sm)",
                  background: "var(--ui-elevated)",
                  color: "var(--ui-text)",
                  fontSize: "var(--type-caption-size)",
                  border: "1px solid var(--ui-disabled-border)",
                }}
              >
                {sortOptions.map((key) => (
                  <option key={key} value={key}>
                    {copy.sortLabels[key]}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {status === "loading" && data === null ? (
            <div data-testid="ex-screen-loading">
              <SectionState status="loading" label={copy.resultsLabel}>
                {null}
              </SectionState>
            </div>
          ) : status === "error" ? (
            <div data-testid="ex-screen-error">
              <SectionState
                status="error"
                label={copy.resultsLabel}
                onRetry={() => setRetryTick((tick) => tick + 1)}
              >
                {null}
              </SectionState>
            </div>
          ) : data !== null && data.total === 0 && data.hint === "loosen_filters" ? (
            <div data-testid="ex-screen-empty">
              <EmptyFilterResult onReset={handleResetEmpty} />
            </div>
          ) : data !== null && data.total === 0 ? (
            <div data-testid="ex-screen-nofunds">
              <EmptyState title={copy.noFundsTitle} description={copy.noFundsDescription} />
            </div>
          ) : data !== null ? (
            <>
              {data.stale && data.as_of && (
                <div data-testid="ex-screen-stale">
                  <ListStaleNotice stale={data.stale} asOf={data.as_of} />
                </div>
              )}
              <ScreenerTable
                rows={data.rows}
                sort={{ key: activeSort, dir: parsed.dir }}
                onSort={handleSort}
                showRisk={false}
                showScore={showScore}
              />
              {!pagePastEnd && <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: "var(--space-3)",
                  marginTop: "var(--space-2)",
                }}
              >
                <span
                  data-testid="ex-screen-showing"
                  style={{
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {copy.showing
                    .replace("{from}", String((data.page - 1) * data.size + 1))
                    .replace("{to}", String((data.page - 1) * data.size + data.rows.length))
                    .replace("{total}", String(data.total))}
                </span>
                <div data-testid="ex-screen-pagination">
                  <Pagination
                    page={data.page}
                    pages={Math.ceil(data.total / data.size)}
                    onPage={handlePage}
                  />
                </div>
              </div>}
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
