import { formatDate } from "@/lib/format";
import {
  DEBT_BASIS_LABELS,
  DEBT_PROFILE_LABELS,
  DEBT_DETAIL_LABELS,
  DEBT_PROVENANCE_TITLE,
  DEBT_REASON_COPY,
} from "../fundCopy";
import type { CompositionResponse } from "../types";

export interface DebtStateNotesProps {
  composition: CompositionResponse;
}

const CARD_CLASS =
  "rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4";

const BASIS_METRIC_LABELS: Record<string, string> = {
  ytm: DEBT_PROFILE_LABELS.ytm,
  modified_duration: DEBT_PROFILE_LABELS.modified_duration,
  macaulay_duration: DEBT_PROFILE_LABELS.macaulay_duration,
  average_maturity: DEBT_PROFILE_LABELS.average_maturity,
  prc_rate_class: DEBT_PROFILE_LABELS.prc,
  prc_credit_class: DEBT_PROFILE_LABELS.prc,
  riskometer: DEBT_PROFILE_LABELS.riskometer,
};

const CARD_LABELS: Record<string, string> = {
  composition: DEBT_DETAIL_LABELS.unknown,
  debt_profile: DEBT_DETAIL_LABELS.unknown,
  allocation_rating: DEBT_DETAIL_LABELS.unratedBonds,
  ytm: DEBT_PROFILE_LABELS.ytm,
  modified_duration: DEBT_PROFILE_LABELS.modified_duration,
  macaulay_duration: DEBT_PROFILE_LABELS.macaulay_duration,
  average_maturity: DEBT_PROFILE_LABELS.average_maturity,
  prc: DEBT_PROFILE_LABELS.prc,
  riskometer: DEBT_PROFILE_LABELS.riskometer,
};

function buildProvenanceRows(composition: CompositionResponse) {
  const dp = composition.debt_profile;
  if (!dp) return [];

  const hasNonFileBasis = Object.values(dp.basis).some(
    (b) => b != null && b !== "file_footer"
  );
  if (!hasNonFileBasis) return [];

  const groups = new Map<
    string,
    { labels: string[]; source: string }
  >();

  for (const [key, basis] of Object.entries(dp.basis)) {
    if (!basis) continue;
    const label = BASIS_METRIC_LABELS[key];
    if (!label) continue;

    const asOf = dp.as_of[key];
    const dateText = asOf ? formatDate(asOf) : null;
    const basisText = DEBT_BASIS_LABELS[basis];
    const source =
      dateText && dateText !== DEBT_DETAIL_LABELS.missing ? `${basisText}, ${dateText}` : basisText;

    const groupKey = `${basis}::${asOf ?? ""}`;
    const existing = groups.get(groupKey);
    if (existing) {
      if (!existing.labels.includes(label)) {
        existing.labels.push(label);
      }
    } else {
      groups.set(groupKey, { labels: [label], source });
    }
  }

  return Array.from(groups.entries()).map(([key, group]) => ({
    key,
    label: group.labels.join(", "),
    source: group.source,
  }));
}

export function DebtStateNotes({ composition }: DebtStateNotesProps) {
  const notes = composition.state_notes ?? [];
  const lateNote = notes.find((n) => n.reason === "file_late") ?? null;
  const lowConfidenceNote =
    notes.find((n) => n.reason === "low_confidence_class") ?? null;
  const stateRows = notes.filter(
    (n) => n.reason !== "file_late" && n.reason !== "low_confidence_class"
  );
  const provenanceRows = buildProvenanceRows(composition);

  if (
    !lateNote &&
    !lowConfidenceNote &&
    stateRows.length === 0 &&
    provenanceRows.length === 0
  ) {
    return null;
  }

  return (
    <div className="space-y-4">
      {lateNote ? (
        <div
          role="status"
          data-testid="debt-fund-late-banner"
          className="rounded-lg border border-[var(--warn-border)] bg-[var(--warn-bg)] px-3.5 py-2.5 text-sm text-[var(--warn-text)]"
        >
          {lateNote.sentence}
        </div>
      ) : null}

      {provenanceRows.length > 0 ? (
        <section
          aria-labelledby="debt-provenance-title"
          className={CARD_CLASS}
        >
          <h3
            id="debt-provenance-title"
            className="mb-3 text-base font-semibold text-[var(--ui-text)]"
          >
            {DEBT_PROVENANCE_TITLE}
          </h3>
          <ul className="divide-y divide-[var(--ui-divider)]">
            {provenanceRows.map((row) => (
              <li
                key={row.key}
                className="flex items-center justify-between gap-3 py-2 text-xs"
              >
                <span className="text-[var(--ui-text-muted)]">{row.label}</span>
                <span className="text-right font-medium text-[var(--ui-text)]">
                  {row.source}
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {stateRows.length > 0 ? (
        <div className={CARD_CLASS}>
          <ul className="divide-y divide-[var(--ui-divider)]">
            {stateRows.map((note) => {
              const label = CARD_LABELS[note.card];
              return (
                <li
                  key={`${note.card}-${note.reason}`}
                  data-testid="debt-fund-state-row"
                  className="py-2 first:pt-0 last:pb-0"
                >
                  {label ? (
                    <div className="text-sm font-medium text-[var(--ui-text)]">
                      {label}
                    </div>
                  ) : null}
                  <p className="text-xs text-[var(--ui-text-muted)]">
                    {note.sentence}
                  </p>
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}

      {lowConfidenceNote ? (
        <div
          aria-label={DEBT_REASON_COPY.low_confidence_class}
          className={CARD_CLASS}
        >
          <h3 className="mb-2 text-sm font-medium text-[var(--ui-text)]">{DEBT_DETAIL_LABELS.class}</h3>
          <span className="inline-flex items-center rounded-md border border-[var(--warn-border)] bg-[var(--warn-bg)] px-2 py-0.5 text-xs font-semibold text-[var(--warn-text)]">
            {DEBT_REASON_COPY.low_confidence_class}
          </span>
          <p className="mt-2 text-xs text-[var(--ui-text-muted)]">
            {lowConfidenceNote.sentence}
          </p>
        </div>
      ) : null}
    </div>
  );
}
