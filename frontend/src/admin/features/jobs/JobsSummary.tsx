import type { JobRow, JobsResponse } from "../../lib/adminTypes";
import { formatClock } from "../../lib/istTime";
import { jobsCopy } from "./jobsCopy";

interface JobsSummaryProps {
  summary: JobsResponse["summary"];
  rows: JobRow[];
}

function failedNote(rows: JobRow[]): string {
  const row = rows.find(item => item.status === "failed");
  if (!row) return "—";
  const time = row.last_run_at ? formatClock(row.last_run_at) : "";
  return time ? `${row.display_name}, ${time}` : row.display_name;
}

function missedNote(rows: JobRow[]): string {
  const row = rows.find(item => item.status === "missed");
  return row ? jobsCopy.missedNote(row.display_name) : "—";
}

export function JobsSummary({ summary, rows }: JobsSummaryProps) {
  const cards = [
    {
      label: jobsCopy.summaryLabels[0],
      value: String(summary.runs_today),
      note: jobsCopy.sinceMidnight,
      tone: "neutral",
    },
    {
      label: jobsCopy.summaryLabels[1],
      value: String(summary.failed),
      note: failedNote(rows),
      tone: summary.failed > 0 ? "neg" : "neutral",
    },
    {
      label: jobsCopy.summaryLabels[2],
      value: String(summary.warnings),
      note: jobsCopy.warningsNote,
      tone: "neutral",
    },
    {
      label: jobsCopy.summaryLabels[3],
      value: String(summary.missed),
      note: missedNote(rows),
      tone: summary.missed > 0 ? "neg" : "neutral",
    },
  ] as const;

  return (
    <div className="mf-ad-jobs-summary">
      {cards.map(card => (
        <div
          key={card.label}
          className="mf-ad-jobs-card"
          data-testid="mf-ad-jobs-summary-card"
          data-tone={card.tone}
        >
          <div className="mf-ad-jobs-eyebrow">{card.label}</div>
          <div className={card.tone === "neg" ? "mf-ad-jobs-mid neg" : "mf-ad-jobs-mid"}>{card.value}</div>
          <div className="mf-ad-jobs-note">{card.note}</div>
        </div>
      ))}
    </div>
  );
}
