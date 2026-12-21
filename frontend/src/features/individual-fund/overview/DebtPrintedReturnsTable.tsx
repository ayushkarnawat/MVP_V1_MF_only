import { Info } from "lucide-react";
import { formatPercent } from "@/lib/format";
import {
  DEBT_DETAIL_LABELS,
  DEBT_PEER_COPY,
  debtBenchmarkNote,
  debtPrintedAsOf,
} from "../fundCopy";
import { formatDate } from "../fundFormat";
import type {
  CategoryReturnsResponse,
  InceptionColumn,
  InceptionReturnsResponse,
} from "../types";

export interface DebtPrintedReturnsTableProps {
  returnsData: InceptionReturnsResponse | null;
  categoryReturnsData: CategoryReturnsResponse | null;
  benchmarkName?: string | null;
  printedAsOf?: string | null;
}

function formatCell(value: string | null | undefined): string {
  if (value == null) return DEBT_DETAIL_LABELS.missing;
  return formatPercent(value, { digits: 1 });
}

export function DebtPrintedReturnsTable({
  returnsData,
  categoryReturnsData,
  benchmarkName,
  printedAsOf,
}: DebtPrintedReturnsTableProps) {
  const columns = DEBT_PEER_COPY.printedColumns as readonly InceptionColumn[];
  const resolvedBenchmark =
    benchmarkName ??
    returnsData?.declared_benchmark_name ??
    returnsData?.benchmark_label ??
    null;
  const resolvedAsOf = printedAsOf ?? returnsData?.printed_as_of ?? null;
  const hasBenchmarkRow = Boolean(resolvedBenchmark && returnsData?.rows.benchmark);

  return (
    <div className="space-y-2">
      {resolvedBenchmark ? (
        <div className="flex items-start gap-2.5 rounded-xl border border-[var(--info-border)] bg-[var(--info-bg)] px-3.5 py-3 text-xs text-[var(--ui-text)]">
          <Info
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-[var(--info-text)]"
          />
          <span>{debtBenchmarkNote(resolvedBenchmark)}</span>
        </div>
      ) : null}

      <div className="overflow-x-auto">
        <table
          data-testid="debt-printed-returns"
          className="w-full border-collapse text-[13px]"
        >
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-left text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--ui-text-muted)]">
              <th scope="col" className="px-2.5 py-2 font-semibold" />
              {columns.map((col) => (
                <th
                  key={col}
                  scope="col"
                  className="whitespace-nowrap px-2.5 py-2 text-right font-semibold"
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--ui-divider)]">
            <tr>
              <th
                scope="row"
                className="px-2.5 py-2.5 text-left font-medium text-[var(--ui-text)]"
              >
                {DEBT_PEER_COPY.fundRow}
              </th>
              {columns.map((col) => (
                <td
                  key={col}
                  className="whitespace-nowrap px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]"
                >
                  {formatCell(returnsData?.rows.fund[col])}
                </td>
              ))}
            </tr>
            <tr>
              <th
                scope="row"
                className="px-2.5 py-2.5 text-left font-medium text-[var(--ui-text)]"
              >
                {DEBT_PEER_COPY.peerRow}
              </th>
              {columns.map((col) => (
                <td
                  key={col}
                  className="whitespace-nowrap px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]"
                >
                  {formatCell(categoryReturnsData?.category[col])}
                </td>
              ))}
            </tr>
            {hasBenchmarkRow ? (
              <tr>
                <th
                  scope="row"
                  className="px-2.5 py-2.5 text-left font-medium text-[var(--ui-text)]"
                >
                  <span>{resolvedBenchmark}</span>
                  {resolvedAsOf ? (
                    <span className="ml-1.5 text-[11.5px] font-normal text-[var(--ui-text-muted)]">
                      {debtPrintedAsOf(formatDate(resolvedAsOf))}
                    </span>
                  ) : null}
                </th>
                {columns.map((col) => (
                  <td
                    key={col}
                    className="whitespace-nowrap px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]"
                  >
                    {formatCell(returnsData?.rows.benchmark?.[col])}
                  </td>
                ))}
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </div>
  );
}
