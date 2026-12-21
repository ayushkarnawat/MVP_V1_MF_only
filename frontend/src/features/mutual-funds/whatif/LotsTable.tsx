import { Clock } from "lucide-react";
import { compareDecimalStrings, diffDecimalStrings } from "../../../lib/decimal";
import { formatDate, formatRupees } from "../../../lib/format";
import { navPriceLabel, WHAT_IF_COPY } from "./whatIfCopy";
import type { SellBlock } from "./whatIfTypes";

export interface LotsTableProps {
  sellBlock: SellBlock;
  saleDate: string | null;
  navDate: string | null;
  extraFacts?: string[];
}

function exitLoadPctText(load: string, value: string): string {
  const loadWhole = BigInt((load || "0").split(".")[0] || "0");
  const valueWhole = BigInt((value || "0").split(".")[0] || "0");
  if (valueWhole <= 0n) return "0";
  return ((loadWhole * 100n) / valueWhole).toString();
}

export function LotsTable({ sellBlock, saleDate, navDate, extraFacts = [] }: LotsTableProps) {
  const allFacts = [...sellBlock.facts, ...extraFacts];
  const saleDateText = saleDate ? formatDate(saleDate) : "—";
  const navDateText = navDate ? formatDate(navDate) : saleDateText;
  const priceLabel = navPriceLabel(sellBlock.nav_date ?? navDate);

  return (
    <div data-testid="mf-wi-lots-table" className="wi-cd" style={{ padding: "8px 20px" }}>
      <div className="wi-fb" style={{ padding: "10px 0" }}>
        <h3 className="wi-h3">{WHAT_IF_COPY.lotsTitle}</h3>
        <span data-testid="mf-wi-nav-date" className="wi-xs wi-mu">
          {priceLabel
            ? `${WHAT_IF_COPY.saleDate.split(" · ")[0].replace("{date}", saleDateText)} · ${priceLabel}`
            : WHAT_IF_COPY.saleDate.replace("{date}", saleDateText).replace("{navDate}", navDateText)}
        </span>
      </div>

      <div className="wi-table-wrap">
        <table className="wi-table">
          <thead>
            <tr>
              <th>{WHAT_IF_COPY.lotHeaders[0]}</th>
              <th>{WHAT_IF_COPY.lotHeaders[1]}</th>
              <th className="r">{WHAT_IF_COPY.lotHeaders[2]}</th>
              <th className="r">{WHAT_IF_COPY.lotHeaders[3]}</th>
              <th>{WHAT_IF_COPY.lotHeaders[4]}</th>
              <th className="r">{WHAT_IF_COPY.lotHeaders[5]}</th>
            </tr>
          </thead>
          <tbody>
            {sellBlock.lots.map((lot, index) => {
              const effectiveCost = lot.grandfathered_cost ?? lot.cost;
              const hasLoad = compareDecimalStrings(lot.load, "0") > 0;
              const gain = diffDecimalStrings(diffDecimalStrings(lot.value, effectiveCost), lot.load);
              const isGainPositive = compareDecimalStrings(gain, "0") >= 0;
              const termText = lot.long_term
                ? lot.grandfathered_cost
                  ? WHAT_IF_COPY.longGrandfathered
                  : WHAT_IF_COPY.long
                : WHAT_IF_COPY.short;

              return (
                <tr key={`${lot.folio_id}-${index}`} data-testid="mf-wi-lot-row">
                  <td>{index + 1}</td>
                  <td>{lot.purchase_date ? formatDate(lot.purchase_date) : "—"}</td>
                  <td className="r wi-num">
                    {formatRupees(effectiveCost)}
                    {lot.grandfathered_cost && (
                      <div className="wi-xs wi-mu">
                        {WHAT_IF_COPY.grandfatherValue
                          .replace("{date}", "31 Jan 2018")
                          .replace("{paid}", formatRupees(lot.cost).replace(/^₹/, ""))}
                      </div>
                    )}
                  </td>
                  <td className="r wi-num">
                    {formatRupees(lot.value)}
                    {hasLoad && (
                      <div className="wi-xs wi-wrn">
                        {WHAT_IF_COPY.exitLoadAmount
                          .replace("{amount}", formatRupees(lot.load).replace(/^₹/, ""))
                          .replace("{pct}", exitLoadPctText(lot.load, lot.value))}
                      </div>
                    )}
                  </td>
                  <td>
                    <span
                      data-testid="mf-wi-term-chip"
                      className={`wi-chip ${lot.long_term ? "wi-k-i" : "wi-k-w"}`}
                    >
                      {termText}
                    </span>
                  </td>
                  <td className={`r wi-num wi-b6 ${isGainPositive ? "wi-pos" : "wi-neg"}`}>
                    {isGainPositive ? `+${formatRupees(gain)}` : formatRupees(gain)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {allFacts.length > 0 && (
        <div className="wi-f" style={{ gap: 8, padding: "10px 0", flexWrap: "wrap" }}>
          {allFacts.map(fact => (
            <span key={fact} data-testid="mf-wi-fact-chip" className="wi-chip wi-k-m">
              <Clock size={12} aria-hidden="true" />
              {fact}
            </span>
          ))}
          <span className="wi-xs wi-mu">{WHAT_IF_COPY.factsOnly}</span>
        </div>
      )}
    </div>
  );
}
