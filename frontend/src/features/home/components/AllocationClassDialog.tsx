import { Fragment } from "react";
import { Info } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { SchemeLogo } from "../../../components/SchemeLogo";
import { formatLegendPercent } from "../allocationCopy";
import { allocationGreCopy } from "../allocationGreCopy";
import { formatRupees } from "../homeFormat";
import type { ClassFundOut, ClassRowOut } from "../types";

export interface AllocationClassDialogProps {
  open: boolean;
  onClose: () => void;
  row: ClassRowOut;
  bySource?: Record<string, string>;
  hideValues?: boolean;
  /** The row value is net of loans (Real Estate), so the header says so instead of "of your portfolio". */
  netOfLoans?: boolean;
  /** The element to focus on close. Radix only restores focus to a Dialog.Trigger, and this dialog has none. */
  returnFocusRef?: { current: HTMLElement | null };
}

const MASK = "••••••";

// Whole paise from a decimal string, by text, so nothing goes through a float (a Home rule).
const paise = (value: string | null) => {
  const [whole, fraction = ""] = (value ?? "0").trim().split(".");
  return Number(`${whole}${fraction.padEnd(2, "0").slice(0, 2)}`);
};
const fromPaise = (amount: number) => `${Math.floor(amount / 100)}.${String(amount % 100).padStart(2, "0")}`;

// Partial coverage (backend, S2): funds[] holds only the funds the analytics section disclosed, and each share is of the
// whole class, so the shares add up to less than 100. What is left is not a fund and is never drawn as a table row.
function remainderOf(row: ClassRowOut, funds: ClassFundOut[]) {
  if (funds.length === 0 || row.value === null) return null;
  const valuePaise = paise(row.value) - funds.reduce((sum, fund) => sum + paise(fund.value), 0);
  if (valuePaise <= 0) return null;
  const sharePaise = 10000 - funds.reduce((sum, fund) => sum + paise(fund.share_of_class), 0);
  return { value: fromPaise(valuePaise), share: fromPaise(Math.max(sharePaise, 0)) };
}

const GOLD_SOURCE_LABELS: Record<string, string> = allocationGreCopy.source.labels;
const OTHER_SOURCE_LABELS: Record<string, string> = allocationGreCopy.source.otherLabels;

export function AllocationClassDialog({ open, onClose, row, bySource, hideValues = false, netOfLoans = false, returnFocusRef }: AllocationClassDialogProps) {
  const money = (value: string | null) => (hideValues ? MASK : formatRupees(value));
  const funds = row.funds ?? [];
  const remainder = remainderOf(row, funds);
  const sourceEntries = bySource ? Object.entries(bySource) : [];
  const hasSources = sourceEntries.length > 0;

  // Others mixes funds looked through from holdings (cash and the like) with funds that have no holdings file yet and
  // were placed by category (hybrids, arbitrage). Name the two groups so the pop-up explains what is in the slice.
  const groupOthers = row.key === "others" && funds.some((fund) => fund.by_category) && funds.some((fund) => !fund.by_category);
  const groupHeading = (fund: ClassFundOut, index: number) => {
    if (!groupOthers) return null;
    const previous = index > 0 ? funds[index - 1] : null;
    if (previous && Boolean(previous.by_category) === Boolean(fund.by_category)) return null;
    return fund.by_category ? "Funds sorted by category (no holdings file yet)" : "Looked through from holdings";
  };

  const holdingContent = (
    <>
      {funds.length === 0 ? (
        <p className="text-sm text-[var(--ui-text-muted)]">Fund details are not available for this class yet.</p>
      ) : (
        <table aria-label={`Funds in ${row.label}`} className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-xs text-[var(--ui-text-muted)]">
              <th scope="col" className="py-2 pr-3 font-medium">Fund</th>
              <th scope="col" className="py-2 px-3 font-medium">Value</th>
              <th scope="col" className="py-2 pl-3 font-medium">Share of class</th>
            </tr>
          </thead>
          <tbody>
            {funds.map((fund, index) => (
              <Fragment key={fund.scheme_id}>
              {groupHeading(fund, index) ? (
                <tr data-testid="others-group">
                  <th scope="rowgroup" colSpan={3} className="pt-3 pb-1 text-xs font-semibold text-[var(--ui-text-muted)]">{groupHeading(fund, index)}</th>
                </tr>
              ) : null}
              <tr className="border-b border-[var(--ui-divider)]">
                <td className="py-2 pr-3">
                  <span className="inline-flex items-center gap-2 text-[var(--ui-text)]">
                    <SchemeLogo schemeName={fund.name} size="sm" />
                    <span>{fund.name}</span>
                    {fund.by_category ? <span data-testid="fund-by-category" className="text-xs text-[var(--ui-text-muted)]">by category</span> : null}
                  </span>
                </td>
                <td className="py-2 px-3 text-[var(--ui-text)]">{money(fund.value)}</td>
                <td className="py-2 pl-3 text-[var(--ui-text-muted)]">{formatLegendPercent(fund.share_of_class)}</td>
              </tr>
              </Fragment>
            ))}
          </tbody>
        </table>
      )}
      {remainder ? (
        <p data-testid="class-remainder" className="text-xs text-[var(--ui-text-muted)]">
          Not attributed to a fund: {money(remainder.value)} ({formatLegendPercent(remainder.share)} of this class)
        </p>
      ) : null}
    </>
  );

  return (
    <Dialog open={open} onOpenChange={(next) => { if (!next) onClose(); }}>
      <DialogContent onCloseAutoFocus={(event) => { if (returnFocusRef?.current) { event.preventDefault(); returnFocusRef.current.focus(); } }}>
        <DialogHeader>
          <DialogTitle>{row.label}</DialogTitle>
          <DialogDescription>
            {netOfLoans
              // Property amounts here are net of loans, like its source rows and its tile.
              ? <>{money(row.value)} · {formatLegendPercent(row.percentage)} {allocationGreCopy.tiles.netOfLoans}</>
              : <>{money(row.value)} · {formatLegendPercent(row.percentage)} of your portfolio</>}
          </DialogDescription>
        </DialogHeader>
        {hasSources ? (
          <Tabs key={row.key} defaultValue="source">
            <TabsList>
              <TabsTrigger value="source" className="focus-visible:ring-[var(--ui-focus)]">
                {allocationGreCopy.source.tabSource}
              </TabsTrigger>
              <TabsTrigger value="holding" className="focus-visible:ring-[var(--ui-focus)]">
                {allocationGreCopy.source.tabHolding}
              </TabsTrigger>
            </TabsList>
            <TabsContent value="source">
              <dl className="divide-y divide-[var(--ui-divider)] text-sm">
                {sourceEntries.map(([key, amount]) => {
                  const label = (row.key === "gold" ? GOLD_SOURCE_LABELS[key] : undefined) ?? OTHER_SOURCE_LABELS[key];
                  return (
                    <div key={key} className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-2)]">
                      <dt className="text-[var(--ui-text-muted)]">{label ?? ""}</dt>
                      <dd className="font-semibold text-[var(--ui-text)]">{money(amount)}</dd>
                    </div>
                  );
                })}
              </dl>
              {bySource && "mf_folios" in bySource ? (
                <p className="mt-[var(--space-2)] text-xs text-[var(--ui-text-muted)]">
                  {allocationGreCopy.source.mfCountedOnce}
                </p>
              ) : null}
              {bySource && "gold_inside_other_funds" in bySource ? (
                <div
                  role="note"
                  className="mt-[var(--space-2)] flex items-start gap-[var(--space-2)] rounded-[var(--radius-md)] bg-[var(--info-bg)] p-[var(--space-3)] text-xs text-[var(--info-text)]"
                >
                  <Info aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{allocationGreCopy.source.lookThroughApproximate}</span>
                </div>
              ) : null}
            </TabsContent>
            <TabsContent value="holding">
              {holdingContent}
            </TabsContent>
          </Tabs>
        ) : (
          holdingContent
        )}
      </DialogContent>
    </Dialog>
  );
}
