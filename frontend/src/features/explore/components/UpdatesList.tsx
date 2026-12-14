import { useEffect, useState, type CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate } from "@/lib/format";
import { getFundUpdates } from "../api";
import { exploreCopy, exploreNewsCopy as copy } from "../exploreCopy";
import type { FundUpdates, FundUpdatesUnavailable, UpdateFilterKind } from "../types";
import { UpdateFilters } from "./UpdateFilters";
import type { UpdatesListProps } from "./UpdatesList.props";

function fill(template: string, values: Record<string, string>) {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? "");
}

export function UpdatesList({ schemeId }: UpdatesListProps) {
  const [prevSchemeId, setPrevSchemeId] = useState(schemeId);
  const [filterKind, setFilterKind] = useState<UpdateFilterKind | null>(null);
  const [retryTick, setRetryTick] = useState(0);
  const [state, setState] = useState<{
    schemeId: string;
    status: "loading" | "ready" | "error";
    data: FundUpdates | FundUpdatesUnavailable | null;
    isFiltering: boolean;
  }>({
    schemeId,
    status: "loading",
    data: null,
    isFiltering: false,
  });

  if (schemeId !== prevSchemeId) {
    setPrevSchemeId(schemeId);
    setFilterKind(null);
    setState({
      schemeId,
      status: "loading",
      data: null,
      isFiltering: false,
    });
  }

  useEffect(() => {
    const controller = new AbortController();
    setState((prev) => {
      const sameSchemeWithData = prev.schemeId === schemeId && prev.data !== null && prev.status === "ready";
      if (sameSchemeWithData) {
        return { ...prev, isFiltering: true };
      }
      return { schemeId, status: "loading", data: null, isFiltering: false };
    });

    getFundUpdates(schemeId, filterKind ?? undefined, controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        setState({
          schemeId,
          status: "ready",
          data: result,
          isFiltering: false,
        });
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setState({
          schemeId,
          status: "error",
          data: null,
          isFiltering: false,
        });
      });

    return () => {
      controller.abort();
    };
  }, [schemeId, filterKind, retryTick]);

  const rootStyle: CSSProperties = {
    display: "flex",
    flexDirection: "column",
    gap: "var(--space-3)",
  };

  const messageStyle: CSSProperties = {
    margin: 0,
    fontFamily: "var(--type-caption-font)",
    fontSize: "var(--type-caption-size)",
    lineHeight: "var(--type-caption-line-height)",
    color: "var(--ui-text-muted)",
  };

  if (state.status === "loading" && !state.data) {
    return (
      <div data-testid="ex-news-card" style={rootStyle}>
        <div data-testid="ex-news-loading">
          <SectionState status="loading" label={exploreCopy.tabs.news}>
            {null}
          </SectionState>
        </div>
      </div>
    );
  }

  if (state.status === "error" || !state.data) {
    return (
      <div data-testid="ex-news-card" style={rootStyle}>
        <div data-testid="ex-news-error">
          <SectionState
            status="error"
            label={exploreCopy.tabs.news}
            onRetry={() => setRetryTick((t) => t + 1)}
          >
            {null}
          </SectionState>
        </div>
      </div>
    );
  }

  const { data } = state;

  if (data.status === "unavailable" || (data.kind === null && data.items.length === 0)) {
    return (
      <div data-testid="ex-news-card" style={rootStyle}>
        <p data-testid="ex-news-unavailable" style={messageStyle}>
          {copy.noUpdates}
        </p>
      </div>
    );
  }

  return (
    <div data-testid="ex-news-card" style={rootStyle}>
      <UpdateFilters
        counts={data.kind_counts}
        value={filterKind}
        onChange={setFilterKind}
      />

      {data.kind !== null && data.items.length === 0 ? (
        <p data-testid="ex-news-empty" style={messageStyle}>
          {fill(copy.filteredEmpty, { kind: copy.kindLabels[data.kind] })}
        </p>
      ) : (
        <ul
          aria-busy={state.isFiltering ? "true" : undefined}
          style={{
            listStyle: "none",
            margin: 0,
            padding: 0,
            display: "flex",
            flexDirection: "column",
            gap: "var(--space-3)",
          }}
        >
          {data.items.map((item) => (
            <li
              key={item.id}
              data-testid="ex-news-item"
              data-kind={item.kind}
              data-origin={item.origin}
              style={{
                background: "var(--ui-elevated)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-lg)",
                padding: "var(--space-3) var(--space-4)",
                display: "flex",
                flexDirection: "column",
                gap: "var(--space-1)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  gap: "var(--space-2)",
                }}
              >
                <span
                  data-testid="ex-news-kind"
                  style={{
                    textTransform: "uppercase",
                    background: "var(--pos-bg)",
                    color: "var(--pos-text)",
                    borderRadius: "999px",
                    padding: "var(--space-1) var(--space-2)",
                    fontFamily: "var(--type-caption-font)",
                    fontSize: "var(--type-caption-size)",
                    fontWeight: "var(--type-h1-weight)",
                    lineHeight: "var(--type-caption-line-height)",
                  }}
                >
                  {copy.kindLabels[item.kind]}
                </span>
                {item.official && (
                  <span
                    data-testid="ex-news-official"
                    style={{
                      textTransform: "uppercase",
                      background: "var(--ui-card)",
                      color: "var(--ui-text-muted)",
                      borderRadius: "999px",
                      padding: "var(--space-1) var(--space-2)",
                      fontFamily: "var(--type-caption-font)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-h1-weight)",
                      lineHeight: "var(--type-caption-line-height)",
                    }}
                  >
                    {copy.official}
                  </span>
                )}
              </div>

              <p
                data-testid="ex-news-headline"
                style={{
                  margin: 0,
                  fontFamily: "var(--type-body-medium-font)",
                  fontSize: "var(--type-body-medium-size)",
                  fontWeight: "var(--type-body-medium-weight)",
                  lineHeight: "var(--type-body-medium-line-height)",
                  color: "var(--ui-text)",
                }}
              >
                {item.headline}
              </p>

              <p
                style={{
                  margin: 0,
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  gap: "var(--space-2)",
                  fontFamily: "var(--type-caption-font)",
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                <span data-testid="ex-news-meta">
                  {fill(copy.meta, {
                    source: item.source_label,
                    date: formatDate(item.occurred_on),
                  })}
                </span>
                {item.url !== null && /^https?:\/\//i.test(item.url) && (
                  <a
                    data-testid="ex-news-read"
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={fill(copy.readName, { headline: item.headline })}
                    className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                    style={{
                      fontWeight: "var(--type-h1-weight)",
                      color: "var(--pos-text)",
                      textDecoration: "none",
                      borderRadius: "var(--radius-sm)",
                    }}
                  >
                    {copy.read}
                  </a>
                )}
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
