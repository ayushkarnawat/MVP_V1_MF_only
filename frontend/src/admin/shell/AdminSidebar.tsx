import type { ReactNode } from "react";
import { Link, useLocation } from "react-router";
import { Chip } from "../features/today/Chip";
import { todayCopy as copy } from "../features/today/todayCopy";
import { visibleNav } from "../lib/adminNav";
import type { AdminMe } from "../lib/adminTypes";

interface AdminSidebarProps {
  me: AdminMe;
  onSignOut: () => void;
}

const NAV_ICONS: Record<string, ReactNode> = {
  today: (
    <>
      <path d="M3 10.5 12 3l9 7.5" />
      <path d="M5 9.5V21h14V9.5" />
      <path d="M9.5 21v-6h5v6" />
    </>
  ),
  jobs: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  results: (
    <>
      <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
    </>
  ),
  pipelines: (
    <>
      <path d="M12 16V4M7 9l5-5 5 5" />
      <path d="M4 16v4h16v-4" />
    </>
  ),
  "scorer-review": (
    <>
      <path d="M4 18a8 8 0 1 1 16 0" />
      <path d="M12 18l4-6" />
    </>
  ),
  imports: (
    <>
      <path d="M12 3 2 20h20z" />
      <path d="M12 10v4M12 17h.01" />
    </>
  ),
  sources: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" />
    </>
  ),
  radar: (
    <>
      <path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z" />
      <path d="M10 21h4" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2" />
    </>
  ),
  reference: (
    <>
      <path d="M4 4h11a3 3 0 0 1 3 3v13H7a3 3 0 0 1-3-3z" />
      <path d="M4 17a3 3 0 0 1 3-3h11" />
    </>
  ),
  flags: <path d="M12 3v6M12 15v6M3 12h6M15 12h6" />,
  users: (
    <>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14a6 6 0 0 1 3.5 6" />
    </>
  ),
  privacy: <path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z" />,
  email: (
    <>
      <path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z" />
      <path d="M10 21h4" />
    </>
  ),
  "mf-central": (
    <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
  ),
  speed: (
    <>
      <path d="M4 18a8 8 0 1 1 16 0" />
      <path d="M12 18l4-6" />
    </>
  ),
  system: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5M12 8h.01" />
    </>
  ),
  content: (
    <>
      <path d="M14 3H6v18h12V7z" />
      <path d="M14 3v4h4" />
    </>
  ),
  "tax-rules": (
    <>
      <path d="M19 5 5 19" />
      <circle cx="7" cy="7" r="2.5" />
      <circle cx="17" cy="17" r="2.5" />
    </>
  ),
  audit: <path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z" />,
};

function isRouteActive(pathname: string, route: string): boolean {
  if (route === "/admin") {
    return pathname === "/admin" || pathname === "/admin/";
  }
  return pathname === route || pathname.startsWith(`${route}/`);
}

export function AdminSidebar({ me, onSignOut }: AdminSidebarProps) {
  const { pathname } = useLocation();
  const entries = visibleNav(me);

  return (
    <aside className="ufa-sidebar" data-testid="mf-ad-sidebar">
      <div className="ufa-sidebar-logo">
        <span className="ufa-sidebar-logo-mark" aria-hidden="true">
          U
        </span>
        <span>{copy.sidebarBrand}</span>
        <Chip tone="muted" className="ufa-sidebar-badge">
          {copy.adminBadge}
        </Chip>
      </div>

      <nav className="ufa-sidebar-nav" aria-label={copy.shellTitle}>
        {entries.map((entry) => {
          const active = isRouteActive(pathname, entry.route);
          return (
            <Link
              key={entry.id}
              to={entry.route}
              className="ufa-nav-item"
              data-testid="mf-ad-nav-item"
              data-module={entry.id}
              aria-current={active ? "page" : undefined}
            >
              <svg
                viewBox="0 0 24 24"
                width="17"
                height="17"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                {NAV_ICONS[entry.id]}
              </svg>
              <span>{entry.label}</span>
              {entry.id === "radar" && (me.counts?.radar ?? 0) > 0 ? (
                <span className="ufa-nav-count">{me.counts?.radar}</span>
              ) : null}
            </Link>
          );
        })}
      </nav>

      <div className="ufa-sidebar-footer">
        <div className="ufa-sidebar-note">{copy.changeReason}</div>
        <button
          type="button"
          className="ufa-nav-item"
          data-testid="mf-ad-signout"
          data-clickable
          data-effect="sign-out"
          onClick={onSignOut}
        >
          <svg
            viewBox="0 0 24 24"
            width="17"
            height="17"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10" />
          </svg>
          <span>{copy.signOut}</span>
        </button>
      </div>
    </aside>
  );
}
