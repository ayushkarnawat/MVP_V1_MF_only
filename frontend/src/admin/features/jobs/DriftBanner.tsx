import type { JobsResponse } from "../../lib/adminTypes";
import { formatClock } from "../../lib/istTime";
import { jobsCopy } from "./jobsCopy";

interface DriftBannerProps {
  drift: JobsResponse["drift"];
}

export function DriftBanner({ drift }: DriftBannerProps) {
  if (!drift) {
    return (
      <div className="mf-ad-jobs-ban b-i" data-testid="mf-ad-jobs-drift">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5M12 8h.01" />
        </svg>
        <span>{jobsCopy.NEW_notChecked}</span>
      </div>
    );
  }

  if (drift.ok) {
    return (
      <div className="mf-ad-jobs-ban b-i" data-testid="mf-ad-jobs-drift">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5M12 8h.01" />
        </svg>
        <span>{jobsCopy.matchedBanner(formatClock(drift.checked_at))}</span>
      </div>
    );
  }

  const groups = [
    { label: jobsCopy.NEW_missing, items: drift.missing_in_crontab },
    { label: jobsCopy.NEW_extra, items: drift.extra_in_crontab },
    { label: jobsCopy.NEW_scheduleDiffers, items: drift.schedule_differs },
  ].filter(group => group.items.length > 0);

  return (
    <div className="mf-ad-jobs-ban b-w" data-testid="mf-ad-jobs-drift">
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M12 3 2 20h20z" />
        <path d="M12 10v4M12 17h.01" />
      </svg>
      <div>
        <div>{jobsCopy.NEW_drift}</div>
        {groups.length > 0 && (
          <ul className="mf-ad-jobs-drift-list">
            {groups.map(group => (
              <li key={group.label}>
                {group.label}: {group.items.join(", ")}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
