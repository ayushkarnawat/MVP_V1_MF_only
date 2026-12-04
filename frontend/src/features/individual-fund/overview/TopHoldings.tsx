import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { CLICK_ROW } from "@/lib/clickable";
import { formatDataDate } from "@/lib/dataDates";
import { formatDate, formatPercent } from "@/lib/format";
import { SectionState } from "../components/SectionState";
import {
  ageTagText,
  DEBT_CARD_TITLES,
  DEBT_DETAIL_LABELS,
  DEBT_INSTRUMENT_KIND_LABELS,
  DEBT_HOLDING_HEADERS,
  DEBT_REASON_COPY,
  debtHoldingsCountText,
  stockCountText,
} from "../fundCopy";
import type { CompositionResponse, DebtBondRowOut, TopHolding } from "../types";
import type { FundSection } from "../useFundSection";
import { AllHoldingsDialog } from "./AllHoldingsDialog";
import { StockDialog } from "./holdingDialogs";

export interface TopHoldingsProps {
  schemeId: string;
  composition: FundSection<CompositionResponse>;
}

function ratingChip(row: DebtBondRowOut): { label: string; className: string } {
  const base =
    "inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold";
  if (row.rating_bucket === "sovereign" || row.rating === "SOV") {
    return {
      label: row.rating ?? DEBT_DETAIL_LABELS.sovereign,
      className: `${base} bg-[var(--info-bg)] text-[var(--info-text)]`,
    };
  }
  if (row.rating_bucket === "aa") {
    return {
      label: row.rating ?? DEBT_DETAIL_LABELS.aa,
      className: `${base} bg-[var(--warn-bg)] text-[var(--warn-text)]`,
    };
  }
  if (row.rating == null || row.rating_bucket === "unrated") {
    return {
      label: DEBT_DETAIL_LABELS.unrated,
      className: `${base} border border-[var(--ui-divider)] bg-[var(--ui-card)] text-[var(--ui-text-muted)]`,
    };
  }
  return {
    label: row.rating,
    className: `${base} bg-[var(--pos-bg)] text-[var(--pos-text)]`,
  };
}

export function TopHoldings({ schemeId, composition }: TopHoldingsProps) {
  const [stock, setStock] = useState<TopHolding | null>(null);
  const [allOpen, setAllOpen] = useState(false);

  const { data } = composition;
  const isDebt = data?.kind === "debt";

  const handleKeyDown = (e: React.KeyboardEvent, item: TopHolding) => {
    if (e.key === "Enter") {
      setStock(item);
    } else if (e.key === " ") {
      e.preventDefault();
      setStock(item);
    }
  };

  const col1 = data ? data.top10.slice(0, 5) : [];
  const col2 = data ? data.top10.slice(5, 10) : [];

  return (
    <section
      aria-labelledby="top-title"
      className="rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4"
    >
      <div className="flex items-center justify-between pb-3">
        <h3
          id="top-title"
          className="text-base font-semibold text-[var(--ui-text)]"
        >
          {isDebt ? (
            DEBT_CARD_TITLES.holdings
          ) : (
            <>
              Top 10 Holdings
              {data ? (
                <>
                  {" "}
                  <span className="text-xs font-normal text-[var(--ui-text-muted)]">
                    {`(${stockCountText(data.stock_count)})`}
                  </span>
                </>
              ) : null}
            </>
          )}
        </h3>
        {data && (!isDebt || data.stock_count > 0) ? (
          <button
            type="button"
            onClick={() => setAllOpen(true)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--c4)] hover:underline"
          >
            {isDebt ? (
              debtHoldingsCountText(data.stock_count)
            ) : (
              <>
                View all holdings
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </>
            )}
          </button>
        ) : null}
      </div>

      <SectionState
        status={composition.status}
        label="holdings"
        reason={composition.reason}
        onRetry={composition.retry}
      >
        {data ? (
          isDebt ? (
            (data.bond_top10 ?? []).length === 0 ? (
              <p
                data-testid="top-empty"
                className="py-2 text-sm text-[var(--ui-text-muted)]"
              >
                {data.state_notes?.find(
                  (n) => n.card === "holdings" || n.card === "composition"
                )?.sentence ?? DEBT_REASON_COPY.no_file_for_type}
              </p>
            ) : (
              <div className="space-y-3">
                <div className="overflow-x-auto">
                  <table
                    data-testid="debt-fund-bond-table"
                    className="w-full text-sm"
                  >
                    <thead>
                      <tr className="border-b border-[var(--ui-divider)] text-left text-xs font-medium text-[var(--ui-text-muted)]">
                        {DEBT_HOLDING_HEADERS.map((header, index) => (
                          <th
                            key={header}
                            scope="col"
                            className={`py-2 font-medium ${
                              index === 3 || index === 5 ? "text-right" : ""
                            }`}
                          >
                            {header}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--ui-divider)]">
                      {(data.bond_top10 ?? []).map((row, rowIndex) => {
                        const chip = ratingChip(row);
                        const kindLabel = row.instrument_kind
                          ? DEBT_INSTRUMENT_KIND_LABELS[row.instrument_kind] ??
                            row.instrument_kind
                          : DEBT_DETAIL_LABELS.missing;
                        return (
                          <tr key={`${rowIndex}:${row.instrument_name}:${row.maturity_date ?? ""}`}>
                            <td className="py-2 pr-3 font-semibold text-[var(--ui-text)]">
                              {row.instrument_name}
                            </td>
                            <td className="py-2 pr-3">
                              <span className={chip.className}>
                                {chip.label}
                              </span>
                            </td>
                            <td className="py-2 pr-3 text-[var(--ui-text-muted)]">
                              {kindLabel}
                            </td>
                            <td className="py-2 pr-3 text-right tabular-nums text-[var(--ui-text)]">
                              {row.ytm != null
                                ? formatPercent(row.ytm, { digits: 2 })
                                : DEBT_DETAIL_LABELS.missing}
                            </td>
                            <td className="py-2 pr-3 text-[var(--ui-text)]">
                              {row.maturity_date != null
                                ? formatDate(row.maturity_date)
                                : DEBT_DETAIL_LABELS.missing}
                            </td>
                            <td className="py-2 text-right font-semibold tabular-nums text-[var(--ui-text)]">
                              {formatPercent(row.percentage, { digits: 1 })}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                <div className="border-t border-[var(--ui-divider)] pt-3 space-y-1">
                  <p
                    data-testid="top-asof"
                    className="text-xs text-[var(--ui-text-muted)]"
                  >
                    {`${formatDataDate("holdings", data.holdings_as_of)}.`}
                  </p>
                  {ageTagText(data.age_tag) ? (
                    <p
                      data-testid="top-age-note"
                      className="text-xs text-[var(--warn-text)]"
                    >
                      {ageTagText(data.age_tag)}
                    </p>
                  ) : null}
                </div>
              </div>
            )
          ) : data.top10.length === 0 ? (
            <p
              data-testid="top-empty"
              className="py-2 text-sm text-[var(--ui-text-muted)]"
            >
              No stock holdings in this fund's disclosure.
            </p>
          ) : (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-4">
                <ol data-testid="top-col-1" className="divide-y divide-[var(--ui-divider)]">
                  {col1.map((item, index) => {
                    const rank = index + 1;
                    return (
                      <li key={item.name}>
                        <div
                          role="button"
                          tabIndex={0}
                          aria-haspopup="dialog"
                          data-testid={`top-row-${rank}`}
                          onClick={() => setStock(item)}
                          onKeyDown={(e) => handleKeyDown(e, item)}
                          className={`flex items-center justify-between py-2 text-sm ${CLICK_ROW}`}
                        >
                          <div className="flex items-start gap-2 min-w-0">
                            <span className="text-xs font-normal text-[var(--ui-text-muted)] w-4 shrink-0">
                              {rank}
                            </span>
                            <div className="min-w-0">
                              <div className="truncate font-medium text-[var(--ui-text)]">
                                {item.name}
                              </div>
                              <div className="truncate text-xs text-[var(--ui-text-muted)]">
                                {item.sector || "—"}
                              </div>
                            </div>
                          </div>
                          <b className="ml-2 shrink-0 font-semibold text-[var(--ui-text)]">
                            {formatPercent(item.weight, { digits: 1 })}
                          </b>
                        </div>
                      </li>
                    );
                  })}
                </ol>
                <ol data-testid="top-col-2" className="divide-y divide-[var(--ui-divider)]">
                  {col2.map((item, index) => {
                    const rank = index + 6;
                    return (
                      <li key={item.name}>
                        <div
                          role="button"
                          tabIndex={0}
                          aria-haspopup="dialog"
                          data-testid={`top-row-${rank}`}
                          onClick={() => setStock(item)}
                          onKeyDown={(e) => handleKeyDown(e, item)}
                          className={`flex items-center justify-between py-2 text-sm ${CLICK_ROW}`}
                        >
                          <div className="flex items-start gap-2 min-w-0">
                            <span className="text-xs font-normal text-[var(--ui-text-muted)] w-4 shrink-0">
                              {rank}
                            </span>
                            <div className="min-w-0">
                              <div className="truncate font-medium text-[var(--ui-text)]">
                                {item.name}
                              </div>
                              <div className="truncate text-xs text-[var(--ui-text-muted)]">
                                {item.sector || "—"}
                              </div>
                            </div>
                          </div>
                          <b className="ml-2 shrink-0 font-semibold text-[var(--ui-text)]">
                            {formatPercent(item.weight, { digits: 1 })}
                          </b>
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </div>

              <div className="border-t border-[var(--ui-divider)] pt-3 space-y-1">
                <p
                  data-testid="top-asof"
                  className="text-xs text-[var(--ui-text-muted)]"
                >
                  {`${formatDataDate("holdings", data.holdings_as_of)}.`}
                </p>
                {ageTagText(data.age_tag) ? (
                  <p
                    data-testid="top-age-note"
                    className="text-xs text-[var(--warn-text)]"
                  >
                    {ageTagText(data.age_tag)}
                  </p>
                ) : null}
              </div>
            </div>
          )
        ) : null}
      </SectionState>

      <StockDialog holding={stock} onClose={() => setStock(null)} />
      <AllHoldingsDialog
        schemeId={schemeId}
        isOpen={allOpen}
        onClose={() => setAllOpen(false)}
      />
    </section>
  );
}
