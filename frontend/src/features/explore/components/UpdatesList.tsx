import { useEffect, useState, type CSSProperties } from "react";
import { Link } from "react-router";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate } from "@/lib/format";
import { getFundUpdates } from "../api";
import { exploreCopy, exploreNewsCopy as copy } from "../exploreCopy";
import type { FundUpdates, FundUpdatesUnavailable, UpdateFilterKind, UpdateItem } from "../types";
import { UpdateFilters } from "./UpdateFilters";
import type { UpdatesListProps } from "./UpdatesList.props";

function fill(template: string, values: Record<string, string>) {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? "");
}

export function linkKind(item: Pick<UpdateItem, "url" | "link_kind">): "source" | "fund_page" | "none" {
  if (item.link_kind) return item.link_kind;
  if (item.url !== null && /^https?:\/\//i.test(item.url)) return "source";
  if (item.url !== null && item.url.startsWith("/") && !item.url.startsWith("//")) return "fund_page";
  return "none";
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
          className="divide-y divide-[var(--ui-divider)] rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4"
        >
          {data.items.map((item) => {
            const kind = linkKind(item);
            const hasLink = kind !== "none" && item.url !== null;
            return (
              <li
                key={item.id}
                data-testid="ex-news-item"
                data-kind={item.kind}
                data-origin={item.origin}
                data-link-kind={kind}
                className={`relative flex items-center justify-between gap-3 rounded-lg px-2 py-3 ${
                  hasLink ? "hover:bg-[var(--ui-row-hover)]" : ""
                }`}
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      data-testid="ex-news-kind"
                      className="rounded-full bg-[var(--pos-bg)] px-2 py-0.5 text-xs font-semibold uppercase text-[var(--pos-text)]"
                    >
                      {copy.kindLabels[item.kind]}
                    </span>
                    {item.official && (
                      <span
                        data-testid="ex-news-official"
                        className="rounded-full bg-[var(--ui-card)] px-2 py-0.5 text-xs font-semibold uppercase text-[var(--ui-text-muted)]"
                      >
                        {copy.official}
                      </span>
                    )}
                  </div>

                  <p
                    data-testid="ex-news-headline"
                    className="m-0 text-sm font-semibold leading-snug text-[var(--ui-text)]"
                  >
                    {item.headline}
                  </p>

                  <p className="m-0 text-xs text-[var(--ui-text-muted)]">
                    <span data-testid="ex-news-meta">
                      {fill(copy.meta, {
                        source: item.source_label,
                        date: formatDate(item.occurred_on),
                      })}
                    </span>
                  </p>
                </div>

                {kind === "fund_page" && item.url ? (
                  <Link
                    data-testid="ex-news-read"
                    to={item.url}
                    aria-label={fill(copy.readName, { headline: item.headline })}
                    className="shrink-0 rounded-sm text-sm font-semibold text-[var(--ui-text-muted)] after:absolute after:inset-0 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                  >
                    <span aria-hidden="true">{copy.openPortfolioTab}</span>
                  </Link>
                ) : kind === "source" && item.url ? (
                  <a
                    data-testid="ex-news-read"
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={fill(copy.readName, { headline: item.headline })}
                    className="shrink-0 rounded-sm text-sm font-semibold text-[var(--ui-text-muted)] after:absolute after:inset-0 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                  >
                    {copy.read}
                  </a>
                ) : null}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
