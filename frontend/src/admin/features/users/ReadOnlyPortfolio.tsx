import { useEffect, useState } from "react";
import type { Grant, JsonObject } from "../../lib/adminModulesTypes";
import { Banner } from "../../ui/Banner";
import { fetchBreakglassPortfolio, type UsersAccount } from "./usersApi";
import { usersCopy as copy } from "./usersCopy";
import "./usersPage.css";

export interface ReadOnlyPortfolioProps {
  account: UsersAccount;
  grant: Grant;
  initialPortfolio?: JsonObject;
  onExpired?: () => void;
}

function secondsUntil(expiresAt: string): number {
  const diff = Math.floor((new Date(expiresAt).getTime() - Date.now()) / 1000);
  return Number.isFinite(diff) ? Math.max(0, diff) : 0;
}

function formatCountdown(totalSeconds: number): string {
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function ReadOnlyPortfolio({
  account,
  grant,
  initialPortfolio,
  onExpired,
}: ReadOnlyPortfolioProps) {
  const [secondsLeft, setSecondsLeft] = useState<number>(() => secondsUntil(grant.expires_at));
  const [portfolio, setPortfolio] = useState<JsonObject | null>(initialPortfolio ?? null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    const tick = () => {
      const next = secondsUntil(grant.expires_at);
      setSecondsLeft(next);
      if (next <= 0) {
        onExpired?.();
      }
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [grant.expires_at, onExpired]);

  useEffect(() => {
    if (initialPortfolio || secondsLeft <= 0) return;
    let active = true;
    fetchBreakglassPortfolio(account.account_id)
      .then((data) => {
        if (active) setPortfolio(data);
      })
      .catch(() => {
        if (active) setLoadError(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [account.account_id, initialPortfolio, secondsLeft]);

  if (secondsLeft <= 0) {
    return (
      <div className="ufa-u-portfolio">
        <Banner tone="warn" role="status">
          {copy.NEW_expired}
        </Banner>
      </div>
    );
  }

  return (
    <div className="ufa-card ufa-u-portfolio">
      <div className="ufa-u-fb">
        <h3 className="ufa-u-h3">{copy.breakglassTitle}</h3>
        <span className="ufa-chip ufa-u-chip-pos">{formatCountdown(secondsLeft)}</span>
      </div>

      <Banner tone="info">{copy.portfolioWarning(account.email_masked)}</Banner>

      {loadError ? (
        <Banner tone="neg" role="alert">
          {loadError}
        </Banner>
      ) : portfolio ? (
        <pre className="ufa-u-pre">{JSON.stringify(portfolio, null, 2)}</pre>
      ) : null}
    </div>
  );
}
