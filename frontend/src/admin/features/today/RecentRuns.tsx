import { Link } from "react-router";
import { formatClock, formatTook } from "../../lib/istTime";
import type { RunRow } from "../../lib/adminTypes";
import { Chip, type ChipTone } from "../../components/Chip";
import type { TodayRun } from "./fixtures";
import { todayCopy as copy } from "./todayCopy";

interface RecentRunsProps {
  runs: (RunRow | TodayRun)[];
}

function outcomeMeta(run: RunRow | TodayRun): { tone: ChipTone; label: string } {
  const withText = run as Partial<TodayRun>;
  const label =
    withText.outcome_text ??
    (run.status === "ok"
      ? copy.outcomes.ok
      : run.status === "attention"
        ? copy.outcomes.attention
        : run.status === "failed"
          ? copy.outcomes.failed
          : run.status);

  const tone: ChipTone =
    run.status === "ok"
      ? "pos"
      : run.status === "attention"
        ? "warn"
        : run.status === "failed" || run.status === "missed"
          ? "neg"
          : "muted";

  return { tone, label };
}

function OutcomeIcon({ status }: { status: RunRow["status"] | "scheduled" }) {
  if (status === "ok") {
    return (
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
        <path d="m5 12 5 5 9-10" />
      </svg>
    );
  }
  if (status === "attention") {
    return (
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
    );
  }
  if (status === "failed" || status === "missed") {
    return (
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
        <path d="M6 6l12 12M18 6 6 18" />
      </svg>
    );
  }
  return null;
}

export function RecentRuns({ runs }: RecentRunsProps) {
  return (
    <section className="ufa-today-card ufa-today-runs-card">
      <div className="ufa-today-runs-head">
        <h3 className="ufa-today-h3">{copy.recentRuns}</h3>
        <Link className="ufa-today-link" to="/admin/jobs">
          {copy.allRuns}
        </Link>
      </div>
      <div className="ufa-today-table-wrap">
        <table className="ufa-today-table" data-testid="mf-ad-today-runs">
          <thead>
            <tr>
              {copy.runHeaders.map((header) => (
                <th key={header}>{header}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => {
              const withText = run as Partial<TodayRun>;
              const started =
                withText.started_text ??
                (run.started_at ? formatClock(run.started_at) : "—");
              const took = formatTook(run.took_seconds);
              const { tone, label } = outcomeMeta(run);
              const notes =
                withText.notes ?? (run.warnings[0] ? run.warnings[0] : "—");

              return (
                <tr key={run.id}>
                  <td>{run.job}</td>
                  <td>{started}</td>
                  <td>{took}</td>
                  <td>
                    <Chip tone={tone}>
                      <OutcomeIcon status={run.status} />
                      {label}
                    </Chip>
                  </td>
                  <td>{notes}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
