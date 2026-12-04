import { DEBT_DETAIL_LABELS, DEBT_NOT_SCORED_REASON, DEBT_NOT_SCORED_TITLE } from "../fundCopy";

export function NotScoredCard() {
  return (
    <section
      aria-label={DEBT_NOT_SCORED_TITLE}
      className="rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4"
    >
      <h3 className="mb-3 text-base font-semibold text-[var(--ui-text)]">{DEBT_DETAIL_LABELS.score}</h3>
      <div
        data-testid="debt-fund-not-scored"
        className="rounded-lg border border-[var(--info-border)] bg-[var(--info-bg)] px-3.5 py-2.5 text-sm text-[var(--info-text)]"
      >
        <span className="font-semibold">{DEBT_NOT_SCORED_TITLE}</span>{" "}
        <span>{DEBT_NOT_SCORED_REASON}</span>
      </div>
    </section>
  );
}
