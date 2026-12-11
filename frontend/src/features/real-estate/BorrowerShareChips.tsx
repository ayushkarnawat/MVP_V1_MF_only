import { useId, useState } from "react";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { BorrowerShare, Owner } from "./loanRent.props";

export interface BorrowerShareChipsProps {
  owners: Owner[];
  value: BorrowerShare[] | null;
  onChange: (next: BorrowerShare[] | null) => void;
  // The loan API stores one family percentage, not per-member shares, so the
  // detail page shows these read-only (controls disabled, no change emitted).
  readOnly?: boolean;
}

export function BorrowerShareChips({ owners, value, onChange, readOnly = false }: BorrowerShareChipsProps) {
  const copy = realEstateLoanRentCopy.borrower;
  const headingId = useId();
  const [chooseOpen, setChooseOpen] = useState(false);

  const familyOwners = owners.filter(
    (owner): owner is Owner & { member_id: string } => owner.member_id !== null,
  );

  const handleSameClick = () => {
    if (readOnly) return;
    setChooseOpen(false);
    onChange(null);
  };

  const handleOnlyClick = (memberId: string) => {
    if (readOnly) return;
    setChooseOpen(false);
    onChange([{ member_id: memberId, share_pct: "100" }]);
  };

  const handleChooseClick = () => {
    setChooseOpen((prev) => !prev);
  };

  const handleShareChange = (memberId: string, sharePct: string) => {
    if (readOnly) return;
    const base = familyOwners.map((owner) => {
      const existing = value?.find((v) => v.member_id === owner.member_id);
      return {
        member_id: owner.member_id,
        share_pct:
          owner.member_id === memberId
            ? sharePct
            : (existing?.share_pct ?? owner.share_pct),
      };
    });
    onChange(base);
  };

  const chipClass = (pressed: boolean) =>
    `cursor-pointer rounded-full px-[var(--space-3)] py-[var(--space-1)] text-xs font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)] ${
      pressed
        ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
        : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
    }`;

  return (
    <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)] font-body text-[var(--ui-text)]">
      <h6 id={headingId} className="mb-[var(--space-3)] font-display text-sm font-semibold">
        {copy.title}
      </h6>

      <div role="group" aria-labelledby={headingId} className="flex flex-wrap gap-[var(--space-2)]">
        <button
          type="button"
          disabled={readOnly}
          aria-pressed={!chooseOpen && value === null}
          onClick={handleSameClick}
          className={chipClass(!chooseOpen && value === null)}
        >
          {copy.same}
        </button>

        {familyOwners.map((owner) => {
          const isOnly =
            !chooseOpen &&
            value !== null &&
            value.length === 1 &&
            value[0].member_id === owner.member_id &&
            value[0].share_pct === "100";

          return (
            <button
              key={owner.member_id}
              type="button"
              disabled={readOnly}
              aria-pressed={isOnly}
              onClick={() => handleOnlyClick(owner.member_id)}
              className={chipClass(isOnly)}
            >
              {copy.only.replace("{name}", owner.name ?? "")}
            </button>
          );
        })}

        <button
          type="button"
          disabled={readOnly}
          aria-pressed={chooseOpen}
          onClick={handleChooseClick}
          className={chipClass(chooseOpen)}
        >
          {copy.choose}
        </button>
      </div>

      {chooseOpen && (
        <div
          data-testid="re-borrower-shares"
          className="mt-[var(--space-3)] flex flex-col gap-[var(--space-2)] border-t border-[var(--ui-divider)] pt-[var(--space-3)]"
        >
          {familyOwners.map((owner) => {
            const currentPct =
              value?.find((v) => v.member_id === owner.member_id)?.share_pct ?? owner.share_pct;
            return (
              <div key={owner.member_id} className="flex items-center justify-between gap-[var(--space-2)] text-sm">
                <span>{owner.name}</span>
                <div className="flex items-center gap-[var(--space-1)]">
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-label={`Share of ${owner.name ?? ""}`}
                    value={currentPct}
                    onChange={(e) => handleShareChange(owner.member_id, e.target.value)}
                    className="w-16 rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-right text-sm text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                  />
                  <span>%</span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
