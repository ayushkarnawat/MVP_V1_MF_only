import { useEffect, useId, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { useNavigate } from "react-router";
import { paths } from "@/shell/nav/paths";
import { searchFunds } from "../api";
import { exploreCopy } from "../exploreCopy";
import type { SearchResult } from "../types";
import { useDebouncedValue } from "../useDebouncedValue";
import type { FundSearchBoxProps } from "./FundSearchBox.props";
import { SearchGroups } from "./SearchGroups";
import "./FundSearchBox.css";

interface NavigableOption {
  id: string;
  schemeId?: string;
  disabled: boolean;
}

function buildOptionList(result: SearchResult | null, prefix: string): NavigableOption[] {
  if (!result) return [];
  let index = 0;
  const nextId = () => `${prefix}-opt-${index++}`;
  const list: NavigableOption[] = [];
  for (const row of result.your_funds) {
    list.push({ id: nextId(), schemeId: row.scheme_id, disabled: false });
  }
  for (const row of result.all_funds) {
    list.push({ id: nextId(), schemeId: row.scheme_id, disabled: false });
  }
  for (const _row of result.managers) {
    list.push({ id: nextId(), disabled: true });
  }
  for (const _row of result.stocks) {
    list.push({ id: nextId(), disabled: true });
  }
  for (const _row of result.fund_houses) {
    list.push({ id: nextId(), disabled: true });
  }
  return list;
}

export function FundSearchBox({
  initialQuery = "",
  autoFocus = false,
  onNavigate,
}: FundSearchBoxProps) {
  const id = useId();
  const listboxId = `${id}-listbox`;
  const navigate = useNavigate();
  const go = onNavigate ?? navigate;

  const [query, setQuery] = useState(initialQuery);
  const [open, setOpen] = useState(initialQuery.trim().length > 0);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  const debouncedQuery = useDebouncedValue(query, 250);
  const abortRef = useRef<AbortController | null>(null);
  const requestSeqRef = useRef(0);

  const trimmed = query.trim();
  const isShort = trimmed.length > 0 && trimmed.length < 2;

  // Abort any in-flight request immediately when the user types or clears.
  useEffect(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    if (trimmed.length < 2) {
      requestSeqRef.current += 1;
      setResult(null);
      setError(false);
    }
  }, [query, trimmed.length]);

  useEffect(() => {
    const q = debouncedQuery.trim();
    if (q.length < 2) return;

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
        setOpen(true);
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
        setOpen(true);
      });

    return () => {
      controller.abort();
    };
  }, [debouncedQuery, retryTick]);

  const options = buildOptionList(result, id);
  const hasOptions = options.length > 0;
  const isEmptyResult =
    !error && !isShort && trimmed.length >= 2 && result !== null && result.total_matches === 0 && !hasOptions;

  const showDropdown =
    open && trimmed.length > 0 && (isShort || error || result !== null);

  const activeOption =
    activeIndex >= 0 && activeIndex < options.length ? options[activeIndex] : undefined;

  function selectFund(schemeId: string) {
    setOpen(false);
    setActiveIndex(-1);
    go(paths.explore.fund(schemeId));
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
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
      if (activeOption) {
        if (!activeOption.disabled && activeOption.schemeId) {
          selectFund(activeOption.schemeId);
        }
        return;
      }
      if (trimmed.length > 0) {
        setOpen(false);
        go(`${paths.explore.search()}?${new URLSearchParams({ q: query })}`);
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
      setActiveIndex((prev) =>
        prev <= 0 ? options.length - 1 : prev - 1
      );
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
  }

  return (
    <div
      className="ex-search-root"
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) {
          setOpen(false);
          setActiveIndex(-1);
        }
      }}
    >
      <div className="ex-search-box-wrap">
        <input
          type="text"
          role="combobox"
          data-testid="ex-search-box"
          className="ex-search-input"
          autoFocus={autoFocus}
          value={query}
          placeholder={exploreCopy.searchPlaceholder}
          aria-label={exploreCopy.searchPlaceholder}
          aria-autocomplete="list"
          aria-haspopup="listbox"
          aria-expanded={showDropdown}
          aria-controls={showDropdown ? listboxId : undefined}
          aria-activedescendant={
            showDropdown && activeOption ? activeOption.id : undefined
          }
          onFocus={() => {
            if (trimmed.length > 0) setOpen(true);
          }}
          onChange={(event) => {
            const next = event.target.value;
            setQuery(next);
            setActiveIndex(-1);
            setOpen(next.trim().length > 0);
          }}
          onKeyDown={handleKeyDown}
        />
        {query.length > 0 && (
          <button
            type="button"
            data-testid="ex-search-clear"
            className="ex-search-clear"
            aria-label={exploreCopy.closeHint}
            onClick={handleClear}
          >
            ×
          </button>
        )}
      </div>

      <div aria-live="polite" className="ex-sr-only">
        {result !== null ? String(result.total_matches) : ""}
      </div>

      {showDropdown && (
        <div
          id={listboxId}
          role="listbox"
          data-testid="ex-search-dropdown"
          className="ex-search-dropdown"
        >
          {isShort && (
            <div data-testid="ex-search-hint" className="ex-search-message">
              {exploreCopy.typeMore}
            </div>
          )}

          {error && (
            <div data-testid="ex-search-error" className="ex-search-message">
              <span className="ex-search-message-title">
                {exploreCopy.searchError}
              </span>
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
            <div data-testid="ex-search-empty" className="ex-search-message">
              <span className="ex-search-message-title">
                {exploreCopy.noFunds(query)}
              </span>
              <span>{exploreCopy.searchEmptyHelp}</span>
            </div>
          )}

          {!isShort && !error && result !== null && hasOptions && (
            <>
              <SearchGroups
                groups={result}
                onSelectFund={selectFund}
                activeId={activeOption?.id}
                optionIdPrefix={id}
                onHoverOption={(optionId) => {
                  const idx = options.findIndex((item) => item.id === optionId);
                  if (idx !== -1) setActiveIndex(idx);
                }}
              />
              <div className="ex-search-footer">
                <span>{exploreCopy.moveHint}</span>
                <span>{exploreCopy.openHint}</span>
                <span>{exploreCopy.closeHint}</span>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
