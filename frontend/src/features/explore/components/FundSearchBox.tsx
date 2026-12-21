import { useEffect, useId, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { useNavigate } from "react-router";
import { paths } from "@/shell/nav/paths";
import { searchFunds } from "../api";
import { exploreCopy } from "../exploreCopy";
import type { SearchResult } from "../types";
import { useDebouncedValue } from "../useDebouncedValue";
import type { FundSearchBoxProps } from "./FundSearchBox.props";
import { buildOptionList, SearchGroups } from "./SearchGroups";
import "./FundSearchBox.css";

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
  // Closed until the user focuses or types: an initialQuery on /explore/search must not pop the list open by itself.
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
  // True while focus is inside the widget; a late response may only open the list then.
  const engagedRef = useRef(false);
  // Set when typing aborted an in-flight request, so it can be re-sent if the user returns to
  // the already-debounced text before the debounce fires again.
  const needsRefetchRef = useRef(false);

  const trimmed = query.trim();
  const isShort = trimmed.length > 0 && trimmed.length < 2;

  // Abort any in-flight request immediately when the user types or clears.
  useEffect(() => {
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
  }, [query, trimmed.length]);

  useEffect(() => {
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
  }, [debouncedQuery, retryTick, fetchTick]);

  // Declared after the fetch effect on purpose: when both fire in one commit, the fetch effect
  // clears the flag first and no duplicate request is sent.
  // Type 'ab', wait, type 'abc' (aborts the 'ab' request), backspace to 'ab' within the debounce:
  // debouncedQuery never changes, so the fetch effect above would never re-run without this.
  useEffect(() => {
    if (needsRefetchRef.current && trimmed.length >= 2 && trimmed === debouncedQuery.trim()) {
      needsRefetchRef.current = false;
      setFetchTick((tick) => tick + 1);
    }
  }, [query, debouncedQuery, trimmed]);

  const options = buildOptionList(result, id);
  const hasOptions = options.length > 0;
  const isEmptyResult =
    !error && !isShort && trimmed.length >= 2 && result !== null && result.total_matches === 0 && !hasOptions;

  const showDropdown =
    open && trimmed.length > 0 && (isShort || error || result !== null);
  const showListbox = showDropdown && !isShort && !error && !isEmptyResult;
  const showStatus = showDropdown && !showListbox;

  const announcement = error
    ? exploreCopy.searchError
    : isEmptyResult
      ? exploreCopy.noFunds(query)
      : result !== null && !isShort
        ? result.total_matches === 1
          ? exploreCopy.searchResultsCountOne
          : exploreCopy.searchResultsCount.replace("{count}", String(result.total_matches))
        : "";

  const activeOption =
    activeIndex >= 0 && activeIndex < options.length ? options[activeIndex] : undefined;

  const activeOptionId = activeOption?.id;
  useEffect(() => {
    if (!activeOptionId) return;
    // scrollIntoView is missing in jsdom.
    document.getElementById(activeOptionId)?.scrollIntoView?.({ block: "nearest" });
  }, [activeOptionId]);

  function selectFund(schemeId: string) {
    setOpen(false);
    setActiveIndex(-1);
    go(paths.explore.fund(schemeId));
  }

  function selectStock(isin: string) {
    setOpen(false);
    setActiveIndex(-1);
    go(paths.explore.stock(isin));
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    const { key } = event;
    if (key === "Tab") {
      // While the error shows, Retry lives in the dropdown: keep it open so Tab can reach Retry.
      if (error) return;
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
        } else if (!activeOption.disabled && activeOption.isin) {
          selectStock(activeOption.isin);
        }
        return;
      }
      // No active row: open the first fund row, never the placeholder search page.
      const first = options.find((item) => !item.disabled && item.schemeId);
      if (first?.schemeId) selectFund(first.schemeId);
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
    // The clear button unmounts with the text; hand focus back to the input.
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
          data-testid="ex-search-box"
          className="ex-search-input"
          autoFocus={autoFocus}
          value={query}
          placeholder={exploreCopy.searchPlaceholder}
          aria-label={exploreCopy.searchPlaceholder}
          aria-autocomplete="list"
          aria-haspopup="listbox"
          aria-expanded={showDropdown}
          aria-controls={showListbox ? listboxId : undefined}
          aria-activedescendant={
            showListbox && activeOption ? activeOption.id : undefined
          }
          onFocus={() => {
            engagedRef.current = true;
            if (trimmed.length > 0) setOpen(true);
          }}
          onChange={(event) => {
            const next = event.target.value;
            engagedRef.current = true;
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
            aria-label={exploreCopy.clearSearch}
            onClick={handleClear}
          >
            ×
          </button>
        )}
      </div>

      <div aria-live="polite" className="sr-only">
        {announcement}
      </div>

      {showStatus && (
        // Hint, error and Retry sit outside the listbox so they stay reachable and are not read as options.
        // aria-live is off: the polite region above does the announcing.
        <div
          role="status"
          aria-live="off"
          data-testid="ex-search-dropdown"
          className="ex-search-dropdown"
          onMouseDown={(event) => event.preventDefault()}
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
        </div>
      )}

      {showListbox && (
        <div
          id={listboxId}
          role="listbox"
          data-testid="ex-search-dropdown"
          className="ex-search-dropdown"
          // Clicks on headings, messages, the footer or the scrollbar must not blur the input.
          onMouseDown={(event) => event.preventDefault()}
        >
          {result !== null && hasOptions && (
            <>
              <SearchGroups
                groups={result}
                onSelectFund={selectFund}
                onSelectStock={selectStock}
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
