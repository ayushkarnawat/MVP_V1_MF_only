import { diffDecimalStrings, sumDecimalStrings } from "../../../lib/decimal";
import { formatRupees } from "../../../lib/format";
import { BlockedUnits } from "./BlockedUnits";
import { LotsTable } from "./LotsTable";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { SellIn, WhatIfStepProps } from "./whatIfTypes";

const SELL_MODES: readonly SellIn["by"][] = ["amount", "units", "pct"];

function wholePercent(part: string, total: string): string {
  const partWhole = BigInt((part || "0").split(".")[0] || "0");
  const totalWhole = BigInt((total || "0").split(".")[0] || "0");
  if (totalWhole <= 0n) return "0";
  return ((partWhole * 100n) / totalWhole).toString();
}

export function SellStep({
  member,
  draft,
  request,
  response,
  onDraftChange,
  onNext,
  onCalculate,
}: WhatIfStepProps & { onCalculate?: () => void }) {
  const primarySell = draft.sells[0] ?? {
    scheme_id: response.lots[0]?.scheme_id ?? "",
    folio_id: null,
    by: "amount" as const,
    value: "",
  };
  const primaryBlock = response.lots.find(b => b.scheme_id === primarySell.scheme_id) ?? response.lots[0];
  const memberFirstName = member?.name.split(" ")[0] ?? "";
  const soldValue = primaryBlock ? sumDecimalStrings(primaryBlock.lots.map(l => l.value)) : "0";
  const staysInvested = primaryBlock ? diffDecimalStrings(primaryBlock.holding_value, soldValue) : "0";
  const soldPct = primaryBlock ? wholePercent(soldValue, primaryBlock.holding_value) : "0";

  const updatePrimarySell = (patch: Partial<SellIn>) => {
    const nextSell = { ...primarySell, ...patch };
    const nextSells = draft.sells.length > 0 ? [nextSell, ...draft.sells.slice(1)] : [nextSell];
    onDraftChange({ ...draft, sells: nextSells });
  };

  return (
    <div data-testid="mf-wi-step-sell-body">
      <div className="wi-sell-grid">
        <div className="wi-cd wi-g">
          <div>
            <label htmlFor="wi-sell-fund" className="wi-lbl">
              {WHAT_IF_COPY.sellFund}
            </label>
            <div className="wi-inp">
              <select
                id="wi-sell-fund"
                data-testid="mf-wi-sell-fund"
                role="combobox"
                aria-expanded="false"
                value={primarySell.scheme_id}
                onChange={e => updatePrimarySell({ scheme_id: e.target.value })}
              >
                {response.lots.map(block => (
                  <option key={block.scheme_id} value={block.scheme_id}>
                    {block.scheme_name}
                  </option>
                ))}
              </select>
            </div>
            {primaryBlock && (
              <div className="wi-hint">
                {WHAT_IF_COPY.holding
                  .replace("{Member}", memberFirstName)
                  .replace("{value}", formatRupees(primaryBlock.holding_value).replace(/^₹/, ""))
                  .replace("{n}", String(primaryBlock.folios))}
              </div>
            )}
          </div>

          <div>
            <div className="wi-lbl">{WHAT_IF_COPY.sellBy}</div>
            <div className="wi-seg" role="radiogroup" aria-label={WHAT_IF_COPY.sellBy}>
              {SELL_MODES.map((mode, index) => {
                const selected = primarySell.by === mode;
                return (
                  <button
                    key={mode}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    data-clickable=""
                    data-effect="select"
                    data-testid={`mf-wi-sell-by-${mode}`}
                    className={`wi-seg-btn ${selected ? "on" : ""}`.trim()}
                    onClick={() => updatePrimarySell({ by: mode })}
                  >
                    {WHAT_IF_COPY.sellModes[index]}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label htmlFor="wi-sell-amount" className="wi-lbl">
              {WHAT_IF_COPY.amount}
            </label>
            <div className="wi-f">
              <div className="wi-inp fo">
                {primarySell.by === "amount" && <span aria-hidden="true">₹</span>}
                <input
                  id="wi-sell-amount"
                  data-testid="mf-wi-sell-amount"
                  type="text"
                  inputMode="decimal"
                  value={primarySell.value}
                  onChange={e => updatePrimarySell({ value: e.target.value })}
                  onKeyDown={e => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      onCalculate?.();
                    }
                  }}
                />
              </div>
              <button
                type="button"
                data-testid="qf-whatif-show-result"
                data-clickable=""
                data-effect="calculate"
                className="wi-btn s"
                onClick={() => onCalculate?.()}
              >
                Show result
              </button>
            </div>
            {primaryBlock && (
              <div data-testid="mf-wi-sell-hint" className="wi-hint">
                {WHAT_IF_COPY.remains
                  .replace("{pct}", soldPct)
                  .replace("{rest}", formatRupees(staysInvested).replace(/^₹/, ""))}
              </div>
            )}
          </div>

          {/* "Sell from another fund too" (mf-wi-add-sell) is not rendered: selling from a second
              fund is not built, and a button that does nothing must not be shown. */}
        </div>

        {primaryBlock && (
          <LotsTable
            sellBlock={primaryBlock}
            saleDate={request.sale_date}
            navDate={primaryBlock.nav_date ?? response.settings_used.rates_as_on}
            extraFacts={response.facts}
          />
        )}
      </div>

      <BlockedUnits blocked={response.blocked} />

      <div className="wi-footer">
        <button
          type="button"
          data-testid="mf-wi-next"
          data-clickable=""
          data-effect="navigate"
          className="wi-btn"
          onClick={onNext}
        >
          {WHAT_IF_COPY.nextReplacement}
        </button>
      </div>
    </div>
  );
}
