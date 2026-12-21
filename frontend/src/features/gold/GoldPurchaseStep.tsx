import { useState } from "react";
import { Button } from "../../components/Button";
import { DatePicker } from "../../components/DatePicker";
import { formatIndianInteger, formatRupees } from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { goldAddCopy } from "./goldAddCopy";
import type { GoldPurchaseRow, GoldPurchaseTotals } from "./goldAdd.types";

type KnowMode = "units_price" | "units_amount";

function formatUnits(units: string): string {
  const trimmed = units.trim();
  if (/^\d+$/.test(trimmed)) {
    return formatIndianInteger(BigInt(trimmed));
  }
  return units;
}

export interface GoldPurchaseStepProps {
  purchases: GoldPurchaseRow[];
  totals: GoldPurchaseTotals;
  onChange: (purchases: GoldPurchaseRow[]) => void;
  onBack: () => void;
  onReview: () => void;
}

export function GoldPurchaseStep({
  purchases,
  totals,
  onChange,
  onBack,
  onReview,
}: GoldPurchaseStepProps) {
  const [mode, setMode] = useState<KnowMode>("units_price");

  const displayRows: GoldPurchaseRow[] =
    purchases.length > 0
      ? purchases
      : [{ date: "", units: "", price: "", amount: "" }];

  const updateRow = (index: number, patch: Partial<GoldPurchaseRow>) => {
    const next = displayRows.map((row, idx) =>
      idx === index ? { ...row, ...patch } : row,
    );
    onChange(next);
  };

  const removeRow = (index: number) => {
    const next = purchases.filter((_, idx) => idx !== index);
    onChange(next);
  };

  const autoBadge = (
    <span
      aria-hidden="true"
      className="rounded-full bg-[var(--pos-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--pos-text)]"
    >
      {goldAddCopy.auto}
    </span>
  );

  return (
    <section className="space-y-[var(--space-4)]">
      <div className="flex flex-wrap items-center gap-[var(--space-3)]">
        <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldAddCopy.purchase.iKnow}
        </span>
        <div className="flex flex-wrap gap-[var(--space-2)]">
          <button
            type="button"
            aria-pressed={mode === "units_price"}
            onClick={() => setMode("units_price")}
            className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
              mode === "units_price"
                ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
                : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
            }`}
          >
            {goldAddCopy.purchase.unitsPrice}
          </button>
          <button
            type="button"
            aria-pressed={mode === "units_amount"}
            onClick={() => setMode("units_amount")}
            className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
              mode === "units_amount"
                ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
                : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
            }`}
          >
            {goldAddCopy.purchase.unitsAmount}
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-[length:var(--type-caption-size)]">
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-left font-bold uppercase text-[var(--ui-text-muted)]">
              <th scope="col" className="py-[var(--space-2)] pr-[var(--space-2)]">
                {goldAddCopy.purchase.date}
              </th>
              <th scope="col" className="py-[var(--space-2)] px-[var(--space-2)] text-right">
                {goldAddCopy.purchase.units}
              </th>
              <th scope="col" className="py-[var(--space-2)] px-[var(--space-2)] text-right">
                {goldAddCopy.purchase.price}
              </th>
              <th scope="col" className="py-[var(--space-2)] px-[var(--space-2)] text-right">
                {goldAddCopy.purchase.amount}
              </th>
              <th scope="col" className="py-[var(--space-2)] pl-[var(--space-2)]" />
            </tr>
          </thead>
          <tbody>
            {displayRows.map((row, index) => (
              <tr key={index} className="border-b border-[var(--ui-divider)]">
                <td className="py-[var(--space-2)] pr-[var(--space-2)]">
                  <DatePicker
                    value={row.date}
                    ariaLabel={goldAddCopy.purchase.date}
                    onChange={(nextIso) => updateRow(index, { date: nextIso })}
                    className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                  />
                </td>
                <td className="py-[var(--space-2)] px-[var(--space-2)] text-right">
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-label={goldAddCopy.purchase.units}
                    value={row.units}
                    onChange={(e) => updateRow(index, { units: e.target.value })}
                    className="w-full rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-right tabular-nums text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                  />
                </td>
                <td className="py-[var(--space-2)] px-[var(--space-2)] text-right">
                  <div className="flex items-center justify-end gap-[var(--space-1)]">
                    {mode === "units_amount" && autoBadge}
                    <input
                      type="text"
                      inputMode="decimal"
                      aria-label={goldAddCopy.purchase.price}
                      value={row.price}
                      onChange={(e) => updateRow(index, { price: e.target.value })}
                      className={`w-full rounded-[var(--radius-sm)] border border-[var(--ui-border)] px-[var(--space-2)] py-[var(--space-1)] text-right tabular-nums focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                        mode === "units_amount"
                          ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                          : "bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                      }`}
                    />
                  </div>
                </td>
                <td className="py-[var(--space-2)] px-[var(--space-2)] text-right">
                  <div className="flex items-center justify-end gap-[var(--space-1)]">
                    {mode === "units_price" && autoBadge}
                    <input
                      type="text"
                      inputMode="decimal"
                      aria-label={goldAddCopy.purchase.amount}
                      value={row.amount}
                      onChange={(e) => updateRow(index, { amount: e.target.value })}
                      className={`w-full rounded-[var(--radius-sm)] border border-[var(--ui-border)] px-[var(--space-2)] py-[var(--space-1)] text-right tabular-nums focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                        mode === "units_price"
                          ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                          : "bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                      }`}
                    />
                  </div>
                </td>
                <td className="py-[var(--space-2)] pl-[var(--space-2)] text-right">
                  <button
                    type="button"
                    onClick={() => removeRow(index)}
                    className="rounded-[var(--radius-sm)] px-[var(--space-2)] py-[var(--space-1)] text-[var(--ui-text-muted)] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                  >
                    ✕
                  </button>
                </td>
              </tr>
            ))}
            <tr
              data-testid="gd-purchase-total"
              className="border-t border-[var(--ui-border)] bg-[var(--ui-card)] font-bold text-[var(--ui-text)]"
            >
              <td className="py-[var(--space-3)] pr-[var(--space-2)]">
                {goldAddCopy.purchase.total}
              </td>
              <td className="py-[var(--space-3)] px-[var(--space-2)] text-right tabular-nums">
                {formatUnits(totals.units)}
              </td>
              <td className="py-[var(--space-3)] px-[var(--space-2)] text-right tabular-nums">
                {`${formatRupees(totals.average_price)} ${goldAddCopy.purchase.average}`}
              </td>
              <td className="py-[var(--space-3)] px-[var(--space-2)] text-right tabular-nums">
                {formatRupees(totals.amount)}
              </td>
              <td className="py-[var(--space-3)] pl-[var(--space-2)]" />
            </tr>
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center gap-[var(--space-3)]">
        <button
          type="button"
          onClick={() =>
            onChange([...purchases, { date: "", units: "", price: "", amount: "" }])
          }
          className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)] hover:border-[var(--ui-border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        >
          {goldAddCopy.purchase.add}
        </button>
        <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldAddCopy.purchase.charges}
        </span>
      </div>

      <div className="flex items-center justify-between pt-[var(--space-2)]">
        <Button type="button" variant="secondary" onClick={onBack}>
          {assetsSharedCopy.steps.back}
        </Button>
        <Button type="button" variant="primary" onClick={onReview}>
          {assetsSharedCopy.steps.review}
        </Button>
      </div>
    </section>
  );
}
