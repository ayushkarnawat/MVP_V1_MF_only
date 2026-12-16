import { useEffect, useMemo, useState } from "react";
import { formatPercent } from "@/lib/format";
import { formatSignedRupees, formatXirr } from "@/features/individual-fund/fundFormat";
import { formatAxisMonth, ordinal } from "../calc/calcFormat";
import { gainPct, replay } from "../calc/replay";
import { exploreCopy as copy } from "../exploreCopy";
import { formatRupees } from "../exploreFormat";
import type { CalcInput, PricePoint } from "../types";
import { CalcResultChart } from "./CalcResultChart";
import type { CalculatorCardProps } from "./CalculatorCard.props";

type PresetKey = "3Y" | "5Y" | "10Y" | "15Y" | "Max";

const SIP_CHIPS = ["1000", "5000", "10000", "25000"] as const;
const LUMPSUM_CHIPS = ["50000", "100000", "500000"] as const;
const SIP_DEFAULT_AMOUNT = "5000";
const LUMPSUM_DEFAULT_AMOUNT = "100000";
const DEFAULT_STEP_UP_PCT = "10";
const SIP_DAYS = Array.from({ length: 28 }, (_, i) => i + 1);
// Screen readers hear one summary after the sliding stops; the visible answers still update on every change.
const SPOKEN_SUMMARY_DELAY_MS = 800;

const PRESETS: ReadonlyArray<{ key: PresetKey; label: string; months: number | null }> = [
  { key: "3Y", label: copy.calculator.threeYears, months: 36 },
  { key: "5Y", label: copy.calculator.fiveYears, months: 60 },
  { key: "10Y", label: copy.calculator.tenYears, months: 120 },
  { key: "15Y", label: copy.calculator.fifteenYears, months: 180 },
  { key: "Max", label: copy.calculator.maxPeriod, months: null },
];

const FOCUS_RING =
  "focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]";
const SELECT_CLASS = `rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-card)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text)] ${FOCUS_RING}`;
const TILE_CLASS =
  "flex flex-col gap-[var(--space-1)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-3)]";
const TILE_LABEL_CLASS =
  "text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]";
const TILE_VALUE_CLASS =
  "font-[family-name:var(--font-display)] text-[length:var(--type-data-large-size)] font-[var(--type-data-large-weight)] leading-[var(--type-data-large-line-height)]";

function subtractMonths(ym: string, months: number): string {
  const year = Number(ym.slice(0, 4));
  const month = Number(ym.slice(5, 7)) - 1;
  const total = year * 12 + month - months;
  const targetYear = Math.floor(total / 12);
  const targetMonth = (total % 12) + 1;
  return `${targetYear}-${String(targetMonth).padStart(2, "0")}`;
}

function AnswerTile({
  label,
  value,
  testId,
  valueClass,
  sub,
}: {
  label: string;
  value: string;
  testId: string;
  valueClass: string;
  sub: string | null;
}) {
  return (
    <div className={TILE_CLASS}>
      <small className={TILE_LABEL_CLASS}>{label}</small>
      <div data-testid={testId} className={`${TILE_VALUE_CLASS} ${valueClass}`}>
        {value}
      </div>
      {sub !== null && <small className={TILE_LABEL_CLASS}>{sub}</small>}
    </div>
  );
}

export function CalculatorCard({
  series,
  initial,
  onShare,
  onSaveToJournal,
  onTryWhatIf,
}: CalculatorCardProps) {
  const pricePoints = useMemo<PricePoint[]>(() => {
    const benchByDate = new Map(series.benchmark?.map((p) => [p.date, p.value]) ?? []);
    const catByDate = new Map(series.category_average?.map((p) => [p.date, p.value]) ?? []);
    return series.fund.map((p) => ({
      date: p.date,
      value: p.value,
      benchmarkValue: benchByDate.get(p.date) ?? null,
      categoryValue: catByDate.get(p.date) ?? null,
    }));
  }, [series]);

  const firstMonth = useMemo(() => {
    const firstValid = series.fund.find((p) => p.value !== null);
    if (firstValid) return firstValid.date.slice(0, 7);
    return series.first_price_date ? series.first_price_date.slice(0, 7) : "2026-01";
  }, [series]);

  const lastMonth = useMemo(() => {
    const lastValid = [...series.fund].reverse().find((p) => p.value !== null);
    return lastValid ? lastValid.date.slice(0, 7) : firstMonth;
  }, [series, firstMonth]);

  const [mode, setMode] = useState<CalcInput["mode"]>(initial?.mode ?? "sip");
  const [amount, setAmount] = useState<string>(
    initial?.amount ?? (mode === "sip" ? SIP_DEFAULT_AMOUNT : LUMPSUM_DEFAULT_AMOUNT)
  );
  const [startMonth, setStartMonth] = useState<string>(initial?.startMonth ?? firstMonth);
  // Max (since the first price) is the default; an explicit start month other than that selects no preset.
  const [activePreset, setActivePreset] = useState<PresetKey | null>(
    initial?.startMonth && initial.startMonth !== firstMonth ? null : "Max"
  );
  const [dayOfMonth, setDayOfMonth] = useState<number>(initial?.dayOfMonth ?? 5);
  const [frequency, setFrequency] = useState<CalcInput["frequency"]>(initial?.frequency ?? "monthly");
  const [stepUpEnabled, setStepUpEnabled] = useState<boolean>(
    Boolean(initial?.stepUpPct && initial.stepUpPct !== "0")
  );
  const stepUpPct = initial?.stepUpPct && initial.stepUpPct !== "0"
    ? initial.stepUpPct
    : DEFAULT_STEP_UP_PCT;

  const input = useMemo<CalcInput>(
    () => ({
      mode,
      amount,
      startMonth,
      dayOfMonth,
      frequency,
      ...(mode === "sip" && stepUpEnabled ? { stepUpPct } : {}),
    }),
    [mode, amount, startMonth, dayOfMonth, frequency, stepUpEnabled, stepUpPct]
  );

  // replay throws RangeError on a gap in the monthly prices or a null/zero price; keep the inputs usable
  // and swap only the answers for the unavailable note.
  const result = useMemo(() => {
    try {
      return replay(pricePoints, input);
    } catch (error) {
      if (error instanceof RangeError) return null;
      throw error;
    }
  }, [pricePoints, input]);

  const spokenSummary = useMemo(() => {
    if (!result) return "";
    const rateLabel = mode === "sip" ? copy.calculator.xirr : copy.calculator.cagr;
    return [
      `${copy.calculator.invested} ${formatRupees(result.invested)}`,
      `${copy.calculator.valueToday} ${formatRupees(result.value)}`,
      `${copy.calculator.gain} ${formatSignedRupees(result.gain)}`,
      `${rateLabel} ${formatXirr(result.xirrOrCagr)}`,
    ].join(". ");
  }, [result, mode]);
  const [spokenText, setSpokenText] = useState(spokenSummary);
  useEffect(() => {
    const timer = setTimeout(() => setSpokenText(spokenSummary), SPOKEN_SUMMARY_DELAY_MS);
    return () => clearTimeout(timer);
  }, [spokenSummary]);

  const handleModeChange = (nextMode: CalcInput["mode"]) => {
    setMode(nextMode);
    setAmount(nextMode === "sip" ? SIP_DEFAULT_AMOUNT : LUMPSUM_DEFAULT_AMOUNT);
  };

  const handlePreset = (preset: PresetKey, months: number | null) => {
    if (months === null) {
      setStartMonth(firstMonth);
    } else {
      const candidate = subtractMonths(lastMonth, months);
      setStartMonth(candidate < firstMonth ? firstMonth : candidate);
    }
    setActivePreset(preset);
  };

  const chips = mode === "sip" ? SIP_CHIPS : LUMPSUM_CHIPS;
  const sliderMin = mode === "sip" ? 500 : 10000;
  const sliderMax = mode === "sip" ? 100000 : 2000000;
  const sliderStep = mode === "sip" ? 500 : 10000;
  const numericAmount = Number(amount) || sliderMin;
  const sliderPct = Math.max(0, Math.min(100, ((numericAmount - sliderMin) / (sliderMax - sliderMin)) * 100));
  const [editingAmount, setEditingAmount] = useState(false);
  const [draftAmount, setDraftAmount] = useState("");
  const formattedPlainAmount = formatRupees(amount).replace(/^₹/, "");

  const handleAmountInputChange = (raw: string) => {
    const digits = raw.replace(/[^0-9]/g, "");
    setDraftAmount(digits);
    if (!digits) return;
    const parsed = Number(digits);
    if (!Number.isFinite(parsed)) return;
    const capped = Math.min(sliderMax, parsed);
    setAmount(String(capped));
  };

  const handleAmountInputBlur = () => {
    setEditingAmount(false);
    const parsed = Number(draftAmount || amount);
    const clamped = Number.isFinite(parsed)
      ? Math.min(sliderMax, Math.max(sliderMin, parsed))
      : sliderMin;
    setAmount(String(clamped));
  };
  const isUnderThreeYears = series.longest_period_months < 36;
  const availableYears = Math.floor(series.longest_period_months / 12);
  const presetDisabled: Record<PresetKey, boolean> = {
    "3Y": isUnderThreeYears,
    "5Y": series.longest_period_months < 60,
    "10Y": series.longest_period_months < 120,
    "15Y": series.longest_period_months < 180,
    Max: false,
  };

  // A null gain (no prices) takes the neutral colour, never the negative one.
  const gainClass =
    result?.gain == null
      ? "text-[var(--ui-text)]"
      : result.gain.startsWith("-")
        ? "text-[var(--neg-text)]"
        : "text-[var(--pos-text)]";
  const gainPercent = result?.gain != null ? gainPct(result.gain, result.invested) : null;
  const startLabel = result?.actualStartMonth ? formatAxisMonth(result.actualStartMonth) : null;
  const endMonth = result?.growthSeries.length ? result.growthSeries[result.growthSeries.length - 1].date : null;

  return (
    <section
      data-testid="ex-calc-card"
      className="grid grid-cols-1 gap-[var(--space-3)] lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.6fr)]"
    >
      <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
        <div className="mb-[var(--space-3)] flex items-center justify-between gap-[var(--space-2)]">
          <h2
            id="ex-calc-heading"
            tabIndex={-1}
            className="font-[family-name:var(--font-display)] text-[length:var(--type-h2-size)] font-[var(--type-h2-weight)] leading-[var(--type-h2-line-height)] text-[var(--ui-text)] focus:outline-none"
          >
            {copy.calculator.title}
          </h2>
          <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {copy.calculator.realPastPrices}
          </span>
        </div>

        <div
          data-testid="ex-calc-mode"
          role="group"
          aria-label={copy.calculator.title}
          className="mb-[var(--space-3)] inline-flex rounded-[var(--radius-sm)] bg-[var(--ui-card)] p-[var(--space-1)]"
        >
          <button
            type="button"
            aria-pressed={mode === "sip"}
            onClick={() => handleModeChange("sip")}
            className={`rounded-[var(--radius-sm)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] transition-colors motion-reduce:transition-none ${FOCUS_RING} ${
              mode === "sip"
                ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
                : "text-[var(--ui-text-muted)]"
            }`}
          >
            {copy.calculator.sip}
          </button>
          <button
            type="button"
            aria-pressed={mode === "lumpsum"}
            onClick={() => handleModeChange("lumpsum")}
            className={`rounded-[var(--radius-sm)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] transition-colors motion-reduce:transition-none ${FOCUS_RING} ${
              mode === "lumpsum"
                ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
                : "text-[var(--ui-text-muted)]"
            }`}
          >
            {copy.calculator.lumpsum}
          </button>
        </div>

        <div className="mb-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {mode === "sip" ? copy.calculator.amount : copy.calculator.amountLumpsum}
        </div>
        <div data-testid="ex-calc-amount" className="sr-only">
          {formatRupees(amount)}
        </div>
        <div className="mb-[var(--space-2)] flex items-center gap-[var(--space-2)]">
          <span className="text-[length:var(--type-body-size)] text-[var(--ui-text-muted)]">₹</span>
          <input
            type="text"
            inputMode="numeric"
            data-testid="qf-explore-calc-amount-input"
            aria-label={mode === "sip" ? copy.calculator.amount : copy.calculator.amountLumpsum}
            value={editingAmount ? draftAmount : formattedPlainAmount}
            onFocus={() => {
              setEditingAmount(true);
              setDraftAmount(amount);
            }}
            onChange={(e) => handleAmountInputChange(e.target.value)}
            onBlur={handleAmountInputBlur}
            className={`w-[130px] rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-card)] px-[var(--space-2)] py-[var(--space-1)] font-[family-name:var(--font-display)] text-[length:var(--type-body-size)] font-[var(--type-data-large-weight)] tabular-nums text-[var(--ui-text)] ${FOCUS_RING}`}
          />
          <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {copy.calculator.dragOrType}
          </span>
        </div>

        <div className="mb-[var(--space-2)] space-y-[var(--space-1)]">
          <div className="relative flex h-6 items-center">
            <div
              data-testid="qf-explore-calc-track"
              aria-hidden="true"
              className="pointer-events-none relative h-1.5 w-full overflow-hidden rounded-full bg-[var(--ui-divider)]"
            >
              <div
                className="h-full rounded-full bg-[var(--pos)]"
                style={{ width: `${sliderPct}%` }}
              />
            </div>
            <input
              type="range"
              aria-label={copy.calculator.sliderAmount}
              aria-valuetext={formatRupees(amount)}
              min={sliderMin}
              max={sliderMax}
              step={sliderStep}
              value={Math.min(sliderMax, Math.max(sliderMin, numericAmount))}
              onChange={(e) => setAmount(e.target.value)}
              className={`absolute inset-0 h-full w-full cursor-pointer accent-[var(--pos)] ${FOCUS_RING}`}
            />
          </div>
          <div className="flex justify-between text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)] tabular-nums">
            <span>{formatRupees(String(sliderMin))}</span>
            <span>{formatRupees(String(sliderMax))}</span>
          </div>
        </div>

        <div className="mb-[var(--space-3)] flex flex-wrap gap-[var(--space-2)]">
          {chips.map((chip) => {
            const selected = amount === chip;
            return (
              <button
                key={chip}
                type="button"
                aria-pressed={selected}
                onClick={() => setAmount(chip)}
                className={`rounded-[var(--radius-sm)] border px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] transition-colors motion-reduce:transition-none ${FOCUS_RING} ${
                  selected
                    ? "border-[var(--pos)] bg-[var(--pos-bg)] text-[var(--pos-text)]"
                    : "border-[var(--ui-border)] bg-[var(--ui-card)] text-[var(--ui-text)]"
                }`}
              >
                {formatRupees(chip)}
              </button>
            );
          })}
        </div>

        <div className="mb-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {copy.calculator.period}
        </div>
        <div
          data-testid="ex-calc-period"
          className="mb-[var(--space-3)] flex flex-wrap gap-[var(--space-2)]"
        >
          {PRESETS.map((preset) => (
            <button
              key={preset.key}
              type="button"
              disabled={presetDisabled[preset.key]}
              aria-pressed={activePreset === preset.key}
              onClick={() => handlePreset(preset.key, preset.months)}
              className={`rounded-full border px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] disabled:border-[var(--ui-disabled-border)] disabled:text-[var(--ui-disabled-text)] ${FOCUS_RING} ${
                activePreset === preset.key
                  ? "border-[var(--pos)] bg-[var(--pos-bg)] text-[var(--pos-text)]"
                  : "border-[var(--ui-border)] bg-[var(--ui-card)] text-[var(--ui-text)]"
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>

        {isUnderThreeYears && (
          <p
            data-testid="ex-state-too-new"
            className="mb-[var(--space-3)] text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]"
          >
            {series.longest_period_months < 12
              ? copy.states.underOneYear
              : (availableYears === 1 ? copy.states.tooNew : copy.states.tooNewPlural).replace("{years}", String(availableYears))}
          </p>
        )}

        {mode === "sip" && (
          <div className="mb-[var(--space-3)] space-y-[var(--space-2)]">
            <div className="flex flex-wrap items-center gap-[var(--space-2)]">
              <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {copy.calculator.sipDate}
              </span>
              <select
                aria-label={copy.calculator.sipDate}
                value={dayOfMonth}
                onChange={(e) => setDayOfMonth(Number(e.target.value))}
                className={SELECT_CLASS}
              >
                {SIP_DAYS.map((d) => (
                  <option key={d} value={d}>
                    {copy.calculator.sipDayOption.replace("{day}", ordinal(d))}
                  </option>
                ))}
              </select>
              <select
                aria-label={copy.calculator.frequency}
                value={frequency}
                onChange={(e) => setFrequency(e.target.value as CalcInput["frequency"])}
                className={SELECT_CLASS}
              >
                <option value="monthly">{copy.calculator.monthly}</option>
                <option value="quarterly">{copy.calculator.quarterly}</option>
              </select>
            </div>
            <label className="flex items-center gap-[var(--space-2)] text-[length:var(--type-caption-size)] text-[var(--ui-text)]">
              <input
                type="checkbox"
                checked={stepUpEnabled}
                onChange={(e) => setStepUpEnabled(e.target.checked)}
                className={`accent-[var(--pos)] ${FOCUS_RING}`}
              />
              <span>{copy.calculator.stepUp}</span>
              <span className="font-[var(--type-data-large-weight)]">
                {formatPercent(stepUpPct, { digits: 0 })}
              </span>
              <span>{copy.calculator.stepUpSuffix}</span>
            </label>
          </div>
        )}

        <p
          data-testid="ex-calc-disclaimer"
          className="text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]"
        >
          {copy.calculator.assumptions}
        </p>
      </div>

      <div className="flex flex-col gap-[var(--space-2)]">
        {result ? (
          <>
            {/* The tiles update on every change; assistive tech hears the throttled summary instead of each step. */}
            <div aria-live="polite">
              <span className="sr-only">{spokenText}</span>
              <div aria-hidden="true" className="grid grid-cols-2 gap-[var(--space-2)] sm:grid-cols-4">
                <AnswerTile
                  label={copy.calculator.invested}
                  testId="ex-calc-result-invested"
                  value={formatRupees(result.invested)}
                  valueClass="text-[var(--ui-text)]"
                  sub={
                    mode === "sip"
                      ? copy.calculator.instalments.replace("{count}", String(result.instalments))
                      : startLabel && copy.calculator.investedOn.replace("{month}", startLabel)
                  }
                />
                <AnswerTile
                  label={copy.calculator.valueToday}
                  testId="ex-calc-result-value"
                  value={formatRupees(result.value)}
                  valueClass="text-[var(--ui-text)]"
                  sub={endMonth && copy.calculator.asOf.replace("{month}", formatAxisMonth(endMonth))}
                />
                <AnswerTile
                  label={copy.calculator.gain}
                  testId="ex-calc-result-gain"
                  value={formatSignedRupees(result.gain)}
                  valueClass={gainClass}
                  sub={gainPercent && copy.calculator.gainOnMoneyIn.replace("{pct}", gainPercent)}
                />
                <AnswerTile
                  label={mode === "sip" ? copy.calculator.xirr : copy.calculator.cagr}
                  testId="ex-calc-result-return"
                  value={formatXirr(result.xirrOrCagr)}
                  valueClass="text-[var(--ui-text)]"
                  sub={startLabel && copy.calculator.aYearSince.replace("{month}", startLabel)}
                />
              </div>
            </div>

            <CalcResultChart result={result} />
          </>
        ) : (
          <div
            data-testid="ex-state-unavailable"
            className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
          >
            <h3 className="font-[family-name:var(--font-display)] text-[length:var(--type-h2-size)] font-[var(--type-h2-weight)] leading-[var(--type-h2-line-height)] text-[var(--ui-text)]">
              {copy.calculator.growth}
            </h3>
            <p className="mt-[var(--space-2)] text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]">
              {copy.calculator.unavailable}
            </p>
          </div>
        )}

        {(onShare || onSaveToJournal || onTryWhatIf) && (
          <div className="flex flex-wrap gap-[var(--space-2)]">
            {onShare && (
              <button
                type="button"
                onClick={onShare}
                className={`rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] text-[var(--ui-text)] ${FOCUS_RING}`}
              >
                {copy.calculator.share}
              </button>
            )}
            {onSaveToJournal && (
              <button
                type="button"
                onClick={onSaveToJournal}
                className={`rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] text-[var(--ui-text)] ${FOCUS_RING}`}
              >
                {copy.calculator.save}
              </button>
            )}
            {onTryWhatIf && (
              <button
                type="button"
                onClick={onTryWhatIf}
                className={`rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] text-[var(--ui-text)] ${FOCUS_RING}`}
              >
                {copy.calculator.whatIf}
              </button>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
