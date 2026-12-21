import { useId } from "react";
import { Button } from "../../components/Button";
import { formatPercent, formatRupees } from "../../lib/format";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { RentData } from "./loanRent.props";

export interface RentCheckCardProps {
  propertyName: string;
  data: RentData;
  onKeep: () => void;
  onChanged: () => void;
  onVacant: () => void;
}

export function RentCheckCard({
  propertyName,
  data,
  onKeep,
  onChanged,
  onVacant,
}: RentCheckCardProps) {
  const copy = realEstateLoanRentCopy.check;
  const questionId = useId();
  const currentRent =
    data.items.find((item) => item.kind === "rent" && item.to_date === null) ??
    data.items.find((item) => item.kind === "rent");

  const questionText = copy.question.replace(
    "{amount}",
    currentRent ? formatRupees(currentRent.amount) : "—",
  );

  return (
    <section
      aria-describedby={questionId}
      className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)] font-body text-[var(--ui-text)]"
    >
      <h5 className="font-display text-base font-bold text-[var(--ui-text)]">
        {propertyName}
        {copy.titleSuffix}
      </h5>
      <p id={questionId} className="mt-[var(--space-2)] font-display text-lg font-bold text-[var(--ui-text)]">
        {questionText}
      </p>

      <div className="mt-[var(--space-3)] flex flex-wrap gap-[var(--space-2)]">
        <Button type="button" variant="primary" onClick={onKeep}>
          {copy.yes}
        </Button>
        <Button type="button" variant="secondary" onClick={onChanged}>
          {copy.changed}
        </Button>
        <Button type="button" variant="secondary" onClick={onVacant}>
          {copy.vacant}
        </Button>
      </div>

      <p className="mt-[var(--space-3)] rounded-[var(--radius-md)] bg-[var(--ui-card)] p-[var(--space-3)] text-xs text-[var(--ui-text-muted)]">
        {copy.yields
          .replace("{gross}", formatPercent(data.gross_yield, { digits: 2 }))
          .replace("{net}", formatPercent(data.net_yield, { digits: 2 }))}
      </p>
    </section>
  );
}
