import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { ApiError } from "@/lib/apiClient";
import { paths } from "@/shell/nav/paths";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { getCategories, getCompare } from "./api";
import { COMPARE_MAX, parseCompareIds } from "./compareIds";
import { CompareAddFund } from "./components/CompareAddFund";
import { CompareTable } from "./components/CompareTable";
import { EmptyState } from "./components/EmptyState";
import { SectionUnavailable } from "./components/SectionUnavailable";
import { exploreCompareCopy as copy } from "./exploreCopy";
import type { CompareResult } from "./types";
import { useExploreScope } from "./useExploreScope";
import type { FundComparePageProps } from "./FundComparePage.props";

type LoadState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; data: CompareResult; idsKey: string }
  | { status: "not_found" }
  | { status: "invalid" }
  | { status: "error" };

type PendingFocus =
  | { type: "add-button" }
  | { type: "col"; schemeId: string; forIdsKey: string }
  | null;

export default function FundComparePage(_props: FundComparePageProps) {
  const location = useLocation();
  const navigate = useNavigate();

  const { ids, tooMany } = useMemo(
    () => parseCompareIds(location.search),
    [location.search]
  );
  const idsKey = ids.join(",");
  const scope = useExploreScope();
  const isFull = ids.length >= COMPARE_MAX;

  const [addOpen, setAddOpen] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const [state, setState] = useState<LoadState>(() =>
    ids.length === 0 ? { status: "idle" } : { status: "loading" }
  );
  const [categoryNames, setCategoryNames] = useState<Record<string, string>>({});

  const addButtonRef = useRef<HTMLButtonElement | null>(null);
  const tableContainerRef = useRef<HTMLDivElement | null>(null);
  const emptyRef = useRef<HTMLDivElement | null>(null);
  const pendingFocusRef = useRef<PendingFocus>(null);

  useEffect(() => {
    const controller = new AbortController();
    getCategories(undefined, controller.signal)
      .then((res) => {
        if (controller.signal.aborted) return;
        setCategoryNames(
          Object.fromEntries(res.rows.map((row) => [row.key, row.name]))
        );
      })
      .catch(() => {
        // Missing category names fall back to a dash in CompareTable.
      });
    return () => {
      controller.abort();
    };
  }, []);

  useEffect(() => {
    if (ids.length === 0) {
      setState({ status: "idle" });
      return;
    }

    const controller = new AbortController();
    setState({ status: "loading" });

    getCompare(ids, scope === "family" ? undefined : { scope }, controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        setState({ status: "ready", data, idsKey });
      })
      .catch((err: unknown) => {
        if (
          controller.signal.aborted ||
          (err instanceof DOMException && err.name === "AbortError")
        ) {
          return;
        }
        if (err instanceof ApiError) {
          const code =
            typeof err.payload === "object" && err.payload !== null && "code" in err.payload
              ? (err.payload as { code?: unknown }).code
              : undefined;
          if (err.status === 404 && code === "scheme_not_found") {
            setState({ status: "not_found" });
            return;
          }
          if (err.status === 422 && (code === "invalid_id" || code === "no_ids")) {
            setState({ status: "invalid" });
            return;
          }
        }
        setState({ status: "error" });
      });

    return () => {
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idsKey, scope, retryTick]);

  useEffect(() => {
    const pending = pendingFocusRef.current;
    if (!pending) return;

    if (pending.type === "add-button") {
      pendingFocusRef.current = null;
      // Removing the last fund unmounts the header Add button, so focus
      // moves to the empty state's own action instead of being lost.
      if (idsKey === "") {
        emptyRef.current?.querySelector<HTMLButtonElement>("button")?.focus();
      } else {
        addButtonRef.current?.focus();
      }
      return;
    }

    if (
      pending.type === "col" &&
      state.status === "ready" &&
      state.idsKey === pending.forIdsKey
    ) {
      const cols = tableContainerRef.current?.querySelectorAll<HTMLElement>(
        '[data-testid="ex-compare-col"]'
      );
      if (cols && cols.length > 0) {
        const idx = state.data.rows.findIndex(
          (row) => row.scheme_id === pending.schemeId
        );
        const target = idx !== -1 ? cols[idx] : cols[cols.length - 1];
        target?.focus();
      }
      pendingFocusRef.current = null;
    }
  }, [idsKey, state]);

  function handleRemove(schemeId: string) {
    const remaining = ids.filter((id) => id !== schemeId);
    pendingFocusRef.current = { type: "add-button" };
    navigate(paths.explore.compare(remaining), { replace: true });
  }

  function handleAdd(schemeId: string) {
    setAddOpen(false);
    if (ids.includes(schemeId) || ids.length >= COMPARE_MAX) return;
    const nextIds = [...ids, schemeId];
    pendingFocusRef.current = {
      type: "col",
      schemeId,
      forIdsKey: nextIds.join(","),
    };
    navigate(paths.explore.compare(nextIds), { replace: true });
  }

  return (
    <div
      data-testid="ex-compare-page"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <header
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-3)",
        }}
      >
        <div style={{ display: "grid", gap: "var(--space-1)" }}>
          <h1
            data-testid="ex-compare-title"
            style={{
              margin: 0,
              fontFamily: "var(--font-display)",
              fontSize: "var(--type-h1-size)",
              fontWeight: "var(--type-h1-weight)",
              lineHeight: "var(--type-h1-line-height)",
              color: "var(--ui-text)",
            }}
          >
            {copy.title}
          </h1>
          <p
            data-testid="ex-compare-subtitle"
            style={{
              margin: 0,
              fontSize: "var(--type-body-size)",
              lineHeight: "var(--type-body-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.subline}
          </p>
        </div>

        {ids.length > 0 && (
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: "var(--space-2)",
            }}
          >
            {isFull && (
              <span
                style={{
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {copy.addFull}
              </span>
            )}
            <button
              ref={addButtonRef}
              type="button"
              data-testid="ex-compare-add-button"
              aria-disabled={isFull ? "true" : undefined}
              aria-expanded={addOpen}
              onClick={() => {
                if (!isFull) setAddOpen((prev) => !prev);
              }}
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
              style={{
                padding: "var(--space-2) var(--space-3)",
                borderRadius: "var(--radius-sm)",
                border: isFull
                  ? "1px solid var(--ui-disabled-border)"
                  : "1px solid var(--ui-border)",
                backgroundColor: "var(--ui-elevated)",
                color: isFull ? "var(--ui-disabled-text)" : "var(--ui-text)",
                fontFamily: "var(--font-body)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-h2-weight)",
                cursor: isFull ? "not-allowed" : "pointer",
                whiteSpace: "nowrap",
              }}
            >
              {copy.addFund}
            </button>
          </div>
        )}
      </header>

      {addOpen && !isFull && (
        <CompareAddFund selectedIds={ids} full={isFull} onAdd={handleAdd} />
      )}

      {tooMany && (
        <p
          role="status"
          data-testid="ex-compare-toomany"
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.tooMany}
        </p>
      )}

      {ids.length === 0 && (
        <div ref={emptyRef} data-testid="ex-compare-empty">
          <EmptyState
            title={copy.emptyTitle}
            description={copy.emptyDescription}
            actionLabel={copy.addFund}
            onAction={() => setAddOpen(true)}
          />
        </div>
      )}

      {ids.length > 0 && state.status === "loading" && (
        <div data-testid="ex-compare-loading">
          <SectionState status="loading" label={copy.title}>
            {null}
          </SectionState>
        </div>
      )}

      {ids.length > 0 && state.status === "not_found" && (
        <SectionUnavailable title={copy.title} headline={copy.notFoundTitle} />
      )}

      {ids.length > 0 && state.status === "invalid" && (
        <SectionUnavailable title={copy.title} headline={copy.invalidTitle} />
      )}

      {ids.length > 0 && state.status === "error" && (
        <div data-testid="ex-compare-error">
          <SectionState
            status="error"
            label={copy.title}
            onRetry={() => setRetryTick((tick) => tick + 1)}
          >
            {null}
          </SectionState>
        </div>
      )}

      {ids.length > 0 && state.status === "ready" && (
        <div ref={tableContainerRef}>
          <CompareTable
            data={state.data}
            categoryNames={categoryNames}
            onRemove={handleRemove}
          />
        </div>
      )}
    </div>
  );
}
