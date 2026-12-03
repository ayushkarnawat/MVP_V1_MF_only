import { ChevronDown } from "lucide-react";
import { WHAT_IF_COPY, WHAT_IF_ERRORS } from "./whatIfCopy";
import { canAdvance, validateReturn } from "./whatIfLogic";
import type { AssumptionsStepProps } from "./whatIfTypes";

const HORIZON_YEARS = Array.from({ length: 30 }, (_, index) => String(index + 1));

export function AssumptionsStep({
  draft,
  response,
  onDraftChange,
  onBack,
  onCompare,
}: AssumptionsStepProps) {
  const soldName = response.lots[0]?.scheme_name ?? "";
  const switchNames = response.buy_amounts.map(buy => buy.name).join(" + ");

  const keepStatus = draft.keepCagr === "" ? "empty" : validateReturn(draft.keepCagr);
  const switchStatus = draft.switchCagr === "" ? "empty" : validateReturn(draft.switchCagr);
  const canCompare = canAdvance("assumptions", draft, response);

  const returnError = (status: "empty" | "ok" | "not_a_number" | "out_of_range") => {
    if (status === "out_of_range") return WHAT_IF_ERRORS.cagr_out_of_range;
    if (status === "not_a_number") return WHAT_IF_COPY.required;
    return null;
  };

  const keepError = returnError(keepStatus);
  const switchError = returnError(switchStatus);

  return (
    <div data-testid="mf-wi-step-assumptions-body">
      <div className="wi-cd wi-g" style={{ maxWidth: 760 }}>
        <h3 className="wi-h3">{WHAT_IF_COPY.assumptions}</h3>

        <div className="wi-assumptions-grid">
          <div>
            <label htmlFor="wi-keep-cagr" className="wi-lbl">
              {WHAT_IF_COPY.keepReturn.replace("{fund}", soldName)}
            </label>
            <div className={`wi-inp ${keepError ? "err" : "fo"}`.trim()}>
              <input
                id="wi-keep-cagr"
                data-testid="mf-wi-keep-cagr"
                type="text"
                inputMode="decimal"
                placeholder={WHAT_IF_COPY.returnPlaceholder}
                value={draft.keepCagr}
                onChange={e => onDraftChange({ ...draft, keepCagr: e.target.value })}
              />
              <span className="wi-mu" style={{ whiteSpace: "nowrap" }}>
                {WHAT_IF_COPY.perYear}
              </span>
            </div>
            {keepError ? (
              <div className="wi-hint e">{keepError}</div>
            ) : (
              <div className="wi-hint">{WHAT_IF_COPY.ownEstimate}</div>
            )}
          </div>

          <div>
            <label htmlFor="wi-switch-cagr" className="wi-lbl">
              {WHAT_IF_COPY.switchReturn.replace("{fund}", switchNames)}
            </label>
            <div className={`wi-inp ${switchError ? "err" : ""}`.trim()}>
              <input
                id="wi-switch-cagr"
                data-testid="mf-wi-switch-cagr"
                type="text"
                inputMode="decimal"
                placeholder={WHAT_IF_COPY.returnPlaceholder}
                value={draft.switchCagr}
                onChange={e => onDraftChange({ ...draft, switchCagr: e.target.value })}
              />
              <span className="wi-mu" style={{ whiteSpace: "nowrap" }}>
                {WHAT_IF_COPY.perYear}
              </span>
            </div>
            {switchError && <div className="wi-hint e">{switchError}</div>}
          </div>
        </div>

        <div>
          <label htmlFor="wi-horizon" className="wi-lbl">
            {WHAT_IF_COPY.compareOver}
          </label>
          <div className="wi-inp wi-select-wrap">
            <select
              id="wi-horizon"
              data-testid="mf-wi-horizon"
              value={draft.horizonYears}
              onChange={e => onDraftChange({ ...draft, horizonYears: e.target.value })}
            >
              {HORIZON_YEARS.map(year => (
                <option key={year} value={year}>
                  {WHAT_IF_COPY.years.replace("{n}", year)}
                </option>
              ))}
            </select>
            <ChevronDown size={16} className="wi-mu wi-select-chevron" aria-hidden="true" />
          </div>
        </div>
      </div>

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
          data-testid="mf-wi-compare-btn"
          data-clickable=""
          data-effect="navigate"
          aria-disabled={canCompare ? undefined : "true"}
          className={`wi-btn ${canCompare ? "" : "off"}`.trim()}
          onClick={() => {
            if (canCompare) onCompare();
          }}
        >
          {WHAT_IF_COPY.compare}
        </button>
      </div>
    </div>
  );
}
