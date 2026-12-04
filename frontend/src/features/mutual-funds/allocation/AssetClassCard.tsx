import { BarChart3, PieChart } from "lucide-react";
import { useMemo, useState } from "react";
import { SchemeLogo } from "../../../components/SchemeLogo";
import { CoverageBanner } from "../../../components/mf/CoverageBanner";
import { compareDecimalStrings } from "../../../lib/decimal";
import { formatCompactRupees, formatPercent, formatRupees } from "../../../lib/format";
import { BarList, ChartTypeToggle } from "../common/charts";
import { FundLink } from "../common/FundLink";
import { SectionCard } from "../common/SectionCard";
import { CLASSIFICATION_COPY } from "../mfCopy";
import type { AssetAllocationSummary, AssetClassKey } from "../types";
import {
  type AnalyticsCardProps,
  assetSlices,
  chartPct,
  classFunds,
  hasNegative,
  largestSlice,
} from "./allocationLogic";
import { DrillPanel } from "./DrillPanel";

const CHART_OPTIONS = [
  { id: "donut" as const, label: "Donut", icon: PieChart },
  { id: "bar" as const, label: "Bar Chart", icon: BarChart3 },
];

export function AssetClassCard({
  state,
  data,
  onRetry,
  anchor,
}: AnalyticsCardProps<AssetAllocationSummary> & { anchor?: string }) {
  const [showAsDisclosed, setShowAsDisclosed] = useState(false);
  const [chartType, setChartType] = useState<"donut" | "bar">("donut");
  const [selected, setSelected] = useState<AssetClassKey | null>(null);
  const [hovered, setHovered] = useState<AssetClassKey | null>(null);

  const hasArbitrageFunds = (data?.arbitrage_funds.length ?? 0) > 0;
  const variant = data
    ? hasArbitrageFunds && !showAsDisclosed
      ? data.arbitrage_as_cash
      : data.as_disclosed
    : null;

  const slices = useMemo(() => {
    return variant ? assetSlices(variant)
      .filter(slice => slice.key !== "others" || compareDecimalStrings(slice.pct, "0") > 0)
      .map(slice => slice.key === "others" ? { ...slice, color: "var(--ui-text-muted)" } : slice) : [];
  }, [variant]);

  const validSelected = slices.some(s => s.key === selected) ? selected : null;
  const focus = hovered ?? validSelected;

  const hasFiveClasses = variant && ["equity", "debt", "gold", "real_estate", "others"].every(
    key => variant.classes.some(cls => cls.key === key)
  );

  const isCoveredEmpty =
    !data ||
    data.covered_value === "0" ||
    data.covered_value === "0.00" ||
    data.covered_value === "0.0";

  const largest = useMemo(() => largestSlice(slices), [slices]);
  const containsNegative = useMemo(() => hasNegative(slices), [slices]);

  const selectedSlice = validSelected ? slices.find(s => s.key === validSelected) ?? null : null;
  const funds = variant && validSelected ? classFunds(variant, validSelected) : null;

  const R_INNER = 70;
  const C_INNER = 2 * Math.PI * R_INNER;
  const round2 = (v: number) => Math.round(v * 100) / 100;

  let cumInner = 0;

  return (
    <SectionCard
      title="Look-Through Asset Allocation"
      info="What your money is really in once mutual fund holdings are looked through to equity, debt, gold, real estate and other holdings."
      anchor={anchor}
      state={state}
      onRetry={onRetry}
    >
      {data && !hasFiveClasses ? (
        <p role="status" className="text-xs text-[var(--ui-text-muted)]">Asset allocation is updating.</p>
      ) : isCoveredEmpty ? (
        <p className="text-xs text-[var(--ui-text-muted)]">
          No look-through asset allocation data available
        </p>
      ) : (
        <div className="flex flex-col gap-4">
          <p className="text-xs text-[var(--ui-text-muted)]">
            Percentages describe the five asset classes in your published fund holdings.
          </p>

          <p className="text-xs text-[var(--ui-text-muted)]">Cash is included under Debt</p>

          <CoverageBanner coverage={data.coverage} excludedShare={data.excluded_share} />

          {/* Arbitrage toggle */}
          <div className="flex flex-col gap-1">
            {hasArbitrageFunds && (
              <label className="flex items-center gap-2 text-xs font-medium text-[var(--ui-text)]">
                <input
                  type="checkbox"
                  data-testid="arbitrage-toggle"
                  checked={showAsDisclosed}
                  aria-checked={showAsDisclosed ? "true" : "false"}
                  data-clickable=""
                  data-effect="switch"
                  onChange={e => setShowAsDisclosed(e.target.checked)}
                  className="h-4 w-4 rounded border-[var(--ui-divider)] text-[var(--pos)]"
                />
                <span>{CLASSIFICATION_COPY.arbitrageToggle}</span>
              </label>
            )}
            <p data-testid="arbitrage-note" className="text-xs text-[var(--ui-text-muted)]">
              {data.arbitrage_funds.length > 0
                ? (showAsDisclosed ? CLASSIFICATION_COPY.arbitrageNoteAsDisclosed : CLASSIFICATION_COPY.arbitrageNoteDefault)(data.arbitrage_funds.map(f => f.scheme_name).join(", "), data.arbitrage_funds.length)
                : "No covered Arbitrage Fund holdings for this selection."}
            </p>
          </div>

          <ChartTypeToggle
            label="Chart type"
            value={chartType}
            options={CHART_OPTIONS}
            onChange={setChartType}
          />

          {chartType === "donut" ? (
            <div className="flex flex-wrap items-center gap-8">
              {/* Asset classes */}
              <div className="relative h-[236px] w-[236px] shrink-0">
                <svg
                  viewBox="0 0 200 200"
                  role="img"
                  aria-label="Asset class chart"
                  className="h-full w-full overflow-visible"
                >
                  <circle
                    cx="100"
                    cy="100"
                    r={R_INNER}
                    strokeWidth={20}
                    stroke="var(--ui-divider)"
                    fill="none"
                  />

                  {/* Inner ring */}
                  {slices.map(slice => {
                    const pct = Math.max(0, Number(slice.pct));
                    const length = (pct / 100) * C_INNER;
                    const segment = Math.max(length - 1, 0);
                    const startDeg = -90 + cumInner * 3.6;
                    cumInner += pct;
                    const isDim = focus !== null && focus !== slice.key;
                    const isSelected = validSelected === slice.key;

                    return (
                      <g
                        key={`inner-${slice.key}`}
                        data-testid={`inner-${slice.key}`}
                        data-class={slice.key}
                        data-dim={isDim ? "true" : "false"}
                        style={{ opacity: isDim ? 0.38 : 1 }}
                        role="button"
                        tabIndex={0}
                        aria-pressed={isSelected}
                        aria-label={`${slice.label} ${formatPercent(slice.pct, { digits: 1 })}`}
                        data-clickable=""
                        data-effect="select"
                        onMouseEnter={() => setHovered(slice.key as AssetClassKey)}
                        onFocus={() => setHovered(slice.key as AssetClassKey)}
                        onMouseLeave={() => setHovered(null)}
                        onBlur={() => setHovered(null)}
                        onClick={() =>
                          setSelected(validSelected === slice.key ? null : (slice.key as AssetClassKey))
                        }
                        onKeyDown={e => {
                          if (e.key === "Enter" || e.key === " ") {
                            if (e.key === " ") e.preventDefault();
                            setSelected(
                              validSelected === slice.key ? null : (slice.key as AssetClassKey)
                            );
                          }
                        }}
                      >
                        <circle
                          cx="100"
                          cy="100"
                          r={R_INNER}
                          fill="none"
                          stroke={slice.color}
                          strokeWidth={20}
                          strokeDasharray={`${round2(segment)} ${round2(C_INNER - segment)}`}
                          transform={`rotate(${round2(startDeg)} 100 100)`}
                        />
                      </g>
                    );
                  })}
                </svg>

                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span
                    data-testid="donut-centre-label"
                    className="text-xs text-[var(--ui-text-muted)]"
                  >
                    Covered value
                  </span>
                  <span
                    data-testid="donut-centre-value"
                    className="text-sm font-semibold text-[var(--ui-text)]"
                  >
                    {formatCompactRupees(data.covered_value)}
                  </span>
                </div>
              </div>

              {/* Legend */}
              <ul
                aria-label="Look-through asset breakdown"
                className="flex flex-col gap-2 min-w-[200px]"
              >
                {slices.map(slice => {
                  const isSelected = validSelected === slice.key;
                  return (
                    <li
                      key={slice.key}
                      data-testid={`legend-${slice.key}`}
                      onMouseEnter={() => setHovered(slice.key as AssetClassKey)}
                      onMouseLeave={() => setHovered(null)}
                    >
                      <button
                        type="button"
                        data-testid={slice.key === "arbitrage" ? "debt-alloc-arbitrage-slice" : undefined}
                        aria-pressed={isSelected}
                        data-clickable=""
                        data-effect="select"
                        onClick={() =>
                          setSelected(validSelected === slice.key ? null : (slice.key as AssetClassKey))
                        }
                        className={`flex w-full items-center justify-between gap-3 rounded-lg p-2 text-xs transition-colors ${
                          isSelected
                            ? "bg-[var(--ui-row-hover)] font-semibold"
                            : "hover:bg-[var(--ui-row-hover)]"
                        }`}
                      >
                        <span
                          aria-hidden="true"
                          style={{ backgroundColor: slice.color }}
                          className="h-3 w-3 rounded-full shrink-0"
                        />
                        <span className="text-[var(--ui-text)]">{slice.label}</span>
                        <span className="font-medium text-[var(--ui-text-muted)]">
                          {formatPercent(slice.pct, { digits: 1 })}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ) : (
            <BarList
              items={slices.map(s => ({ ...s, pct: chartPct(s.pct) }))}
              selectedKey={validSelected}
              onSelect={k =>
                setSelected(validSelected === k ? null : (k as AssetClassKey))
              }
              formatValue={item => {
                const sl = slices.find(s => s.key === item.key);
                return formatPercent(sl?.pct ?? item.pct, { digits: 1 });
              }}
              ariaLabel="Look-through asset breakdown"
            />
          )}

          {!data.hide_headlines && largest && (
            <p data-testid="largest-asset-class" className="text-xs font-medium text-[var(--ui-text)]">
              Largest asset class: {largest.label} ({formatPercent(largest.pct, { digits: 1 })})
            </p>
          )}

          {containsNegative && (
            <p className="text-xs text-[var(--ui-text-muted)]">
              Negative net positions are listed with their signed percentages; the donut shows positive exposures.
            </p>
          )}

          {/* Drill panel */}
          {selectedSlice && variant && (
            <DrillPanel title={selectedSlice.label} color={selectedSlice.color}>
              <ul className="flex flex-col gap-1 text-xs">
                <li data-testid="drill-class-total" className="font-medium text-[var(--ui-text)]">
                  {selectedSlice.label} total: {formatRupees(selectedSlice.value)} ·{" "}
                  {formatPercent(selectedSlice.pct, { digits: 1 })}
                </li>
              </ul>

              {funds !== null && funds.length > 0 && (
                <div className="mt-3 flex flex-col gap-1.5">
                  <p data-testid="drill-funds-title" className="text-xs font-semibold text-[var(--ui-text)]">
                    Contributing funds
                  </p>
                  <ul aria-label="Contributing funds" className="flex flex-col gap-1 text-xs">
                    {funds.map(fund => (
                      <li
                        key={fund.scheme_id}
                        data-testid={`drill-fund-${fund.scheme_id}`}
                        className="flex items-center justify-between gap-3 rounded-lg border border-[var(--ui-divider)] px-3 py-2"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <SchemeLogo schemeName={fund.scheme_name} size="sm" />
                          <span data-testid={`drill-fund-name-${fund.scheme_id}`} className="text-[var(--ui-text)]">
                            <FundLink schemeId={fund.scheme_id}>{fund.scheme_name}</FundLink>
                          </span>
                        </div>
                        <span data-testid={`drill-fund-value-${fund.scheme_id}`} className="font-medium text-[var(--ui-text)]">
                          {`${formatRupees(fund.value)} · ${formatPercent(fund.percentage, { digits: 1 })} of ${selectedSlice.label}`}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {funds !== null && funds.length === 0 && (
                <p data-testid="drill-funds-empty" className="mt-3 text-xs text-[var(--ui-text-muted)]">
                  No fund adds a positive amount to this class.
                </p>
              )}

              {validSelected === "equity" ? (
                <button
                  type="button"
                  data-clickable=""
                  data-effect="navigate"
                  onClick={() => {
                    const el = document.getElementById("market-cap");
                    if (el && typeof el.scrollIntoView === "function") {
                      el.scrollIntoView({ behavior: "smooth", block: "start" });
                    }
                  }}
                  className="mt-3 text-xs font-medium text-[var(--pos-text)] hover:underline self-start"
                >
                  See the stock-level split in Market-Cap Allocation
                </button>
              ) : funds === null ? (
                <p data-testid="drill-gap-note" className="mt-2 text-xs text-[var(--ui-text-muted)]">
                  A fund-by-fund breakdown isn't available for this class yet; the look-through produces one total for it.
                </p>
              ) : null}
            </DrillPanel>
          )}
        </div>
      )}
    </SectionCard>
  );
}
