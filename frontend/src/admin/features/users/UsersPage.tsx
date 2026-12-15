import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router";
import type { AdminNote, Grant, UserHit } from "../../lib/adminModulesTypes";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { AccountCard } from "./AccountCard";
import { BreakGlassDialog } from "./BreakGlassDialog";
import { NotesPanel } from "./NotesPanel";
import { ReadOnlyPortfolio } from "./ReadOnlyPortfolio";
import { fetchAccount, searchUsers, type UsersAccount } from "./usersApi";
import { usersCopy as copy } from "./usersCopy";
import "./usersPage.css";

export interface UsersPageProps {
  initialData?: UsersAccount;
  initialNotes?: AdminNote[];
  me?: AdminMe;
}

const PAN_RE = /^[a-z]{5}\d{4}[a-z]$/i;

export function UsersPage({ initialData, initialNotes = [], me }: UsersPageProps) {
  const params = useParams<{ id?: string }>();
  const [query, setQuery] = useState(initialData?.query ?? "");
  const [hits, setHits] = useState<UserHit[]>([]);
  const [account, setAccount] = useState<UsersAccount | null>(initialData ?? null);
  const [searchBlocked, setSearchBlocked] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [breakglassOpen, setBreakglassOpen] = useState(false);
  const [grant, setGrant] = useState<Grant | null>(null);
  // fix/admin-rc7: the page showed nothing at all before a search and nothing after an empty one.
  const [searching, setSearching] = useState(false);
  const [searched, setSearched] = useState<string | null>(null);

  const hasEditedSearch = useRef(false);
  const breakglassTriggerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (initialData || !params.id) return;
    let active = true;
    fetchAccount(params.id)
      .then((data) => {
        if (active) setAccount(data);
      })
      .catch(() => {
        if (active) setLoadError(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [initialData, params.id]);

  useEffect(() => {
    if (!hasEditedSearch.current) return;
    const trimmed = query.trim();
    if (!trimmed) {
      setHits([]);
      setSearchBlocked(false);
      setSearched(null);
      return;
    }
    if (PAN_RE.test(trimmed)) {
      setHits([]);
      setSearchBlocked(true);
      return;
    }
    setSearchBlocked(false);
    setSearched(null);
    // The backend answers nothing under 2 characters; do not report that as "no account matches".
    if (trimmed.length < 2) {
      setHits([]);
      return;
    }
    let active = true;
    const timer = window.setTimeout(() => {
      setSearching(true);
      searchUsers(trimmed)
        .then((rows) => {
          if (active) {
            setHits(Array.isArray(rows) ? rows : []);
            setSearched(trimmed);
          }
        })
        .catch(() => {
          if (active) setLoadError(copy.NEW_error);
        })
        .finally(() => {
          if (active) setSearching(false);
        });
    }, 250);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [query]);

  async function selectHit(hit: UserHit) {
    setLoadError(null);
    try {
      const next = await fetchAccount(hit.account_id);
      setAccount(next);
      setHits([]);
      setGrant(null);
    } catch {
      setLoadError(copy.NEW_error);
    }
  }

  return (
    <div>
      <div className="ufa-u-ph">
        <div>
          <h1 className="ufa-u-h1">{copy.title}</h1>
          <div className="ufa-u-sub">{copy.subtitle}</div>
        </div>
      </div>

      <div className="ufa-u-search-row">
        <div className="ufa-u-search-wrap">
          <svg
            className="ufa-u-search-ic"
            viewBox="0 0 24 24"
            width="15"
            height="15"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <input
            type="search"
            data-testid="mf-ad-users-search"
            aria-label={copy.searchHint}
            placeholder={copy.NEW_placeholder}
            className="ufa-inp ufa-u-search-inp"
            value={query}
            onChange={(event) => {
              hasEditedSearch.current = true;
              setQuery(event.target.value);
            }}
          />
        </div>
        <span className="ufa-u-xs ufa-u-mu">{copy.searchHint}</span>
      </div>

      {searchBlocked ? (
        <div className="ufa-u-status">
          <Banner tone="warn" role="status">
            {copy.NEW_searchBlocked}
          </Banner>
        </div>
      ) : null}

      {loadError ? (
        <div className="ufa-u-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      {hits.length > 0 ? (
        <div className="ufa-u-hits">
          {hits.map((hit) => (
            <button
              key={hit.account_id}
              type="button"
              className="ufa-btn ufa-btn-o ufa-btn-s"
              data-clickable=""
              data-effect="select-user-hit"
              onClick={() => selectHit(hit)}
            >
              {/* email_masked is null for a phone-only account (real wire sample); say the phone instead. */}
              {hit.email_masked ?? `Phone ending ${hit.phone_last4}`} · {hit.email_masked ? `phone ending ${hit.phone_last4} · ` : ""}ID {hit.id_short}
            </button>
          ))}
        </div>
      ) : null}

      {searching ? <div className="ufa-u-status ufa-u-mu" role="status">{copy.NEW_searching}</div> : null}
      {!searching && searched && hits.length === 0 && !loadError ? (
        <div className="ufa-u-status">
          <Banner tone="info" role="status">{copy.NEW_noMatch(searched)}</Banner>
        </div>
      ) : null}
      {!account && !searched && !searching && !searchBlocked && query.trim().length < 2 ? (
        <div className="ufa-u-status ufa-u-mu" data-testid="mf-ad-users-start">{copy.NEW_start}</div>
      ) : null}

      {account ? (
        <>
          <div className="ufa-u-grid">
            <AccountCard account={account} />

            <div className="ufa-u-col">
              <div className="ufa-card">
                <h3 className="ufa-u-h3">{copy.recentProblems}</h3>
                <div className="ufa-u-table-wrap">
                  <table className="ufa-table">
                    <thead>
                      <tr>
                        {copy.problemHeaders.map((head) => (
                          <th key={head}>{head}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {account.problems.map(([when, member, what], index) => (
                        <tr key={`${when}-${member}-${index}`}>
                          <td>{when}</td>
                          <td>{member}</td>
                          <td>{what}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="ufa-u-ban-mt">
                  <Banner tone="info">{copy.breakglassExplanation}</Banner>
                </div>

                <button
                  ref={breakglassTriggerRef}
                  type="button"
                  data-testid="mf-ad-users-breakglass-open"
                  data-clickable=""
                  data-effect="open-breakglass-dialog"
                  className="ufa-btn ufa-btn-o ufa-btn-s ufa-u-bg-btn"
                  onClick={() => setBreakglassOpen(true)}
                >
                  <svg
                    viewBox="0 0 24 24"
                    width="14"
                    height="14"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z" />
                  </svg>
                  {copy.breakglassOpen}
                </button>
              </div>

              <NotesPanel key={account.account_id} accountId={account.account_id} notes={account.notes ?? initialNotes} />
            </div>
          </div>

          {grant ? <ReadOnlyPortfolio account={account} grant={grant} /> : null}

          {breakglassOpen ? (
            <BreakGlassDialog
              account={account}
              me={me}
              onClose={() => {
                setBreakglassOpen(false);
                breakglassTriggerRef.current?.focus();
              }}
              onOpened={(nextGrant) => {
                setGrant(nextGrant);
                setBreakglassOpen(false);
              }}
            />
          ) : null}
        </>
      ) : null}
    </div>
  );
}
