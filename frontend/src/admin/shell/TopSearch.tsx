import { forwardRef, useEffect, useId, useImperativeHandle, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate } from "react-router";
import { fetchReference } from "../features/reference/referenceApi";
import { fetchSettings } from "../features/settings/settingsApi";
import { todayCopy as copy } from "../features/today/todayCopy";
import { searchUsers } from "../features/users/usersApi";
import { visibleNav } from "../lib/adminNav";
import type { UserHit } from "../lib/adminModulesTypes";
import type { AdminMe } from "../lib/adminTypes";
import { can } from "../lib/permissions";
import { matchFundHouses, matchPages, matchSettings, userResults, type SearchResult } from "./adminSearch";
import { searchCopy } from "./searchCopy";

export interface TopSearchHandle { focus: () => void }

const PAN_RE = /^[a-z]{5}\d{4}[a-z]$/i;

export const TopSearch = forwardRef<TopSearchHandle, { me: AdminMe }>(function TopSearch({ me }, ref) {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const listId = useId();
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [settingKeys, setSettingKeys] = useState<string[]>([]);
  const [fundHouses, setFundHouses] = useState<string[]>([]);
  const [users, setUsers] = useState<UserHit[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const loadedRef = useRef(false);

  useImperativeHandle(ref, () => ({ focus: () => inputRef.current?.focus() }), []);

  // The settings keys and fund-house names are read once, the first time the box is used.
  function loadLists() {
    if (loadedRef.current) return;
    loadedRef.current = true;
    if (can(me, "settings.draft") || can(me, "settings.approve")) {
      fetchSettings().then((rows) => setSettingKeys(rows.map((row) => row.key))).catch(() => {});
    }
    if (can(me, "refdata.edit")) {
      fetchReference("escalation").then((data) => setFundHouses(data.rows.map((row) => row.name).filter((name) => name !== "—")))
        .catch(() => {});
    }
  }

  const trimmed = query.trim();
  const canSearchUsers = can(me, "users.support") && trimmed.length >= 2 && !PAN_RE.test(trimmed);

  useEffect(() => {
    if (!canSearchUsers) {
      setUsers([]);
      setUsersLoading(false);
      return;
    }
    let live = true;
    setUsersLoading(true);
    const timer = window.setTimeout(() => {
      searchUsers(trimmed)
        .then((rows) => { if (live) setUsers(Array.isArray(rows) ? rows : []); })
        .catch(() => { if (live) setUsers([]); })
        .finally(() => { if (live) setUsersLoading(false); });
    }, 250);
    return () => {
      live = false;
      window.clearTimeout(timer);
    };
  }, [trimmed, canSearchUsers]);

  const results: SearchResult[] = useMemo(() => [
    ...matchPages(visibleNav(me), trimmed),
    ...matchSettings(settingKeys, trimmed),
    ...matchFundHouses(fundHouses, trimmed),
    ...userResults(users),
  ], [me, trimmed, settingKeys, fundHouses, users]);

  useEffect(() => { setActive(0); }, [trimmed]);

  function go(result: SearchResult) {
    navigate(result.to);
    setQuery("");
    setOpen(false);
    inputRef.current?.blur();
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      setOpen(false);
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      setOpen(true);
      if (results.length) setActive((prev) => (prev + (event.key === "ArrowDown" ? 1 : results.length - 1)) % results.length);
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      setOpen(true);
      const pick = results[active] ?? results[0];
      if (pick) go(pick);
    }
  }

  const showPanel = open && trimmed !== "";
  let lastGroup = "";

  return (
    <div className="ufa-search-wrap" role="search">
      <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2"
        strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      <input
        ref={inputRef}
        type="search"
        className="ufa-search-input"
        data-testid="mf-ad-search"
        placeholder={copy.searchPlaceholder}
        aria-label={copy.searchPlaceholder}
        role="combobox"
        aria-expanded={showPanel}
        aria-controls={listId}
        aria-autocomplete="list"
        value={query}
        onFocus={() => { loadLists(); setOpen(true); }}
        onBlur={() => window.setTimeout(() => setOpen(false), 150)}
        onChange={(event) => { loadLists(); setQuery(event.target.value); setOpen(true); }}
        onKeyDown={onKeyDown}
      />
      {showPanel ? (
        <div className="ufa-search-panel" data-testid="mf-ad-search-results" id={listId} role="listbox" aria-label={searchCopy.resultsLabel}>
          {results.map((result, index) => {
            const heading = result.group !== lastGroup ? result.group : null;
            lastGroup = result.group;
            return (
              <div key={`${result.group}-${result.to}-${result.label}`}>
                {heading ? <div className="ufa-search-group">{heading}</div> : null}
                <div
                  role="option"
                  aria-selected={index === active}
                  className={`ufa-search-item${index === active ? " is-active" : ""}`}
                  data-clickable=""
                  data-effect="open-search-result"
                  onMouseDown={(event) => { event.preventDefault(); go(result); }}
                  onMouseEnter={() => setActive(index)}
                >
                  <span className="ufa-search-item-label">{result.label}</span>
                  {result.hint ? <span className="ufa-search-item-hint">{result.hint}</span> : null}
                </div>
              </div>
            );
          })}
          {usersLoading ? <div className="ufa-search-note" role="status">{searchCopy.searchingUsers}</div> : null}
          {results.length === 0 && !usersLoading ? (
            <div className="ufa-search-note" role="status">{searchCopy.noMatch(trimmed)}</div>
          ) : null}
          {PAN_RE.test(trimmed) ? <div className="ufa-search-note">{searchCopy.panBlocked}</div> : null}
        </div>
      ) : null}
    </div>
  );
});
