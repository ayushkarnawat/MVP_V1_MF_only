import { useEffect, useRef } from "react";
import { auditCopy } from "../features/audit/auditCopy";
import { Chip } from "../features/today/Chip";
import { todayCopy as copy } from "../features/today/todayCopy";
import type { AdminMe } from "../lib/adminTypes";

interface AdminTopBarProps {
  me: AdminMe;
  secondsLeft: number;
}

function getInitials(name: string): string {
  const parts = name
    .trim()
    .split(/\s+/)
    .map((part) => part.replace(/[^A-Za-z0-9]/g, ""))
    .filter(Boolean);
  if (parts.length === 0) return "A";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
}

export function AdminTopBar({ me, secondsLeft }: AdminTopBarProps) {
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) {
        return;
      }
      const target = event.target;
      if (
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement ||
        target instanceof HTMLSelectElement ||
        (target instanceof HTMLElement && target.isContentEditable)
      ) {
        return;
      }
      event.preventDefault();
      searchRef.current?.focus();
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, []);

  const minutesLeft = Math.max(0, Math.ceil(secondsLeft / 60));
  const roleLabel = auditCopy.roles[me.role];
  const roleTone = me.role === "owner" ? "pos" : me.role === "ops" ? "info" : "muted";

  return (
    <header className="ad-topbar" data-testid="mf-ad-topbar">
      <div className="ad-topbar-left">
        <span className="ad-topbar-title">{copy.shellTitle}</span>
        <Chip tone="warn" data-testid="mf-ad-env-chip">
          <svg
            viewBox="0 0 24 24"
            width="12"
            height="12"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M12 3 2 20h20z" />
            <path d="M12 10v4M12 17h.01" />
          </svg>
          {me.environment || copy.environment}
        </Chip>
        <span className="ad-topbar-host">{copy.host}</span>
      </div>

      <div className="ad-topbar-right">
        <label className="ad-search-wrap">
          <svg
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
            ref={searchRef}
            type="search"
            className="ad-search-input"
            data-testid="mf-ad-search"
            placeholder={copy.searchPlaceholder}
            aria-label={copy.searchPlaceholder}
          />
        </label>

        <span
          className="ad-session-left"
          role="timer"
          data-testid="mf-ad-session-left"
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
            <circle cx="12" cy="12" r="9" />
            <path d="M12 7v5l3 2" />
          </svg>
          {copy.sessionLeft(minutesLeft)}
        </span>

        <div className="ad-user-box" data-testid="mf-ad-user">
          <span className="ad-avatar" aria-hidden="true">
            {getInitials(me.name)}
          </span>
          <div className="ad-user-meta">
            <div className="ad-user-name">{me.name}</div>
            <Chip tone={roleTone} className="ad-user-role">
              {roleLabel}
            </Chip>
          </div>
        </div>
      </div>
    </header>
  );
}
