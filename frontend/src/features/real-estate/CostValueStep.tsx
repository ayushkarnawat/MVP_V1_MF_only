import { useId } from "react";
import { Info } from "lucide-react";
import { DatePicker } from "../../components/DatePicker";
import {
  formatArea,
  formatCompactRupees,
  formatRupees,
  type AreaUnit,
} from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateAddCopy } from "./realEstateAddCopy";
import { WorthAboutTodayField } from "./WorthAboutTodayField";
import type { CostValueStepProps, PropertyFormState } from "./AddPropertyFlow.props";
import styles from "./AddPropertyFlow.module.css";

const AREA_UNITS: Array<{ value: AreaUnit; label: string }> = [
  { value: "sq_ft", label: "sq ft" },
  { value: "sq_m", label: "sq m" },
  { value: "sq_yd", label: "sq yd" },
  { value: "acre", label: "acre" },
  { value: "guntha", label: "guntha" },
];

const SOURCE_OPTIONS = [
  "self",
  "broker",
  "valuation_report",
  "rate_per_sqft",
] as const;

function perSqFtRupees(valueStr: string, areaStr: string): string | null {
  const vMatch = valueStr.trim().match(/^(\d+)(?:\.(\d*))?$/);
  const aMatch = areaStr.trim().match(/^(\d+)(?:\.(\d*))?$/);
  if (!vMatch || !aMatch) return null;
  const vFrac = vMatch[2] ?? "";
  const aFrac = aMatch[2] ?? "";
  const scale = Math.max(vFrac.length, aFrac.length);
  const vInt = BigInt(vMatch[1] + vFrac.padEnd(scale, "0"));
  const aInt = BigInt(aMatch[1] + aFrac.padEnd(scale, "0"));
  if (vInt <= 0n || aInt <= 0n) return null;
  const whole = vInt / aInt + (2n * (vInt % aInt) >= aInt ? 1n : 0n);
  return whole.toString();
}

export function CostValueStep({
  value,
  investedCost,
  estimatePreview,
  stampDutyEstimate,
  stateName,
  onChange,
}: CostValueStepProps) {
  const buyerKindId = useId();
  const areaKindId = useId();
  const priceId = useId();
  const purchaseDateId = useId();
  const stampDutyId = useId();
  const stampDutyHintId = useId();
  const renovationId = useId();
  const renovationHintId = useId();
  const investedHintId = useId();
  const areaId = useId();
  const areaHintId = useId();
  const currentValueId = useId();
  const valuationDateId = useId();
  const sourceId = useId();

  const copy = realEstateAddCopy.step2;
  const estimate = estimatePreview?.estimate ?? null;
  const renovationItem = value.capital_items?.[0] ?? {
    kind: "renovation",
    amount: "",
    flow_date: value.purchase_date ?? "",
  };
  const purchaseYear = value.purchase_month?.slice(0, 4) ?? value.purchase_date?.slice(0, 4);
  const currentValuation = value.valuation ?? {
    value: "",
    as_of: "",
    source: "self",
  };

  const isDelhiUnseeded = stateName === "Delhi" && stampDutyEstimate === null;
  const stampDutyHint = isDelhiUnseeded
    ? copy.stampDutyDelhiHint
    : stateName === "Maharashtra" && !value.buyer_kind
      ? copy.stampDutyMissingBuyerKindHint
      : stampDutyEstimate === null && stateName
      ? copy.stampDutyUnseededHint.replace("{state}", stateName)
      : !value.buyer_kind
        ? copy.stampDutyMissingBuyerKindHint
        : copy.stampDutyDefaultHint;

  const handleUseSuggestion = () => {
    if (!estimate) return;
    onChange({
      ...value,
      valuation: {
        value: estimate.value,
        as_of: estimate.as_of,
        source: "index_estimate_accepted",
      },
    });
  };

  const perSqFt = perSqFtRupees(currentValuation.value, value.area ?? "");

  return (
    <div className={styles.flow}>
      <div className={styles.fgrid}>
        <div className={styles.field}>
          <label htmlFor={priceId} className={styles.label}>
            {copy.purchasePriceLabel}
          </label>
          <input
            id={priceId}
            type="text"
            inputMode="decimal"
            className={styles.input}
            value={value.purchase_price ?? ""}
            aria-required="true"
            onChange={(e) =>
              onChange({ ...value, purchase_price: e.target.value })
            }
          />
        </div>

        <div className={styles.field}>
          <label htmlFor={purchaseDateId} className={styles.label}>
            {copy.purchaseDateLabel}
          </label>
          <DatePicker
            id={purchaseDateId}
            className={styles.input}
            value={value.purchase_date ?? ""}
            required
            onChange={(nextDate) =>
              onChange({ ...value, purchase_date: nextDate })
            }
          />
        </div>

        <div className={styles.field}>
          <label htmlFor={stampDutyId} className={styles.label}>
            {copy.stampDutyLabel}
          </label>
          <input
            id={stampDutyId}
            type="text"
            inputMode="decimal"
            className={styles.input}
            value={value.stamp_duty ?? ""}
            aria-describedby={stampDutyHintId}
            onChange={(e) =>
              onChange({ ...value, stamp_duty: e.target.value })
            }
          />
          {isDelhiUnseeded ? (
            <div
              id={stampDutyHintId}
              data-testid="qf-stamp-duty-delhi-card"
              className="mt-1.5 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-2.5 text-xs text-[var(--ui-text-muted)]"
            >
              {stampDutyHint}
            </div>
          ) : (
            <div id={stampDutyHintId} className={styles.hint}>
              {stampDutyHint}
            </div>
          )}
        </div>

        <div className={styles.field}>
          <label htmlFor={renovationId} className={styles.label}>
            {copy.renovationLabel}
          </label>
          <input
            id={renovationId}
            type="text"
            inputMode="decimal"
            className={styles.input}
            value={renovationItem.amount}
            aria-describedby={renovationHintId}
            onChange={(e) =>
              onChange({
                ...value,
                capital_items: [
                  {
                    kind: "renovation",
                    amount: e.target.value,
                    flow_date: renovationItem.flow_date,
                  },
                ],
              })
            }
          />
          <div id={renovationHintId} className={styles.hint}>
            {copy.renovationHint}
          </div>
        </div>

        <div className={styles.field}>
          <span className={styles.label}>{copy.totalInvestedLabel}</span>
          <div
            className={styles.inputAuto}
            data-testid="re-add-invested-cost"
            aria-describedby={investedHintId}
          >
            <span>{formatRupees(investedCost)}</span>
            <span className={styles.autoBadge}>
              {realEstateAddCopy.step1.autoBadge}
            </span>
          </div>
          <div id={investedHintId} className={styles.hint}>
            {copy.totalInvestedHint}
          </div>
        </div>

        <div className={styles.field}>
          <label htmlFor={areaId} className={styles.label}>
            {copy.carpetAreaLabel}
          </label>
          <div className={styles.inlineRow}>
            <input
              id={areaId}
              type="text"
              inputMode="decimal"
              className={styles.input}
              value={value.area ?? ""}
              aria-required="true"
              aria-describedby={areaHintId}
              onChange={(e) => onChange({ ...value, area: e.target.value })}
            />
            <select
              aria-label={copy.areaUnitLabel}
              className={styles.select}
              value={value.area_unit ?? "sq_ft"}
              onChange={(e) =>
                onChange({ ...value, area_unit: e.target.value as AreaUnit })
              }
            >
              {AREA_UNITS.map((unit) => (
                <option key={unit.value} value={unit.value}>
                  {unit.label}
                </option>
              ))}
            </select>
          </div>
          <div id={areaHintId} className={styles.hint}>
            <span data-testid="re-add-area-preview">
              {value.area
                ? formatArea(value.area, value.area_unit ?? "sq_ft")
                : ""}
            </span>
            {value.area ? " · " : ""}
            <span>{copy.areaUnitHint}</span>
          </div>
        </div>

        <div className={styles.field}>
          <label htmlFor={buyerKindId} className={styles.label}>
            {copy.buyerKindLabel}
          </label>
          <select
            id={buyerKindId}
            className={styles.select}
            value={value.buyer_kind ?? ""}
            onChange={(e) =>
              onChange({
                ...value,
                buyer_kind: (e.target.value || undefined) as PropertyFormState["buyer_kind"],
              })
            }
          >
            <option value="">{realEstateAddCopy.step3.optionalPlaceholder}</option>
            {copy.buyerKindOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.field}>
          <label htmlFor={areaKindId} className={styles.label}>
            {copy.areaKindLabel}
          </label>
          <select
            id={areaKindId}
            className={styles.select}
            value={value.area_kind ?? ""}
            onChange={(e) =>
              onChange({
                ...value,
                area_kind: (e.target.value || undefined) as PropertyFormState["area_kind"],
              })
            }
          >
            <option value="">{realEstateAddCopy.step3.optionalPlaceholder}</option>
            {copy.areaKindOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className={styles.panel}>
        <div className={styles.panelHeader}>
          <h6 className={styles.panelTitle}>{realEstateCopy.todayValue}</h6>
          <div className={styles.inlineRow}>
            <span data-testid="re-add-current-value">
              {currentValuation.value
                ? formatRupees(currentValuation.value)
                : "—"}
            </span>
            <span data-testid="re-add-appreciation">
              {copy.appreciationMissing}
            </span>
          </div>
        </div>

        <div className={styles.fgrid}>
          {estimate ? (
            <div className={styles.field}>
              <label htmlFor={currentValueId} className={styles.label}>
                {copy.currentValueLabel}
              </label>
              <input
                id={currentValueId}
                type="text"
                inputMode="decimal"
                className={styles.input}
                value={currentValuation.value}
                aria-required="true"
                onChange={(e) =>
                  onChange({
                    ...value,
                    valuation: {
                      ...currentValuation,
                      value: e.target.value,
                    },
                  })
                }
              />
            </div>
          ) : (
            <WorthAboutTodayField
              value={currentValuation.value}
              purchaseYear={purchaseYear}
              onChange={(nextVal) =>
                onChange({
                  ...value,
                  valuation: {
                    ...currentValuation,
                    value: nextVal,
                  },
                })
              }
            />
          )}

          <div className={styles.field}>
            <label htmlFor={valuationDateId} className={styles.label}>
              {copy.valuationDateLabel}
            </label>
            <input
              id={valuationDateId}
              type="text"
              className={styles.input}
              value={currentValuation.as_of}
              aria-required="true"
              onChange={(e) =>
                onChange({
                  ...value,
                  valuation: {
                    ...currentValuation,
                    as_of: e.target.value,
                  },
                })
              }
            />
          </div>

          {estimate && (
            <>
              <div className={styles.field}>
                <label htmlFor={sourceId} className={styles.label}>
                  {copy.sourceLabel}
                </label>
                <select
                  id={sourceId}
                  className={styles.select}
                  value={currentValuation.source}
                  aria-required="true"
                  onChange={(e) =>
                    onChange({
                      ...value,
                      valuation: {
                        ...currentValuation,
                        source: e.target.value,
                      },
                    })
                  }
                >
                  {SOURCE_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {assetsSharedCopy.source[opt]}
                    </option>
                  ))}
                  {currentValuation.source === "index_estimate_accepted" && (
                    <option value="index_estimate_accepted">
                      {assetsSharedCopy.source.index_estimate_accepted}
                    </option>
                  )}
                </select>
              </div>

              <div className={styles.field}>
                <span className={styles.label}>{copy.valuePerSqFtLabel}</span>
                <div className={styles.inputAuto}>
                  {perSqFt && value.area ? (
                    <span>
                      {formatRupees(perSqFt)} on{" "}
                      {formatArea(value.area, value.area_unit ?? "sq_ft")}
                    </span>
                  ) : (
                    <span aria-hidden="true">—</span>
                  )}
                  <span className={styles.autoBadge}>
                    {realEstateAddCopy.step1.autoBadge}
                  </span>
                </div>
              </div>
            </>
          )}
        </div>

        {estimate ? (
          <div className={styles.bannerInfo}>
            <div className={styles.bannerContent}>
              <Info size={16} aria-hidden="true" />
              <span data-testid="re-add-estimate">
                {copy.indexEstimatePrefix.replace(
                  "{sourceLabel}",
                  estimate.source_label
                )}{" "}
                <strong>{formatCompactRupees(estimate.value)}</strong>{" "}
                <span className={styles.outlinedBadge}>
                  {copy.illustrativeBadge}
                </span>
                {". "}
                {realEstateCopy.todoCopy.indexExplanation.replace(
                  "{city}",
                  ""
                )}
              </span>
            </div>
            <button
              type="button"
              className={styles.linkBtn}
              onClick={handleUseSuggestion}
            >
              {copy.useSuggestion}
            </button>
          </div>
        ) : (
          <div className={styles.bannerInfo}>
            <div className={styles.bannerContent}>
              <Info size={16} aria-hidden="true" />
              <span>{copy.noIndexBanner}</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
