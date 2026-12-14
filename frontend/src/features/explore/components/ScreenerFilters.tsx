import { useId, type CSSProperties } from "react";
import { exploreCopy, exploreScreenerCopy as copy } from "../exploreCopy";
import { DEFAULT_SCREENER_FILTERS, SCREENER_HISTORY_YEARS, SCREENER_RANGES, type ScreenerFilterValues } from "../screenerFilters";
import type { ExplorePlan, ScreenerRisk } from "../types";
import { FilterChips } from "./FilterChips";

export interface ScreenerFiltersProps {
  value: ScreenerFilterValues; onChange: (next: ScreenerFilterValues) => void;
  categories: readonly { value: string; label: string }[];
  amcs: readonly { value: string; label: string }[];
}
const focus = "focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]";
const controlStyle: CSSProperties = {
  padding: "var(--space-2) var(--space-3)", borderRadius: "var(--radius-sm)",
  background: "var(--ui-card)", color: "var(--ui-text)", fontSize: "var(--type-body-size)",
};
const fieldStyle: CSSProperties = { display: "grid", gap: "var(--space-2)" };

export function ScreenerFilters({ value, onChange, categories, amcs }: ScreenerFiltersProps) {
  const prefix = useId();
  const id = (name: string) => `${prefix}-${name}`;
  const change = <K extends keyof ScreenerFilterValues>(key: K, next: ScreenerFilterValues[K]) => onChange({ ...value, [key]: next });
  const atDefault = (Object.keys(DEFAULT_SCREENER_FILTERS) as (keyof ScreenerFilterValues)[])
    .every(key => value[key] === DEFAULT_SCREENER_FILTERS[key]);
  const sliders = [
    { name: "size", key: "sizeMin", label: copy.fundSize, range: SCREENER_RANGES.size, off: SCREENER_RANGES.size.min, format: copy.sizeValue },
    { name: "cost", key: "costMax", label: copy.expenseRatio, range: SCREENER_RANGES.cost, off: SCREENER_RANGES.cost.max, format: copy.costValue },
    { name: "ret3y", key: "ret3yMin", label: copy.threeYearReturn, range: SCREENER_RANGES.ret3y, off: SCREENER_RANGES.ret3y.min, format: copy.returnValue },
  ] as const;
  return (
    <div role="group" aria-label={copy.filters} data-testid="ex-screen-filters" style={{ ...fieldStyle, gap: "var(--space-4)", padding: "var(--space-4)", borderRadius: "var(--radius-md)", background: "var(--ui-card)", color: "var(--ui-text)", fontFamily: "var(--font-body)", fontSize: "var(--type-body-size)" }}>
      <button type="button" data-testid="ex-screen-filter-reset" disabled={atDefault} onClick={() => onChange(DEFAULT_SCREENER_FILTERS)}
        className={`${focus} hover:bg-[var(--ui-row-hover)]`} style={{ ...controlStyle, justifySelf: "end", color: atDefault ? "var(--ui-disabled-text)" : "var(--ui-text)" }}>{copy.reset}</button>
      <div style={fieldStyle}>
        <label htmlFor={id("category")}>{copy.category}</label>
        <select id={id("category")} data-testid="ex-screen-filter-category" value={value.category ?? ""} onChange={event => change("category", event.currentTarget.value || null)} className={focus} style={controlStyle}>
          <option value="">{copy.any}</option>{categories.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
      </div>
      <fieldset style={{ ...fieldStyle, border: "none", margin: "var(--space-1)", padding: "var(--space-1)" }}>
        <legend>{copy.plan}</legend>
        <FilterChips ariaLabel={copy.plan} exclusive options={[{ value: "direct", label: exploreCopy.variant.direct }, { value: "regular", label: exploreCopy.variant.regular }]}
          value={[value.plan]} onChange={next => change("plan", next[0] as ExplorePlan)} />
      </fieldset>
      <div style={fieldStyle}>
        <label htmlFor={id("amc")}>{copy.fundHouse}</label>
        <select id={id("amc")} data-testid="ex-screen-filter-amc" value={value.amc ?? ""} onChange={event => change("amc", event.currentTarget.value || null)} className={focus} style={controlStyle}>
          <option value="">{copy.any}</option>{amcs.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
      </div>
      {sliders.map(slider => { const current = value[slider.key]; return (
        <div key={slider.name} style={fieldStyle}>
          <label htmlFor={id(slider.name)}>{slider.label}</label>
          <input id={id(slider.name)} type="range" data-testid={`ex-screen-filter-${slider.name}`} {...slider.range} value={current ?? slider.off} aria-valuetext={current === null ? copy.any : slider.format(current)}
            onChange={event => change(slider.key, event.currentTarget.value === slider.off ? null : event.currentTarget.value)} className={focus} style={{ accentColor: "var(--ui-focus)" }} />
          <output htmlFor={id(slider.name)} style={{ color: "var(--ui-text-muted)", fontSize: "var(--type-caption-size)" }}>{current === null ? copy.any : slider.format(current)}</output>
        </div>
      ); })}
      <div style={fieldStyle}>
        <label htmlFor={id("history")}>{copy.history}</label>
        <select id={id("history")} data-testid="ex-screen-filter-history" value={value.historyMin ?? ""} onChange={event => change("historyMin", event.currentTarget.value === "" ? null : Number(event.currentTarget.value))} className={focus} style={controlStyle}>
          <option value="">{copy.any}</option>{SCREENER_HISTORY_YEARS.map(years => <option key={years} value={years}>{copy.historyValue(years)}</option>)}
        </select>
      </div>
      <div style={fieldStyle}>
        <label htmlFor={id("risk")}>{copy.risk}</label>
        <select id={id("risk")} data-testid="ex-screen-filter-risk" value={value.risk ?? ""} onChange={event => change("risk", (event.currentTarget.value || null) as ScreenerRisk | null)} className={focus} style={controlStyle}>
          <option value="">{copy.any}</option><option value="low">{copy.riskLow}</option><option value="moderate">{copy.riskModerate}</option><option value="high">{copy.riskHigh}</option>
        </select>
      </div>
    </div>
  );
}
