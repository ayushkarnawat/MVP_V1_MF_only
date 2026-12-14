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
      return;
    }
    if (PAN_RE.test(trimmed)) {
      setHits([]);
      setSearchBlocked(true);
      return;
    }
    setSearchBlocked(false);
    let active = true;
    const timer = window.setTimeout(() => {
      searchUsers(trimmed)
        .then((rows) => {
          if (active) setHits(rows);
        })
        .catch(() => {
          if (active) setLoadError(copy.NEW_error);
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
      <div className="ad-u-ph">
        <div>
          <h1 className="ad-u-h1">{copy.title}</h1>
          <div className="ad-u-sub">{copy.subtitle}</div>
        </div>
      </div>

      <div className="ad-u-search-row">
        <div className="ad-u-search-wrap">
          <svg
            className="ad-u-search-ic"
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
            className="ad-inp ad-u-search-inp"
            value={query}
            onChange={(event) => {
              hasEditedSearch.current = true;
              setQuery(event.target.value);
            }}
          />
        </div>
        <span className="ad-u-xs ad-u-mu">{copy.searchHint}</span>
      </div>

      {searchBlocked ? (
        <div className="ad-u-status">
          <Banner tone="warn" role="status">
            {copy.NEW_searchBlocked}
          </Banner>
        </div>
      ) : null}

      {loadError ? (
        <div className="ad-u-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      {hits.length > 0 ? (
        <div className="ad-u-hits">
          {hits.map((hit) => (
            <button
              key={hit.account_id}
              type="button"
              className="ad-btn ad-btn-o ad-btn-s"
              data-clickable=""
              data-effect="select-user-hit"
              onClick={() => selectHit(hit)}
            >
              {hit.email_masked} · {hit.id_short}
            </button>
          ))}
        </div>
      ) : null}

      {account ? (
        <>
          <div className="ad-u-grid">
            <AccountCard account={account} />

            <div className="ad-u-col">
              <div className="ad-card">
                <h3 className="ad-u-h3">{copy.recentProblems}</h3>
                <div className="ad-u-table-wrap">
                  <table className="ad-table">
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

                <div className="ad-u-ban-mt">
                  <Banner tone="info">{copy.breakglassExplanation}</Banner>
                </div>

                <button
                  ref={breakglassTriggerRef}
                  type="button"
                  data-testid="mf-ad-users-breakglass-open"
                  data-clickable=""
                  data-effect="open-breakglass-dialog"
                  className="ad-btn ad-btn-o ad-btn-s ad-u-bg-btn"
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
