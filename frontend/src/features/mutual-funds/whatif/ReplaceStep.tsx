import { useState } from "react";
import { Info, X } from "lucide-react";
import { formatRupees } from "../../../lib/format";
import { FundSearchBox } from "./FundSearchBox";
import { FACT_SAME_HOUSE, WHAT_IF_COPY } from "./whatIfCopy";
import { canAdvance } from "./whatIfLogic";
import type { FundSearchResult, WhatIfStepProps } from "./whatIfTypes";

export function ReplaceStep({
  draft,
  response,
  onDraftChange,
  onNext,
  onBack,
}: WhatIfStepProps) {
  const [knownFunds, setKnownFunds] = useState<Record<string, { name: string; plan_label: string }>>({});
  const reinvestableText =
    response.costs?.reinvestable != null
      ? formatRupees(response.costs.reinvestable).replace(/^₹/, "")
      : "—";
  const canNext = canAdvance("replace", draft, response);

  const handleSelectFund = (fund: FundSearchResult) => {
    if (draft.buys.length >= 3 || draft.buys.some(b => b.scheme_id === fund.scheme_id)) return;
    setKnownFunds(prev => ({
      ...prev,
      [fund.scheme_id]: { name: fund.name, plan_label: fund.plan_label },
    }));
    const defaultPct = draft.buys.length === 0 ? "100" : "";
    onDraftChange({
      ...draft,
      buys: [...draft.buys, { scheme_id: fund.scheme_id, pct: defaultPct }],
    });
  };

  const handleSplitChange = (index: number, pct: string) => {
    const nextBuys = draft.buys.map((buy, i) => (i === index ? { ...buy, pct } : buy));
    onDraftChange({ ...draft, buys: nextBuys });
  };

  const handleRemoveBuy = (index: number) => {
    const nextBuys = draft.buys.filter((_, i) => i !== index);
    onDraftChange({ ...draft, buys: nextBuys });
  };

  const totalAmountText =
    response.costs?.reinvestable != null && response.buy_amounts.length > 0
      ? formatRupees(response.costs.reinvestable)
      : "—";

  return (
    <div data-testid="mf-wi-step-replace-body">
      <div className="wi-replace-grid">
        <div className="wi-cd">
          <div className="wi-fb" style={{ marginBottom: 12 }}>
            <h3 className="wi-h3">
              {WHAT_IF_COPY.replacementTitle.replace("{reinvestable}", reinvestableText)}
            </h3>
            <span className="wi-xs wi-mu">{WHAT_IF_COPY.workedOut}</span>
          </div>

          <FundSearchBox
            onSelect={handleSelectFund}
            excludeSchemeIds={draft.buys.map(b => b.scheme_id)}
            disabled={draft.buys.length >= 3}
          />

          <div className="wi-table-wrap">
            <table className="wi-table">
              <thead>
                <tr>
                  <th>{WHAT_IF_COPY.buyHeaders[0]}</th>
                  <th className="r">{WHAT_IF_COPY.buyHeaders[1]}</th>
                  <th className="r">{WHAT_IF_COPY.buyHeaders[2]}</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {draft.buys.map((buy, index) => {
                  const serverBuy = response.buy_amounts.find(b => b.scheme_id === buy.scheme_id);
                  const meta = knownFunds[buy.scheme_id];
                  const name = serverBuy?.name ?? meta?.name ?? buy.scheme_id;
                  const planLabel = serverBuy?.plan_label ?? meta?.plan_label ?? WHAT_IF_COPY.directGrowth;
                  const amountText = serverBuy ? formatRupees(serverBuy.amount) : "—";

                  return (
                    <tr key={buy.scheme_id} data-testid="mf-wi-buy-row">
                      <td>
                        <b>{name}</b>
                        <div className="wi-xs wi-mu">{planLabel}</div>
                      </td>
                      <td className="r">
                        <div className="wi-inp wi-split-inp">
                          <input
                            type="text"
                            inputMode="decimal"
                            aria-label={`${name} ${WHAT_IF_COPY.buyHeaders[1]}`}
                            data-testid={`mf-wi-buy-split-${index}`}
                            value={buy.pct}
                            onChange={e => handleSplitChange(index, e.target.value)}
                          />
                          <span className="wi-mu" aria-hidden="true">
                            {WHAT_IF_COPY.percent}
                          </span>
                        </div>
                      </td>
                      <td data-testid={`mf-wi-buy-amount-${index}`} className="r wi-num">
                        {amountText}
                      </td>
                      <td className="r">
                        <button
                          type="button"
                          data-testid={`mf-wi-buy-remove-${index}`}
                          data-clickable=""
                          data-effect="open"
                          aria-label={`Remove ${name}`}
                          className="wi-icon-btn"
                          onClick={() => handleRemoveBuy(index)}
                        >
                          <X size={14} aria-hidden="true" />
                        </button>
                      </td>
                    </tr>
                  );
                })}

                <tr>
                  <td className="wi-b6">{WHAT_IF_COPY.total}</td>
                  <td className="r wi-b6" aria-live="polite">
                    {canNext ? "100%" : "—"}
                  </td>
                  <td data-testid="mf-wi-buy-total" className="r wi-num wi-b6">
                    {totalAmountText}
                  </td>
                  <td />
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div data-testid="mf-wi-search-note" className="wi-cd wi-g" style={{ gap: 10 }}>
          <h3 className="wi-h3">{WHAT_IF_COPY.searchTitle}</h3>
          <div className="wi-sm wi-bd">{WHAT_IF_COPY.searchExplanation}</div>
          <div className="wi-ban wi-b-i" style={{ marginBottom: 0 }}>
            <Info size={16} aria-hidden="true" />
            <span>{FACT_SAME_HOUSE}</span>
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
          data-testid="mf-wi-next"
          data-clickable=""
          data-effect="navigate"
          aria-disabled={canNext ? undefined : "true"}
          className={`wi-btn ${canNext ? "" : "off"}`.trim()}
          onClick={() => {
            if (canNext && onNext) onNext();
          }}
        >
          {WHAT_IF_COPY.nextCosts}
        </button>
      </div>
    </div>
  );
}
