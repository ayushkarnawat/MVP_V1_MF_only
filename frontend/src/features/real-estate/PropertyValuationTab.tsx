import { LineAreaChart } from "../../components/ui/charts/line-area-chart";
import { formatCompactRupees, formatDate, formatPercent, formatRupees } from "../../lib/format";
import { SourceBadge } from "../assets-shared/SourceBadge";
import type { ValuationSource } from "../assets-shared/SourceBadge.props";
import { realEstateCopy } from "./realEstateCopy";
import type { PropertyValuationTabProps } from "./PropertyValuationTab.props";
import { realEstateValuationCopy as copy } from "./realEstateValuationCopy";

export function PropertyValuationTab({ data, estimate, onUpdateValue }: PropertyValuationTabProps) {
  const { property, valuations } = data;
  const newestFirst = [...valuations].sort((a, b) => b.as_of.localeCompare(a.as_of));
  const oldestFirst = [...valuations].sort((a, b) => a.as_of.localeCompare(b.as_of));
  const lastReport = newestFirst.find((v) => v.source === "valuation_report") ?? null;

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button
          type="button"
          onClick={onUpdateValue}
          className="inline-flex items-center justify-center rounded-[var(--radius-md)] bg-[var(--pos)] px-4 py-2 font-heading text-sm font-semibold text-[var(--ui-on-green)] shadow-[var(--shadow-sm)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        >
          {copy.tab.updateValue}
        </button>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div
          data-testid="re-valuation-current-value"
          className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)] sm:col-span-2"
        >
          <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
            {copy.tab.currentValue}
          </div>
          <div className="mt-1 font-heading text-2xl font-bold text-[var(--ui-text)]">
            {formatCompactRupees(property.current_value)}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-1.5 font-body text-xs text-[var(--ui-text-muted)]">
            <SourceBadge source={property.source_label as ValuationSource} />
            <span aria-hidden="true">·</span>
            <span>{formatDate(property.as_of)}</span>
          </div>
        </div>

        <div
          data-testid="re-valuation-net-value"
          className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]"
        >
          <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
            {copy.tab.netValue}
          </div>
          <div className="mt-1 font-heading text-xl font-semibold text-[var(--pos-text)]">
            {formatCompactRupees(property.net_value)}
          </div>
          <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
            {copy.tab.afterLoan.replace("{amount}", formatCompactRupees(property.loans))}
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
          <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
            {copy.tab.invested}
          </div>
          <div className="mt-1 font-heading text-xl font-semibold text-[var(--ui-text)]">
            {formatCompactRupees(property.invested)}
          </div>
          <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
            {copy.tab.investedSub}
          </div>
        </div>

        {estimate !== null && (
          <div
            data-testid="re-valuation-index-estimate"
            className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]"
          >
            <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
              {copy.tab.indexEstimate}
            </div>
            <div className="mt-1 font-heading text-xl font-semibold text-[var(--ui-text)]">
              {formatCompactRupees(estimate.value)}
            </div>
            <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
              {estimate.source_label}
            </div>
          </div>
        )}

        <div className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
          <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
            {copy.tab.appreciation}
          </div>
          <div className="mt-1 font-heading text-xl font-semibold text-[var(--pos-text)]">
            {formatPercent(property.appreciation_pct)}
          </div>
          <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
            {copy.tab.investedSub}
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
          <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
            {copy.tab.lastValuationReport}
          </div>
          <div className="mt-1 font-heading text-xl font-semibold text-[var(--ui-text)]">
            {lastReport ? formatCompactRupees(lastReport.value) : "—"}
          </div>
          <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
            {lastReport ? formatDate(lastReport.as_of) : copy.tab.noReport}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)] lg:col-span-7">
          <div className="flex flex-wrap items-baseline gap-2">
            <h3 className="font-heading text-base font-semibold text-[var(--ui-text)]">
              {copy.tab.historyTitle}
            </h3>
            <span className="font-body text-xs text-[var(--ui-text-muted)]">
              {copy.tab.historyHint}
            </span>
          </div>
          <div className="mt-3 overflow-x-auto">
            <table aria-label={copy.tab.historyTitle} className="w-full border-collapse text-left font-body text-sm">
              <thead>
                <tr className="border-b border-[var(--ui-divider)] text-[11px] uppercase tracking-wider text-[var(--ui-text-muted)]">
                  <th scope="col" className="py-2 pr-3 font-medium">
                    {copy.tab.historyColumns[0]}
                  </th>
                  <th scope="col" className="py-2 px-3 text-right font-medium">
                    {copy.tab.historyColumns[1]}
                  </th>
                  <th scope="col" className="py-2 pl-3 font-medium">
                    {copy.tab.historyColumns[2]}
                  </th>
                </tr>
              </thead>
              <tbody>
                {newestFirst.map((row, idx) => (
                  <tr
                    key={`${row.as_of}-${row.source}-${row.value}`}
                    className="border-b border-[var(--ui-divider)] last:border-b-0"
                  >
                    <td className="py-2.5 pr-3 text-[var(--ui-text)]">{formatDate(row.as_of)}</td>
                    <td
                      className={
                        "py-2.5 px-3 text-right text-[var(--ui-text)] " +
                        (idx === 0 ? "font-bold" : "font-normal")
                      }
                    >
                      {formatRupees(row.value)}
                    </td>
                    <td className="py-2.5 pl-3">
                      <SourceBadge source={row.source as ValuationSource} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)] lg:col-span-5">
          <h3 className="font-heading text-base font-semibold text-[var(--ui-text)]">
            {copy.tab.chartTitle}
          </h3>
          <div className="mt-2">
            <LineAreaChart
              series={[
                {
                  key: "value",
                  name: copy.tab.chartTitle,
                  color: "var(--pos)",
                  values: oldestFirst.map((v) => Number(v.value)),
                  area: false,
                },
              ]}
              dates={oldestFirst.map((v) => v.as_of)}
              labels={(i) => formatDate(oldestFirst[i]?.as_of)}
              tooltipLabel={(i) => formatDate(oldestFirst[i]?.as_of)}
              formatValue={(n) => formatCompactRupees(String(n))}
              ariaLabel={copy.tab.chartTitle}
              height={180}
            />
          </div>
          <div className="mt-2 font-body text-xs text-[var(--ui-text-muted)]">
            {copy.tab.chartHint}
          </div>
        </section>
      </div>

      <p className="font-body text-xs text-[var(--ui-text-muted)]">{realEstateCopy.disclaimer}</p>
    </div>
  );
}
