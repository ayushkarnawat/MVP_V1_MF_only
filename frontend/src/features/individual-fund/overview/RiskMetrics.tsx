import { useState } from "react";
import { Modal } from "@/components/Modal";
import { CLICK_ROW } from "@/lib/clickable";
import { toPercentString } from "@/lib/decimal";
import { formatDate, formatPercent } from "@/lib/format";
import { fundPageApi } from "../api";
import { SectionState } from "../components/SectionState";
import {
  BETA_DASH_NOTE,
  DEBT_RISK_COPY,
  RISK_LIFE_WINDOW_NOTE,
  RISK_ROWS,
  riskFreeRateLine,
  riskUnavailableText,
  type RiskKey,
  type RiskRowInfo,
} from "../fundCopy";
import {
  formatRiskValue,
  riskBarPercent,
  toneChipClass,
} from "../fundFormat";
import type { RiskMetric, RiskWireResponse } from "../types";
import { useFundSection } from "../useFundSection";

export interface RiskMetricsProps {
  schemeId: string;
}

type DebtRiskKey = RiskKey | "modified_duration";
type DebtRiskMetric = RiskMetric & { hidden_reason?: string | null };
type DebtRiskWireData = RiskWireResponse & {
  debt_type?: string | null;
  modified_duration?: DebtRiskMetric;
  beta: DebtRiskMetric;
  sharpe: DebtRiskMetric;
};

interface DisplayRiskRow {
  key: DebtRiskKey;
  label: string;
  metric: DebtRiskMetric;
  modalInfo: RiskRowInfo | null;
}

export function RiskMetrics({ schemeId }: RiskMetricsProps) {
  const risk = useFundSection<RiskWireResponse>(
    (signal) => fundPageApi.risk(schemeId, signal),
    [schemeId]
  );
  const [open, setOpen] = useState<RiskRowInfo | null>(null);

  const handleKeyDown = (e: React.KeyboardEvent, row: RiskRowInfo) => {
    if (e.key === "Enter") {
      setOpen(row);
    } else if (e.key === " ") {
      e.preventDefault();
      setOpen(row);
    }
  };

  const debtData = risk.data as DebtRiskWireData | null;
  const isDebt = Boolean(
    debtData &&
      (debtData.modified_duration !== undefined ||
        debtData.risk_free_label !== undefined)
  );
  const riskBandsSubtitle = !isDebt
    ? null
    : debtData?.debt_type === "overnight_liquid" ||
        debtData?.debt_type === "money_market"
      ? DEBT_RISK_COPY.liquidBands
      : debtData?.debt_type === "medium_long"
        ? DEBT_RISK_COPY.mediumLongBands
        : null;

  const displayRows: DisplayRiskRow[] = debtData
    ? isDebt
      ? [
          {
            key: "volatility",
            label: DEBT_RISK_COPY.volatility,
            metric: debtData.volatility,
            modalInfo: RISK_ROWS[0],
          },
          {
            key: "max_drawdown",
            label: DEBT_RISK_COPY.maxDrawdown,
            metric: debtData.max_drawdown,
            modalInfo: RISK_ROWS[1],
          },
          {
            key: "sharpe",
            label: DEBT_RISK_COPY.sharpe,
            metric: debtData.sharpe,
            modalInfo: RISK_ROWS[2],
          },
          ...(debtData.modified_duration !== undefined
            ? [
                {
                  key: "modified_duration" as const,
                  label: DEBT_RISK_COPY.modifiedDuration,
                  metric: debtData.modified_duration,
                  modalInfo: null,
                },
              ]
            : debtData.beta.value !== null || debtData.beta_reason !== "no_benchmark"
              ? [
                  {
                    key: "beta" as const,
                    label: RISK_ROWS[3].label,
                    metric: debtData.beta,
                    modalInfo: RISK_ROWS[3],
                  },
                ]
              : []),
        ]
      : RISK_ROWS.filter((row) => {
          if (
            row.key === "beta" &&
            debtData.beta.value === null &&
            debtData.beta_reason === "no_benchmark"
          ) {
            return false;
          }
          return true;
        }).map((row) => ({
          key: row.key,
          label: row.label,
          metric: debtData[row.key],
          modalInfo: row,
        }))
    : [];

  return (
    <section
      aria-labelledby="risk-title"
      className="rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4"
    >
      <div className="flex items-center justify-between pb-3">
        {isDebt ? (
          <div>
            <h3
              id="risk-title"
              className="text-base font-semibold text-[var(--ui-text)]"
            >
              {DEBT_RISK_COPY.title}
            </h3>
            {riskBandsSubtitle ? (
              <p
                data-testid="risk-bands-subtitle"
                className="text-xs text-[var(--ui-text-muted)]"
              >
                {riskBandsSubtitle}
              </p>
            ) : null}
          </div>
        ) : (
          <h3
            id="risk-title"
            className="text-base font-semibold text-[var(--ui-text)]"
          >
            Risk Metrics{" "}
            <span className="text-xs font-normal text-[var(--ui-text-muted)]">
              {risk.data?.life_window ? "(since launch)" : "(3Y)"}
            </span>
          </h3>
        )}
      </div>

      {risk.status === "unavailable" ? (
        <p
          data-testid="risk-unavailable"
          className="py-2 text-sm text-[var(--ui-text-muted)]"
        >
          {riskUnavailableText(risk.reason)}
        </p>
      ) : (
        <SectionState
          status={risk.status}
          label="risk metrics"
          reason={risk.reason}
          onRetry={risk.retry}
        >
          {debtData ? (
            <div className="space-y-3">
              <div className="divide-y divide-[var(--ui-divider)]">
                {displayRows.map((row) => {
                  const metric = row.metric;
                  const formatKey: RiskKey =
                    row.key === "modified_duration" ? "beta" : row.key;
                  const isHidden =
                    metric.hidden_reason === "not_meaningful_for_type";

                  if (isHidden) {
                    return (
                      <div
                        key={row.key}
                        data-testid={`risk-row-${row.key}`}
                        className="grid grid-cols-[minmax(0,1.3fr)_56px_minmax(60px,1fr)_84px] items-center gap-2 py-2 text-sm"
                      >
                        <span className="truncate text-[var(--ui-text-muted)]">
                          {row.label}
                        </span>
                        <span
                          data-testid="debt-risk-hidden-reason"
                          className="col-span-3 text-right text-xs text-[var(--ui-text-muted)]"
                        >
                          {DEBT_RISK_COPY.hiddenSharpe}
                        </span>
                      </div>
                    );
                  }

                  const modalInfo = row.modalInfo;
                  const interactiveProps = modalInfo
                    ? {
                        role: "button" as const,
                        tabIndex: 0,
                        "aria-haspopup": "dialog" as const,
                        onClick: () => setOpen(modalInfo),
                        onKeyDown: (e: React.KeyboardEvent) =>
                          handleKeyDown(e, modalInfo),
                      }
                    : {};

                  return (
                    <div
                      key={row.key}
                      data-testid={`risk-row-${row.key}`}
                      {...interactiveProps}
                      className={`grid grid-cols-[minmax(0,1.3fr)_56px_minmax(60px,1fr)_84px] items-center gap-2 py-2 text-sm ${
                        modalInfo ? CLICK_ROW : ""
                      }`}
                    >
                      <span className="truncate text-[var(--ui-text-muted)]">
                        {row.label}
                      </span>
                      <b
                        data-testid={`risk-${row.key}-value`}
                        title={
                          row.key === "beta" && metric.value === null
                            ? BETA_DASH_NOTE
                            : undefined
                        }
                        className="text-right font-semibold text-[var(--ui-text)]"
                      >
                        {formatRiskValue(formatKey, metric.value)}
                      </b>
                      <div aria-hidden="true" className="flex items-center">
                        <div className="h-[7px] w-full overflow-hidden rounded-full bg-[var(--ui-divider)]">
                          <i
                            data-testid={`risk-${row.key}-bar`}
                            className="block h-full rounded-full bg-[var(--c4)]"
                            style={{
                              width: `${riskBarPercent(formatKey, metric.value)}%`,
                            }}
                          />
                        </div>
                      </div>
                      <div className="flex justify-end">
                        {metric.band !== null ? (
                          <span
                            data-testid={`risk-${row.key}-chip`}
                            data-tone={metric.tone ?? "neu"}
                            className={toneChipClass(metric.tone)}
                          >
                            {metric.band}
                          </span>
                        ) : (
                          <span aria-hidden="true" />
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              <p
                data-testid="risk-footnote"
                className="text-xs text-[var(--ui-text-muted)]"
              >
                {debtData.risk_free_label
                  ? riskFreeRateLine(debtData.risk_free_label)
                  : `${formatDate(debtData.window_start)} to ${formatDate(debtData.window_end)}, ${debtData.points} daily points. Risk-free rate ${formatPercent(toPercentString(debtData.risk_free_rate), { digits: 1 })}.`}
              </p>

              {debtData.life_window ? (
                <p
                  data-testid="risk-life-note"
                  className="text-xs text-[var(--ui-text-muted)]"
                >
                  {RISK_LIFE_WINDOW_NOTE}
                </p>
              ) : null}

              {open ? (
                <Modal
                  isOpen
                  onClose={() => setOpen(null)}
                  title={open.label}
                >
                  <p
                    data-testid="risk-definition"
                    className="mb-4 text-sm text-[var(--ui-text-muted)]"
                  >
                    {open.definition}
                  </p>
                  <dl className="divide-y divide-[var(--ui-divider)]">
                    <div className="flex justify-between gap-3 py-2 text-sm">
                      <dt className="text-[var(--ui-text-muted)]">Value</dt>
                      <dd className="font-semibold text-[var(--ui-text)]">
                        {formatRiskValue(open.key, debtData[open.key].value)}
                      </dd>
                    </div>
                    {debtData[open.key].band !== null ? (
                      <div className="flex justify-between gap-3 py-2 text-sm">
                        <dt className="text-[var(--ui-text-muted)]">Band</dt>
                        <dd className="font-semibold text-[var(--ui-text)]">
                          {debtData[open.key].band}
                        </dd>
                      </div>
                    ) : null}
                    <div className="flex justify-between gap-3 py-2 text-sm">
                      <dt className="text-[var(--ui-text-muted)]">Window</dt>
                      <dd className="font-semibold text-[var(--ui-text)]">
                        {`${formatDate(debtData.window_start)} to ${formatDate(debtData.window_end)}`}
                      </dd>
                    </div>
                    <div className="flex justify-between gap-3 py-2 text-sm">
                      <dt className="text-[var(--ui-text-muted)]">Daily points</dt>
                      <dd className="font-semibold text-[var(--ui-text)]">
                        {String(debtData.points)}
                      </dd>
                    </div>
                  </dl>
                </Modal>
              ) : null}
            </div>
          ) : null}
        </SectionState>
      )}
    </section>
  );
}
