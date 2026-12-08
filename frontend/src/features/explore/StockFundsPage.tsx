import { useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { SchemeLogo } from "@/components/SchemeLogo";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate, formatPercent } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { getStockFunds } from "./api";
import { CompareTray } from "./components/CompareTray";
import { EmptyState } from "./components/EmptyState";
import { FilterChips } from "./components/FilterChips";
import { HeldBadge } from "./components/HeldBadge";
import { Pagination } from "./components/Pagination";
import { SortableTable, type SortableColumn } from "./components/SortableTable";
import {
  exploreCopy,
  exploreScreenerCopy,
  exploreStockCopy,
} from "./exploreCopy";
import { formatCrore } from "./exploreFormat";
import type { ExplorePlan, StockFundRow, StockFundsResult } from "./types";

const PAGE_SIZE = 25;

function parsePlan(raw: string | null): ExplorePlan {
  return raw === "regular" ? "regular" : "direct";
}

function parsePage(raw: string | null): number {
  if (!raw) return 1;
  const parsed = Number.parseInt(raw, 10);
  return Number.isFinite(parsed) && parsed >= 1 ? parsed : 1;
}

function lakhToCrore(value: string | null | undefined): string | null {
  if (value == null) return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  const match = trimmed.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return null;
  const [, sign, intPart, fracPart = ""] = match;
  const padded = intPart.padStart(3, "0");
  const newInt = padded.slice(0, -2);
  const newFrac = padded.slice(-2) + fracPart;
  return `${sign}${newInt}.${newFrac}`;
}

function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? "");
}

type LoadState =
  | { status: "loading"; data: null }
  | { status: "error"; data: null }
  | { status: "ready"; data: StockFundsResult };

export default function StockFundsPage() {
  const { isin = "" } = useParams<{ isin: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<LoadState>({ status: "loading", data: null });

  const plan = parsePlan(searchParams.get("plan"));
  const page = parsePage(searchParams.get("page"));

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading", data: null });

    getStockFunds(isin, { plan, page, size: PAGE_SIZE }, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setState({ status: "ready", data: result });
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setState({ status: "error", data: null });
        }
      });

    return () => controller.abort();
  }, [isin, plan, page, attempt]);

  const handlePlanChange = (next: string[]) => {
    const nextPlan: ExplorePlan = next[0] === "regular" ? "regular" : "direct";
    const updated = new URLSearchParams(searchParams);
    if (nextPlan === "regular") {
      updated.set("plan", "regular");
    } else {
      updated.delete("plan");
    }
    updated.delete("page");
    setSearchParams(updated);
  };

  const handlePageChange = (nextPage: number) => {
    const updated = new URLSearchParams(searchParams);
    if (nextPage > 1) {
      updated.set("page", String(nextPage));
    } else {
      updated.delete("page");
    }
    setSearchParams(updated);
  };

  const columns = useMemo<SortableColumn<StockFundRow>[]>(
    () => [
      {
        key: "fund",
        label: exploreStockCopy.colFund,
        sortable: false,
        align: "start",
        render: (row) => (
          <div style={{ display: "flex", alignItems: "center", gap: "var(--space-3)" }}>
            <SchemeLogo amcName={row.amc_name} schemeName={row.name} size="sm" />
            <div style={{ minWidth: 0 }}>
              <Link
                to={paths.explore.fund(row.scheme_id)}
                data-testid="ex-stock-row-link"
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
                style={{
                  color: "var(--ui-text)",
                  fontWeight: "var(--type-body-medium-weight)",
                  textDecoration: "none",
                  display: "block",
                }}
              >
                {row.name}
              </Link>
              <div
                style={{
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {row.amc_name}
              </div>
            </div>
            <HeldBadge held={row.held} />
          </div>
        ),
      },
      {
        key: "weight",
        label: exploreStockCopy.colWeight,
        sortable: false,
        align: "end",
        render: (row) => (
          <span data-testid="ex-stock-weight">
            {formatPercent(row.weight, { digits: 2 })}
          </span>
        ),
      },
      {
        key: "ret_1y",
        label: exploreStockCopy.col1y,
        sortable: false,
        align: "end",
        render: (row) => formatPercent(row.ret_1y, { digits: 1 }),
      },
      {
        key: "ret_3y",
        label: exploreStockCopy.col3y,
        sortable: false,
        align: "end",
        render: (row) => formatPercent(row.ret_3y, { digits: 1 }),
      },
      {
        key: "ret_5y",
        label: exploreStockCopy.col5y,
        sortable: false,
        align: "end",
        render: (row) => formatPercent(row.ret_5y, { digits: 1 }),
      },
      {
        key: "ter",
        label: exploreStockCopy.colCost,
        sortable: false,
        align: "end",
        render: (row) => formatPercent(row.ter, { digits: 2 }),
      },
      {
        key: "aum",
        label: exploreStockCopy.colSize,
        sortable: false,
        align: "end",
        render: (row) => formatCrore(lakhToCrore(row.aum)),
      },
      {
        key: "holdings_as_of",
        label: exploreStockCopy.colAsOf,
        sortable: false,
        align: "end",
        render: (row) => (
          <span data-testid="ex-stock-asof">{formatDate(row.holdings_as_of)}</span>
        ),
      },
    ],
    [],
  );

  const data = state.data;
  const stockTitle = data ? (data.stock_name ?? data.isin) : isin;
  const hasFunds = data !== null && data.total > 0 && data.rows.length > 0;
  const pages = data ? Math.ceil(data.total / (data.size || PAGE_SIZE)) : 0;

  const newestNavDate = useMemo(() => {
    if (!data?.rows.length) return null;
    return data.rows.reduce<string | null>(
      (latest, row) =>
        row.nav_date && (!latest || row.nav_date > latest) ? row.nav_date : latest,
      null,
    );
  }, [data]);

  const planLabel =
    plan === "regular" ? exploreCopy.variant.regular : exploreCopy.variant.direct;

  const sublineCount =
    data && data.total === 1
      ? exploreStockCopy.heldByOne
      : fill(exploreStockCopy.heldBy, { n: String(data?.total ?? 0) });

  return (
    <div
      data-testid="ex-stock-page"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      {/* X3-12: the compare tray strip sits at the top of every Explore list page; it renders nothing when empty. */}
      <CompareTray />
      <nav
        aria-label={exploreStockCopy.crumbRoot}
        data-testid="ex-stock-crumb"
        style={{
          display: "flex",
          alignItems: "center",
          gap: "var(--space-2)",
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        <Link
          to={paths.explore.root()}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
          style={{ color: "inherit", textDecoration: "none" }}
        >
          {exploreStockCopy.crumbRoot}
        </Link>
        <span aria-hidden="true">{exploreCopy.category.crumbSeparator}</span>
        <strong aria-current="page" style={{ color: "var(--ui-text)", fontWeight: "var(--type-body-medium-weight)" }}>
          {stockTitle}
        </strong>
      </nav>

      <header
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: "var(--space-4)",
        }}
      >
        <div style={{ display: "grid", gap: "var(--space-1)" }}>
          <h1
            data-testid="ex-stock-title"
            style={{
              margin: 0,
              fontFamily: "var(--type-h1-font)",
              fontSize: "var(--type-h1-size)",
              fontWeight: "var(--type-h1-weight)",
              lineHeight: "var(--type-h1-line-height)",
              color: "var(--ui-text)",
            }}
          >
            {stockTitle}
          </h1>
          {hasFunds && (
            <p
              data-testid="ex-stock-subline"
              style={{
                margin: 0,
                fontSize: "var(--type-body-size)",
                lineHeight: "var(--type-body-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {`${sublineCount} · ${exploreStockCopy.basis}`}
            </p>
          )}
        </div>

        <div data-testid="ex-stock-plan">
          <FilterChips
            exclusive
            ariaLabel={exploreScreenerCopy.plan}
            options={[
              { value: "direct", label: exploreCopy.variant.direct },
              { value: "regular", label: exploreCopy.variant.regular },
            ]}
            value={[plan]}
            onChange={handlePlanChange}
          />
        </div>
      </header>

      {state.status === "loading" && (
        <div data-testid="ex-stock-loading">
          <SectionState status="loading" label={stockTitle}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "error" && (
        <div data-testid="ex-stock-error">
          <SectionState
            status="error"
            label={stockTitle}
            onRetry={() => setAttempt((c) => c + 1)}
          >
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "ready" && !hasFunds && (
        <div data-testid="ex-stock-empty">
          <EmptyState
            title={
              state.data.reason === "unknown_isin"
                ? exploreStockCopy.notFoundTitle
                : exploreStockCopy.noHoldingsTitle
            }
            description={
              state.data.reason === "unknown_isin"
                ? exploreStockCopy.notFoundDescription
                : exploreStockCopy.noHoldingsDescription
            }
          />
        </div>
      )}

      {state.status === "ready" && hasFunds && state.data && (
        <section
          className="border border-[var(--ui-border)]"
          style={{
            display: "grid",
            gap: "var(--space-3)",
            background: "var(--ui-elevated)",
            borderRadius: "var(--radius-lg)",
            padding: "var(--space-4)",
          }}
        >
          <div data-testid="ex-stock-table" style={{ overflowX: "auto" }}>
            <SortableTable<StockFundRow>
              columns={columns}
              rows={data.rows}
              sort={null}
              onSort={() => {}}
              rowKey={(row) => row.scheme_id}
              rowTestId="ex-stock-row"
              ariaLabel={stockTitle}
            />
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "var(--space-3)",
              paddingTop: "var(--space-2)",
            }}
          >
            <div
              style={{
                display: "grid",
                gap: "var(--space-1)",
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {data.as_of && (
                <p data-testid="ex-stock-asof-line" style={{ margin: 0 }}>
                  {fill(exploreCopy.states.holdingsAsOf, {
                    date: formatDate(data.as_of),
                  })}
                </p>
              )}
              {newestNavDate && (
                <p data-testid="ex-stock-footnote" style={{ margin: 0 }}>
                  {fill(exploreStockCopy.footnote, {
                    plan: planLabel,
                    date: formatDate(newestNavDate),
                  })}
                </p>
              )}
              <p data-testid="ex-stock-caveat" style={{ margin: 0 }}>
                {exploreCopy.disclosureCaveat}
              </p>
            </div>

            {pages > 1 && (
              <div data-testid="ex-stock-pagination">
                <Pagination page={page} pages={pages} onPage={handlePageChange} />
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
