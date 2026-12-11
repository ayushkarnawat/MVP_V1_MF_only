import { useId } from "react";
import { Info } from "lucide-react";
import { Button } from "../../components/Button";
import { formatCompactRupees } from "../../lib/format";
import { OwnershipRelationRow } from "./OwnershipRelationRow";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { Owner } from "./loanRent.props";

export interface OwnershipSplitEditorProps {
  owners: Owner[];
  familyNetValue: string;
  onChange: (next: Owner[]) => void;
  onSave: (owners: Owner[]) => void;
}

function sumDecimalStrings(values: string[]): string {
  const parsed = values.map((raw) => {
    const s = raw.trim();
    const match = s.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
    if (!match) return { neg: false, intPart: "0", fracPart: "" };
    return { neg: match[1] === "-", intPart: match[2], fracPart: match[3] ?? "" };
  });

  const maxScale = parsed.reduce((max, p) => Math.max(max, p.fracPart.length), 0);
  const scaleFactor = 10n ** BigInt(maxScale);

  let total = 0n;
  for (const p of parsed) {
    const scaled =
      BigInt(p.intPart) * scaleFactor + BigInt(p.fracPart.padEnd(maxScale, "0") || "0");
    total += p.neg ? -scaled : scaled;
  }

  if (maxScale === 0) return total.toString();

  const neg = total < 0n;
  const abs = neg ? -total : total;
  const intPart = abs / scaleFactor;
  const fracPart = (abs % scaleFactor).toString().padStart(maxScale, "0").replace(/0+$/, "");
  const sign = neg ? "-" : "";
  return fracPart ? `${sign}${intPart}.${fracPart}` : `${sign}${intPart}`;
}

export function OwnershipSplitEditor({
  owners,
  familyNetValue,
  onChange,
  onSave,
}: OwnershipSplitEditorProps) {
  const copy = realEstateLoanRentCopy.owners;
  const mustTotalId = useId();
  const totalStr = sumDecimalStrings(owners.map((owner) => owner.share_pct));
  const isTotal100 = totalStr === "100";

  const handleRowChange = (index: number, next: Owner) => {
    const updated = owners.slice();
    updated[index] = next;
    onChange(updated);
  };

  return (
    <div className="flex flex-col gap-[var(--space-4)] font-body text-[var(--ui-text)]">
      <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
        <div className="mb-[var(--space-3)] flex flex-wrap items-center justify-between gap-[var(--space-2)]">
          <h6 className="font-display text-sm font-semibold">{copy.title}</h6>
          <span
            role="status"
            data-testid="re-ownership-total"
            className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold ${
              isTotal100
                ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                : "bg-[var(--warn-bg)] text-[var(--warn-text)]"
            }`}
          >
            {copy.total.replace("{n}", totalStr)}
          </span>
        </div>

        <div role="table" className="w-full">
          <div role="rowgroup">
            <div
              role="row"
              className="grid grid-cols-3 gap-[var(--space-3)] pb-[var(--space-2)] text-xs font-medium text-[var(--ui-text-muted)]"
            >
              <div role="columnheader">{copy.columns[0]}</div>
              <div role="columnheader">{copy.columns[1]}</div>
              <div role="columnheader" className="text-right">
                {copy.columns[2]}
              </div>
            </div>
          </div>

          <div role="rowgroup">
            {owners.map((owner, index) =>
              owner.member_id === null ? (
                <OwnershipRelationRow
                  key={`outside-${index}`}
                  value={owner}
                  onChange={(next) => handleRowChange(index, next)}
                />
              ) : (
                <div
                  key={owner.member_id}
                  role="row"
                  className="grid grid-cols-3 items-center gap-[var(--space-3)] border-t border-[var(--ui-divider)] py-[var(--space-2)] text-sm"
                >
                  <div role="cell">{owner.name}</div>
                  <div role="cell" className="text-[var(--ui-text-muted)]">
                    {copy.familyMember}
                  </div>
                  <div role="cell" className="flex items-center justify-end gap-[var(--space-1)]">
                    <input
                      type="text"
                      inputMode="decimal"
                      aria-label={`Share of ${owner.name ?? ""}`}
                      value={owner.share_pct}
                      onChange={(e) =>
                        handleRowChange(index, { ...owner, share_pct: e.target.value })
                      }
                      className="w-16 rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-right text-sm text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                    />
                    <span>%</span>
                  </div>
                </div>
              ),
            )}
          </div>
        </div>

        <p className="mt-[var(--space-2)] text-xs text-[var(--ui-text-muted)]">{copy.hint}</p>

        <div className="mt-[var(--space-3)] flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--info-border)] bg-[var(--info-bg)] px-[var(--space-3)] py-[var(--space-2)] text-sm text-[var(--info-text)]">
          <Info className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            {copy.familyNet}{" "}
            <b data-testid="re-ownership-family-net">{formatCompactRupees(familyNetValue)}</b>
          </span>
        </div>

        <div className="mt-[var(--space-3)] flex items-center justify-end gap-[var(--space-3)]">
          {!isTotal100 && (
            <span id={mustTotalId} className="sr-only">
              {copy.mustTotal}
            </span>
          )}
          <Button
            type="button"
            variant="primary"
            disabled={!isTotal100}
            aria-describedby={!isTotal100 ? mustTotalId : undefined}
            onClick={() => onSave(owners)}
          >
            {copy.save}
          </Button>
        </div>
      </section>
    </div>
  );
}
