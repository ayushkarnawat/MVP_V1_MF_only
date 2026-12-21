import { useEffect, useId, useRef, useState } from "react";
import { Search } from "lucide-react";
import { searchFunds } from "./whatIfApi";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { FundSearchResult } from "./whatIfTypes";

export interface FundSearchBoxProps {
  onSelect: (fund: FundSearchResult) => void;
  excludeSchemeIds?: string[];
  disabled?: boolean;
}

export function FundSearchBox({
  onSelect,
  excludeSchemeIds = [],
  disabled = false,
}: FundSearchBoxProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<FundSearchResult[]>([]);
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const listboxId = useId();
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2 || disabled) {
      setResults([]);
      setOpen(false);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const items = await searchFunds(trimmed, controller.signal);
        if (controller.signal.aborted) return;
        const filtered = items.filter(item => !excludeSchemeIds.includes(item.scheme_id));
        setResults(filtered);
        setActiveIndex(0);
        setOpen(filtered.length > 0);
      } catch {
        if (!controller.signal.aborted) {
          setResults([]);
          setOpen(false);
        }
      }
    }, 200);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, disabled, excludeSchemeIds]);

  const choose = (fund: FundSearchResult) => {
    onSelect(fund);
    setQuery("");
    setResults([]);
    setOpen(false);
    setActiveIndex(0);
  };

  return (
    <div
      ref={containerRef}
      className="wi-search-wrap"
      onBlur={e => {
        if (!containerRef.current?.contains(e.relatedTarget as Node | null)) {
          setOpen(false);
        }
      }}
    >
      <div className={`wi-inp wi-search-inp ${disabled ? "off" : ""}`.trim()}>
        <Search size={15} className="wi-mu" aria-hidden="true" />
        <input
          type="text"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open}
          aria-controls={listboxId}
          aria-activedescendant={open && results[activeIndex] ? `${listboxId}-opt-${activeIndex}` : undefined}
          aria-label={WHAT_IF_COPY.searchPlaceholder}
          data-testid="mf-wi-buy-search"
          placeholder={WHAT_IF_COPY.searchPlaceholder}
          value={query}
          disabled={disabled}
          onChange={e => setQuery(e.target.value)}
          onFocus={() => {
            if (results.length > 0) setOpen(true);
          }}
          onKeyDown={e => {
            if (!open || results.length === 0) {
              if (e.key === "Escape") setOpen(false);
              return;
            }
            if (e.key === "ArrowDown") {
              e.preventDefault();
              setActiveIndex(prev => (prev + 1) % results.length);
            } else if (e.key === "ArrowUp") {
              e.preventDefault();
              setActiveIndex(prev => (prev - 1 + results.length) % results.length);
            } else if (e.key === "Enter") {
              e.preventDefault();
              const chosen = results[activeIndex];
              if (chosen) choose(chosen);
            } else if (e.key === "Escape") {
              e.preventDefault();
              setOpen(false);
            }
          }}
        />
      </div>

      {open && results.length > 0 && (
        <ul id={listboxId} role="listbox" className="wi-search-list">
          {results.map((fund, index) => {
            const selected = index === activeIndex;
            return (
              <li
                key={fund.scheme_id}
                id={`${listboxId}-opt-${index}`}
                role="option"
                aria-selected={selected}
                data-testid="mf-wi-buy-result"
                data-clickable=""
                data-effect="select"
                className={`wi-search-opt ${selected ? "on" : ""}`.trim()}
                onMouseDown={e => {
                  e.preventDefault();
                  choose(fund);
                }}
              >
                <span className="wi-b6">{fund.name}</span>
                <span className="wi-xs wi-mu">{fund.plan_label}</span>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
