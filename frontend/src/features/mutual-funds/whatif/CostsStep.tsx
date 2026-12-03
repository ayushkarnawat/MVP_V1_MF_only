import { compareDecimalStrings } from "../../../lib/decimal";
import { formatRupees } from "../../../lib/format";
import { ExitLoadPrompt } from "./ExitLoadPrompt";
import { WHAT_IF_COPY } from "./whatIfCopy";
import { canAdvance } from "./whatIfLogic";
import type { CostKey, CostLines, WhatIfStepProps } from "./whatIfTypes";

function formatDeduction(value: string | null | undefined): string {
  if (value == null) return "—";
  if (compareDecimalStrings(value, "0") > 0) {
    return `−${formatRupees(value)}`;
  }
  return formatRupees(value);
}

interface CostRowSpec {
  key: CostKey;
  label: string;
  rule: string;
  amount: string;
}

function buildCostRows(costs: CostLines): CostRowSpec[] {
  const rows: CostRowSpec[] = [
    {
      key: "sale_value",
      label: WHAT_IF_COPY.saleValue,
      rule: costs.rules.sale_value ?? "",
      amount: formatRupees(costs.sale_value),
    },
    {
      key: "exit_load",
      label: WHAT_IF_COPY.exitLoad,
      rule: costs.rules.exit_load ?? "",
      amount: formatDeduction(costs.exit_load),
    },
    {
      key: "stt",
      label: WHAT_IF_COPY.stt,
      rule: costs.rules.stt ?? "",
      amount: formatDeduction(costs.stt),
    },
    {
      key: "long_tax",
      label: WHAT_IF_COPY.longTax,
      rule: costs.rules.long_tax ?? "",
      amount: formatDeduction(costs.long_tax),
    },
    {
      key: "short_tax",
      label: WHAT_IF_COPY.shortTax,
      rule: costs.rules.short_tax ?? "",
      amount: formatDeduction(costs.short_tax),
    },
  ];

  if (costs.slab_tax != null && compareDecimalStrings(costs.slab_tax, "0") > 0) {
    rows.push({
      key: "slab_tax",
      label: "Slab tax",
      rule: costs.rules.slab_tax ?? "",
      amount: formatDeduction(costs.slab_tax),
    });
  }

  if (costs.surcharge != null && compareDecimalStrings(costs.surcharge, "0") > 0) {
    rows.push({
      key: "surcharge",
      label: "Surcharge",
      rule: costs.rules.surcharge ?? "",
      amount: formatDeduction(costs.surcharge),
    });
  }

  rows.push(
    {
      key: "cess",
      label: WHAT_IF_COPY.cess,
      rule: costs.rules.cess ?? "",
      amount: formatDeduction(costs.cess),
    },
    {
      key: "stamp_duty",
      label: WHAT_IF_COPY.stampDuty,
      rule: costs.rules.stamp_duty ?? "",
      amount: formatDeduction(costs.stamp_duty),
    }
  );

  return rows;
}

export function CostsStep({
  draft,
  response,
  onDraftChange,
  onNext,
  onBack,
}: WhatIfStepProps) {
  const needsExitLoad =
    response.needs_input.some(n => n.kind === "exit_load") ||
    response.withheld?.reason === "exit_load_unknown";
  const isSlabMissing = response.withheld?.reason === "slab_missing";
  const canNext = canAdvance("costs", draft, response);
  const costs = response.costs;
  const settings = response.settings_used;
  const ratesLine = WHAT_IF_COPY.rates(settings.rates_as_on);

  const saleText =
    costs?.sale_value != null ? formatRupees(costs.sale_value).replace(/^₹/, "") : "—";

  const handleExemptionChange = (val: string) => {
    onDraftChange({
      ...draft,
      overrides: {
        ...draft.overrides,
        exemption_used: val.trim() === "" ? null : val,
      },
    });
  };

  return (
    <div data-testid="mf-wi-step-costs-body">
      {needsExitLoad ? (
        <ExitLoadPrompt
          needsInput={response.needs_input}
          costs={costs}
          draft={draft}
          onDraftChange={onDraftChange}
        />
      ) : (
        <div className="wi-costs-grid">
          <div className="wi-cd" style={{ padding: "8px 20px" }}>
            <h3 className="wi-h3" style={{ padding: "12px 0 6px" }}>
              {WHAT_IF_COPY.costsTitle.replace("{sale}", saleText)}
            </h3>

            <div className="wi-table-wrap">
              <table className="wi-table">
                <tbody>
                  {isSlabMissing ? (
                    <>
                      {costs && (
                        <>
                          <tr data-testid="mf-wi-cost-row">
                            <td>{WHAT_IF_COPY.saleValue}</td>
                            <td className="wi-xs wi-mu">{costs.rules.sale_value ?? ""}</td>
                            <td className="r wi-num wi-b6">{formatRupees(costs.sale_value)}</td>
                          </tr>
                          <tr data-testid="mf-wi-cost-row">
                            <td>{WHAT_IF_COPY.exitLoad}</td>
                            <td className="wi-xs wi-mu">{costs.rules.exit_load ?? ""}</td>
                            <td className="r wi-num">{formatDeduction(costs.exit_load)}</td>
                          </tr>
                          <tr data-testid="mf-wi-cost-row">
                            <td>{WHAT_IF_COPY.stt}</td>
                            <td className="wi-xs wi-mu">{costs.rules.stt ?? ""}</td>
                            <td className="r wi-num">{formatDeduction(costs.stt)}</td>
                          </tr>
                        </>
                      )}
                      <tr data-testid="mf-wi-withheld">
                        <td className="wi-wrn wi-b6">{response.withheld?.text ?? WHAT_IF_COPY.addSlab}</td>
                        <td className="wi-xs wi-mu" colSpan={2}>
                          {WHAT_IF_COPY.slabMissing}
                        </td>
                      </tr>
                    </>
                  ) : (
                    costs && (
                      <>
                        {buildCostRows(costs).map(row => (
                          <tr key={row.key} data-testid="mf-wi-cost-row">
                            <td>{row.label}</td>
                            <td className="wi-xs wi-mu">{row.rule}</td>
                            <td className={`r wi-num ${row.key === "sale_value" ? "wi-b6" : ""}`.trim()}>
                              {row.amount}
                            </td>
                          </tr>
                        ))}

                        {costs.reinvestable != null && (
                          <tr data-testid="mf-wi-cost-row">
                            <td className="wi-b6">{WHAT_IF_COPY.reinvestable}</td>
                            <td className="wi-xs wi-mu">
                              {WHAT_IF_COPY.costs
                                .replace(
                                  "{amount}",
                                  formatRupees(costs.total_costs).replace(/^₹/, "")
                                )
                                .replace("{pct}", costs.total_costs_pct ?? "0")}
                            </td>
                            <td
                              data-testid="mf-wi-cost-total"
                              className="r wi-num wi-b6"
                              style={{ fontSize: 16 }}
                            >
                              {formatRupees(costs.reinvestable)}
                            </td>
                          </tr>
                        )}
                      </>
                    )
                  )}
                </tbody>
              </table>
            </div>

            {response.surcharge_notice && (
              <div data-testid="mf-wi-surcharge-notice" className="wi-xs wi-mu" style={{ padding: "8px 0" }}>
                {response.surcharge_notice}
              </div>
            )}
          </div>

          <div className="wi-cd wi-g" style={{ gap: 12 }}>
            <h3 className="wi-h3">{WHAT_IF_COPY.settingsTitle}</h3>

            <div>
              <label htmlFor="wi-exemption-used" className="wi-lbl">
                {WHAT_IF_COPY.exemptionUsed}
              </label>
              <div className="wi-inp">
                <span aria-hidden="true">₹</span>
                <input
                  id="wi-exemption-used"
                  data-testid="mf-wi-exemption-used"
                  type="text"
                  inputMode="decimal"
                  value={
                    draft.overrides.exemption_used ??
                    (settings.exemption_source === "unknown" ? "" : (settings.exemption_used ?? ""))
                  }
                  onChange={e => handleExemptionChange(e.target.value)}
                />
                <span className="wi-xs wi-mu" style={{ whiteSpace: "nowrap" }}>
                  {WHAT_IF_COPY.exemptionSource}
                </span>
              </div>
            </div>

            <div>
              <div className="wi-lbl">{WHAT_IF_COPY.incomeBand}</div>
              <div data-testid="mf-wi-income-band" className="wi-inp">
                <span>{settings.income_band_text || "—"}</span>
                <span className="wi-xs wi-mu" style={{ marginLeft: "auto", whiteSpace: "nowrap" }}>
                  {WHAT_IF_COPY.profileSource}
                </span>
              </div>
            </div>

            {ratesLine && <div data-testid="mf-wi-rates-as-on" className="wi-xs wi-mu">
              {ratesLine}
            </div>}
          </div>
        </div>
      )}

      <div className="wi-footer">
        <button
          type="button"
          data-testid="mf-wi-back"
          data-clickable=""
          data-effect="navigate"
          className="wi-btn o"
          onClick={onBack}
        >
          {WHAT_IF_COPY.back}
        </button>
        <button
          type="button"
          data-testid="mf-wi-next"
          data-clickable=""
          data-effect="navigate"
          aria-disabled={canNext ? undefined : "true"}
          className={`wi-btn ${canNext ? "" : "off"}`.trim()}
          onClick={() => {
            if (canNext && onNext) onNext();
          }}
        >
          {WHAT_IF_COPY.nextAssumptions}
        </button>
      </div>
    </div>
  );
}
