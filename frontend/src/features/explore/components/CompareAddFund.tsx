import { useEffect, useId, useMemo, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { SchemeLogo } from "@/components/SchemeLogo";
import { planPill, shortCategory } from "@/features/individual-fund/fundFormat";
import { searchFunds } from "../api";
import { exploreCompareCopy as copy, exploreCopy } from "../exploreCopy";
import type { FundRow, SearchResult } from "../types";
import { useDebouncedValue } from "../useDebouncedValue";
import type { CompareAddFundProps } from "./CompareAddFund.props";
import "./FundSearchBox.css";

export function CompareAddFund({ selectedIds, full, onAdd }: CompareAddFundProps) {
  const id = useId();
  const listboxId = `${id}-listbox`;
  const headingId = `${id}-heading-funds`;

  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const [fetchTick, setFetchTick] = useState(0);

  const debouncedQuery = useDebouncedValue(query, 250);
  const abortRef = useRef<AbortController | null>(null);
  const requestSeqRef = useRef(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const engagedRef = useRef(false);
  const needsRefetchRef = useRef(false);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const trimmed = query.trim();
  const isShort = trimmed.length > 0 && trimmed.length < 2;

  useEffect(() => {
    if (full) return;
    if (abortRef.current) {
      abortRef.current.abort();
      needsRefetchRef.current = true;
    }
    abortRef.current = null;
    if (trimmed.length < 2) {
      requestSeqRef.current += 1;
      setResult(null);
      setError(false);
    }
  }, [full, query, trimmed.length]);

  useEffect(() => {
    if (full) return;
    const q = debouncedQuery.trim();
    if (q.length < 2) return;

    needsRefetchRef.current = false;
    const controller = new AbortController();
    abortRef.current = controller;
    const seq = ++requestSeqRef.current;
    setError(false);

    searchFunds(debouncedQuery, controller.signal)
      .then((data) => {
        if (controller.signal.aborted || seq !== requestSeqRef.current) return;
        setResult(data);
        setError(false);
        setActiveIndex(-1);
        if (engagedRef.current) setOpen(true);
      })
      .catch((err: unknown) => {
        if (
          controller.signal.aborted ||
          seq !== requestSeqRef.current ||
          (err instanceof DOMException && err.name === "AbortError")
        ) {
          return;
        }
        setResult(null);
        setError(true);
        if (engagedRef.current) setOpen(true);
      })
      .finally(() => {
        if (abortRef.current === controller) abortRef.current = null;
      });

    return () => {
      controller.abort();
    };
  }, [full, debouncedQuery, retryTick, fetchTick]);

  useEffect(() => {
    if (full) return;
    if (needsRefetchRef.current && trimmed.length >= 2 && trimmed === debouncedQuery.trim()) {
      needsRefetchRef.current = false;
      setFetchTick((tick) => tick + 1);
    }
  }, [full, query, debouncedQuery, trimmed]);

  const rows = useMemo(() => {
    if (!result) return [];
    const seen = new Set<string>();
    const combined: FundRow[] = [];
    for (const row of [...result.your_funds, ...result.all_funds]) {
      if (seen.has(row.scheme_id)) continue;
      seen.add(row.scheme_id);
      combined.push(row);
    }
    return combined;
  }, [result]);

  const options = useMemo(
    () =>
      rows.map((row, index) => ({
        id: `${id}-opt-${index}`,
        row,
        disabled: selectedIds.includes(row.scheme_id),
      })),
    [id, rows, selectedIds]
  );

  const hasOptions = options.length > 0;
  const isEmptyResult = !error && !isShort && trimmed.length >= 2 && result !== null && !hasOptions;
  const showDropdown = !full && open && trimmed.length > 0 && (isShort || error || result !== null);

  const activeOption =
    activeIndex >= 0 && activeIndex < options.length ? options[activeIndex] : undefined;

  const activeOptionId = activeOption?.id;
  useEffect(() => {
    if (!activeOptionId) return;
    document.getElementById(activeOptionId)?.scrollIntoView?.({ block: "nearest" });
  }, [activeOptionId]);

  function selectFund(schemeId: string) {
    setOpen(false);
    setActiveIndex(-1);
    onAdd(schemeId);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (full) return;
    const { key } = event;
    if (key === "Tab") {
      setOpen(false);
      setActiveIndex(-1);
      return;
    }
    if (key === "Escape") {
      event.preventDefault();
      setOpen(false);
      setActiveIndex(-1);
      return;
    }
    if (key === "Enter") {
      event.preventDefault();
      if (!hasOptions) return;
      if (activeOption && !activeOption.disabled) {
        selectFund(activeOption.row.scheme_id);
        return;
      }
      const start = activeIndex >= 0 ? activeIndex : -1;
      for (let offset = 1; offset <= options.length; offset += 1) {
        const candidate = options[(start + offset) % options.length];
        if (!candidate.disabled) {
          selectFund(candidate.row.scheme_id);
          return;
        }
      }
      return;
    }

    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(key)) return;
    if (!hasOptions) return;

    event.preventDefault();
    setOpen(true);

    if (key === "Home") {
      setActiveIndex(0);
    } else if (key === "End") {
      setActiveIndex(options.length - 1);
    } else if (key === "ArrowDown") {
      setActiveIndex((prev) => (prev < 0 ? 0 : (prev + 1) % options.length));
    } else if (key === "ArrowUp") {
      setActiveIndex((prev) => (prev <= 0 ? options.length - 1 : prev - 1));
    }
  }

  function handleClear() {
    abortRef.current?.abort();
    abortRef.current = null;
    requestSeqRef.current += 1;
    setQuery("");
    setResult(null);
    setError(false);
    setOpen(false);
    setActiveIndex(-1);
    inputRef.current?.focus();
  }

  return (
    <div
      className="ex-search-root"
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) {
          engagedRef.current = false;
          setOpen(false);
          setActiveIndex(-1);
        }
      }}
    >
      <div className="ex-search-box-wrap">
        <input
          ref={inputRef}
          type="text"
          role="combobox"
          data-testid="ex-compare-add-input"
          className="ex-search-input"
          disabled={full}
          aria-disabled={full ? "true" : undefined}
          value={query}
          placeholder={exploreCopy.searchPlaceholder}
          aria-label={exploreCopy.searchPlaceholder}
          aria-autocomplete="list"
          aria-haspopup="listbox"
          aria-expanded={showDropdown}
          aria-controls={showDropdown ? listboxId : undefined}
          aria-activedescendant={showDropdown && activeOption ? activeOption.id : undefined}
          onFocus={() => {
            if (full) return;
            engagedRef.current = true;
            if (trimmed.length > 0) setOpen(true);
          }}
          onChange={(event) => {
            if (full) return;
            const next = event.target.value;
            engagedRef.current = true;
            setQuery(next);
            setActiveIndex(-1);
            setOpen(next.trim().length > 0);
          }}
          onKeyDown={handleKeyDown}
        />
        {!full && query.length > 0 && (
          <button
            type="button"
            data-testid="ex-compare-add-clear"
            className="ex-search-clear"
            aria-label={exploreCopy.clearSearch}
            onClick={handleClear}
          >
            ×
          </button>
        )}
      </div>

      {full && (
        <p
          data-testid="ex-compare-add-full"
          style={{
            margin: 0,
            marginTop: "var(--space-2)",
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.addFull}
        </p>
      )}

      {showDropdown && (
        <div
          id={listboxId}
          role="listbox"
          data-testid="ex-compare-add-listbox"
          className="ex-search-dropdown"
          onMouseDown={(event) => event.preventDefault()}
        >
          {isShort && (
            <div className="ex-search-message">{exploreCopy.typeMore}</div>
          )}

          {error && (
            <div className="ex-search-message">
              <span className="ex-search-message-title">{exploreCopy.searchError}</span>
              <span>{exploreCopy.searchErrorHelp}</span>
              <button
                type="button"
                className="ex-search-retry"
                onClick={() => setRetryTick((tick) => tick + 1)}
              >
                {exploreCopy.searchRetry}
              </button>
            </div>
          )}

          {isEmptyResult && (
            <div className="ex-search-message">
              <span className="ex-search-message-title">{exploreCopy.noFunds(query)}</span>
              <span>{exploreCopy.searchEmptyHelp}</span>
            </div>
          )}

          {!isShort && !error && result !== null && hasOptions && (
            <>
              <div className="ex-search-group" role="group" aria-labelledby={headingId}>
                <div id={headingId} className="ex-search-group-heading">
                  {exploreCopy.funds}
                </div>
                {options.map((opt, index) => {
                  const isActive = activeIndex === index;
                  const metaParts = [
                    planPill(opt.row.plan),
                    shortCategory(opt.row.category),
                  ].filter(Boolean);

                  return (
                    <div
                      key={opt.row.scheme_id}
                      id={opt.id}
                      data-testid="ex-compare-add-option"
                      role="option"
                      aria-disabled={opt.disabled ? "true" : undefined}
                      aria-selected={isActive}
                      className={`ex-search-row${isActive ? " is-selected" : ""}${opt.disabled ? " is-inert" : ""}`}
                      onMouseDown={(event) => event.preventDefault()}
                      onMouseMove={() => setActiveIndex(index)}
                      onClick={() => {
                        if (!opt.disabled) {
                          selectFund(opt.row.scheme_id);
                        }
                      }}
                    >
                      <SchemeLogo
                        amcName={opt.row.amc_name}
                        schemeName={opt.row.name}
                        size="sm"
                      />
                      <span className="ex-search-row-text">
                        <span className="ex-search-row-name">{opt.row.name}</span>
                        <small className="ex-search-row-meta">{metaParts.join(" · ")}</small>
                      </span>
                      <span
                        style={{
                          flexShrink: 0,
                          padding: "var(--space-1) var(--space-2)",
                          borderRadius: "999px",
                          fontSize: "var(--type-caption-size)",
                          fontWeight: "var(--type-body-medium-weight)",
                          backgroundColor:
                            !opt.disabled && isActive ? "var(--pos-bg)" : "transparent",
                          color:
                            !opt.disabled && isActive ? "var(--pos-text)" : "var(--ui-text-muted)",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {opt.disabled ? copy.added : copy.add}
                      </span>
                    </div>
                  );
                })}
              </div>
              <div className="ex-search-footer">
                <span>{exploreCopy.moveHint}</span>
                <span>{copy.addHint}</span>
                <span>{exploreCopy.closeHint}</span>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
