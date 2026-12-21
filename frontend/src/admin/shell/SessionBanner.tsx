import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { auditCopy as copy } from "../features/audit/auditCopy";
import { extendSession, fetchMe, signOut } from "../features/today/todayApi";
import type { AdminMe } from "../lib/adminTypes";

const WARNING_THRESHOLD_SECONDS = 120;
const IDLE_LIMIT_MINUTES = 30;
const POLL_INTERVAL_MS = 60_000;

interface SessionBannerProps {
  initialMe?: AdminMe;
  me?: AdminMe;
  nowIso?: string;
  onMeChange?: (me: AdminMe) => void;
  disablePolling?: boolean;
}

export function SessionBanner({
  initialMe,
  me,
  onMeChange,
  disablePolling = false,
}: SessionBannerProps) {
  const navigate = useNavigate();
  const sourceMe = me ?? initialMe;
  const [secondsLeft, setSecondsLeft] = useState<number>(
    sourceMe?.idle_seconds_left ?? 1800,
  );
  const [extending, setExtending] = useState(false);
  const signedOutRef = useRef(false);

  useEffect(() => {
    if (me !== undefined) {
      setSecondsLeft(me.idle_seconds_left);
    }
  }, [me]);

  useEffect(() => {
    const tick = window.setInterval(() => {
      setSecondsLeft((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => window.clearInterval(tick);
  }, []);

  useEffect(() => {
    if (disablePolling) return;
    const poll = window.setInterval(() => {
      void fetchMe()
        .then((next) => {
          setSecondsLeft(next.idle_seconds_left);
          onMeChange?.(next);
        })
        .catch(() => {});
    }, POLL_INTERVAL_MS);
    return () => window.clearInterval(poll);
  }, [disablePolling, onMeChange]);

  useEffect(() => {
    if (secondsLeft > 0 || signedOutRef.current) return;
    signedOutRef.current = true;
    void signOut()
      .catch(() => {})
      .finally(() => {
        navigate("/admin/sign-in");
      });
  }, [secondsLeft, navigate]);

  if (secondsLeft > WARNING_THRESHOLD_SECONDS || secondsLeft <= 0) {
    return null;
  }

  const minutesLeft = Math.max(1, Math.ceil(secondsLeft / 60));
  const idleMinutes = Math.max(0, IDLE_LIMIT_MINUTES - minutesLeft);
  const leadText =
    minutesLeft === 1
      ? copy.NEW_sessionOneMinute
      : copy.sessionLead(minutesLeft);

  async function handleStaySignedIn() {
    if (extending) return;
    setExtending(true);
    try {
      await extendSession();
      const next = await fetchMe();
      setSecondsLeft(next.idle_seconds_left);
      onMeChange?.(next);
    } catch {
      // handled by adminFetch on 401
    } finally {
      setExtending(false);
    }
  }

  return (
    <div
      className="ufa-session-banner"
      role="alert"
      data-testid="mf-ad-session-banner"
    >
      <svg
        className="ufa-session-banner-icon"
        viewBox="0 0 24 24"
        width="16"
        height="16"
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
      <span className="ufa-session-banner-text">
        <b>{leadText}</b>
        {copy.sessionIdle(idleMinutes)}
      </span>
      <button
        type="button"
        className="ufa-session-stay"
        data-testid="mf-ad-session-stay"
        data-clickable
        data-effect="extend-session"
        disabled={extending}
        onClick={handleStaySignedIn}
      >
        {copy.staySignedIn}
      </button>
    </div>
  );
}
