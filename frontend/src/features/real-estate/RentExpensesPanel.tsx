import { Button } from "../../components/Button";
import { formatCompactRupees, formatDate, formatPercent, formatRupees } from "../../lib/format";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { RentData } from "./loanRent.props";

export interface RentExpensesPanelProps {
  data: RentData;
  occupancy: "rented" | "vacant";
  investedCost?: string | null;
  onEditRent: () => void;
}

export function RentExpensesPanel({ data, occupancy, investedCost, onEditRent }: RentExpensesPanelProps) {
  const copy = realEstateLoanRentCopy.rent;

  if (occupancy === "vacant") {
    return (
      <div className="font-body">
        <Button type="button" variant="secondary" onClick={onEditRent}>
          {copy.notRented}
        </Button>
      </div>
    );
  }

  const currentRent = data.items.find((item) => item.kind === "rent" && item.to_date === null);
  const expenseItems = data.items.filter((item) => item.kind !== "rent");
  const rentHistoryItems = data.items.filter((item) => item.kind === "rent");

  const expenseLabel = (kind: string) => {
    if (kind === "maintenance") return copy.maintenance;
    if (kind === "property_tax") return copy.propertyTax;
    return kind;
  };

  return (
    <div className="flex flex-col gap-[var(--space-4)] font-body text-[var(--ui-text)]">
      <div className="flex justify-end">
        <Button type="button" variant="secondary" size="sm" onClick={onEditRent}>
          {copy.edit}
        </Button>
      </div>

      <div className="grid grid-cols-2 gap-[var(--space-3)] md:grid-cols-4">
        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.monthly}</div>
          <div data-testid="re-rent-monthly" className="mt-[var(--space-1)] font-display text-lg font-bold">
            {currentRent ? formatRupees(currentRent.amount) : "—"}
          </div>
          {currentRent && (
            <div className="mt-[var(--space-1)] text-xs text-[var(--ui-text-muted)]">
              {copy.rentedSince.replace("{date}", formatDate(currentRent.from_date))}
            </div>
          )}
        </div>

        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.annual}</div>
          <div data-testid="re-rent-annual" className="mt-[var(--space-1)] font-display text-lg font-bold">
            {formatCompactRupees(data.annual_rent)}
          </div>
          <div className="mt-[var(--space-1)] text-xs text-[var(--ui-text-muted)]">
            {copy.annualSub}
          </div>
        </div>

        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.gross}</div>
          <div data-testid="re-rent-gross-yield" className="mt-[var(--space-1)] font-display text-lg font-bold">
            {formatPercent(data.gross_yield)}
          </div>
          <div className="mt-[var(--space-1)] text-xs text-[var(--ui-text-muted)]">
            {copy.onValue}
          </div>
        </div>

        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.onCost}</div>
          <div data-testid="re-rent-yield-on-cost" className="mt-[var(--space-1)] font-display text-lg font-bold">
            {formatPercent(data.yield_on_cost)}
          </div>
          {investedCost && (
            <div className="mt-[var(--space-1)] text-xs text-[var(--ui-text-muted)]">
              on {formatCompactRupees(investedCost)} invested
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-[var(--space-4)] md:grid-cols-2">
        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
          <h6 className="mb-[var(--space-3)] font-display text-sm font-semibold">
            {copy.expenses}
          </h6>
          <table className="w-full text-sm">
            <tbody>
              {expenseItems.map((item, idx) => (
                <tr key={`${item.kind}-${idx}`} className="border-t border-[var(--ui-divider)] first:border-t-0">
                  <td className="py-[var(--space-2)] text-[var(--ui-text)]">
                    {expenseLabel(item.kind)}
                  </td>
                  <td className="py-[var(--space-2)] text-right font-semibold text-[var(--ui-text)]">
                    {formatRupees(item.amount)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
          <h6 className="mb-[var(--space-3)] font-display text-sm font-semibold">{copy.keep}</h6>
          <dl className="flex flex-col gap-[var(--space-2)] text-sm">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <dt className="text-[var(--ui-text-muted)]">{copy.netIncome}</dt>
              <dd data-testid="re-rent-net-income" className="font-semibold text-[var(--ui-text)]">
                {formatRupees(data.annual_net_rent)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <dt className="text-[var(--ui-text-muted)]">{copy.netYield}</dt>
              <dd data-testid="re-rent-net-yield" className="font-semibold text-[var(--ui-text)]">
                {formatPercent(data.net_yield)}
              </dd>
            </div>
          </dl>
          <p className="mt-[var(--space-2)] text-xs text-[var(--ui-text-muted)]">{copy.emiNote}</p>
        </section>
      </div>

      <section
        data-testid="re-rent-history"
        className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
      >
        <h6 className="mb-[var(--space-3)] font-display text-sm font-semibold">{copy.history}</h6>
        <table className="w-full text-sm">
          <tbody>
            {rentHistoryItems.map((item, idx) => (
              <tr key={`${item.from_date}-${idx}`} className="border-t border-[var(--ui-divider)] first:border-t-0">
                <td className="py-[var(--space-2)] text-[var(--ui-text)]">
                  {formatDate(item.from_date)} –{" "}
                  {item.to_date ? formatDate(item.to_date) : copy.today}
                </td>
                <td className="py-[var(--space-2)] text-right font-semibold text-[var(--ui-text)]">
                  {formatRupees(item.amount)} {copy.perMonth}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
