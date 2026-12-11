import { useId, useState } from "react";
import { Button } from "../../components/Button";
import { formatArea, formatPercent, formatRupees } from "../../lib/format";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateRrReminderCopy as copy } from "./realEstateRrReminderCopy";

export interface ReadyReckonerTypedInputs {
  rate: string;
  unit: "sqm";
  area_basis: "built_up" | "carpet";
  year: number;
  zone_label: string;
  area: string;
}

export interface ReadyReckonerTypedResult {
  rr_source: string;
  value: string;
  difference_percent: string;
  label: string;
}

export interface ReadyReckonerTypedProps {
  mode: "typed";
  initialInputs: ReadyReckonerTypedInputs;
  result: ReadyReckonerTypedResult;
  currentValue: string;
  onCalculate: (inputs: ReadyReckonerTypedInputs) => void;
  onUse: (payload: { value: string; source: "ready_reckoner" }) => void;
}

export interface ReadyReckonerDelhiResult {
  label: string;
  disclaimer: string;
  rate: string;
  unit: string;
  area_basis: string;
  reference_value: string;
  difference_pct: string;
  source_url: string;
  source_note: string | null;
  zone_ref: string | null;
  categories: string[];
}

export interface ReadyReckonerDelhiProps {
  mode: "delhi";
  pin: string;
  category: string;
  categories: string[];
  result: ReadyReckonerDelhiResult;
  currentValue: string;
  use?: string;
  area?: string;
  onCategoryChange: (letter: string) => void;
  onUse?: (payload: { value: string; source: "ready_reckoner" }) => void;
}

export type ReadyReckonerCardProps = ReadyReckonerTypedProps | ReadyReckonerDelhiProps;

const STATE_PORTAL_LINKS = [
  { label: copy.rr.links[0], href: "https://igrmaharashtra.gov.in/Home/asr_about" },
  { label: copy.rr.links[1], href: "https://kaveri.karnataka.gov.in/" },
  { label: copy.rr.links[2], href: "https://tnreginet.gov.in/" },
  { label: copy.rr.links[3], href: "https://revenue.delhi.gov.in/" },
  { label: copy.rr.links[4], href: null },
] as const;

const BADGE_OUTLINED_CLASS =
  "inline-flex items-center whitespace-nowrap rounded-full bg-transparent px-2.5 py-0.5 font-heading text-xs font-bold text-[var(--ui-text-muted)] ring-1 ring-inset ring-[var(--ui-border)]";

const BADGE_AUTO_CLASS =
  "inline-flex items-center whitespace-nowrap rounded-full bg-[var(--pos-bg)] px-2 py-0.5 font-heading text-xs font-bold text-[var(--pos-text)]";

const PANEL_CLASS =
  "rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4";

const FIELD_BOX_CLASS =
  "flex items-center gap-2 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-sm text-[var(--ui-text)]";

const FIELD_AUTO_BOX_CLASS =
  "flex items-center justify-between gap-2 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-3 py-2 text-sm text-[var(--pos-text)]";

const FOCUS_RING_CLASS =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)]";

export function ReadyReckonerCard(props: ReadyReckonerCardProps) {
  const rateId = useId();
  const rateHintId = useId();
  const yearZoneId = useId();
  const areaBasisId = useId();
  const areaBasisHintId = useId();
  const areaId = useId();
  const pinId = useId();
  const categoryId = useId();
  const categoryHintId = useId();
  const delhiUseId = useId();
  const delhiAreaId = useId();

  const [typedInputs, setTypedInputs] = useState<ReadyReckonerTypedInputs>(
    props.mode === "typed"
      ? props.initialInputs
      : { rate: "", unit: "sqm", area_basis: "built_up", year: 0, zone_label: "", area: "" },
  );

  if (props.mode === "delhi") {
    const { pin, category, categories, result, currentValue, use, area, onCategoryChange } = props;
    return (
      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-end">
          <span className={BADGE_OUTLINED_CLASS}>{realEstateCopy.referenceOnly}</span>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-[1.5fr_1fr]">
          <section className={PANEL_CLASS}>
            <h6 className="mb-3 font-heading text-sm font-semibold text-[var(--ui-text)]">
              {copy.delhi.pick}
            </h6>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <label htmlFor={pinId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                  {copy.delhi.pin}
                </label>
                <div className={FIELD_AUTO_BOX_CLASS}>
                  <input
                    id={pinId}
                    type="text"
                    readOnly
                    value={pin}
                    className={`w-full bg-transparent text-sm font-medium text-[var(--pos-text)] ${FOCUS_RING_CLASS}`}
                  />
                  <span className={BADGE_AUTO_CLASS}>{copy.rr.auto}</span>
                </div>
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor={categoryId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                  {copy.delhi.category}
                </label>
                <div className={FIELD_BOX_CLASS}>
                  <select
                    id={categoryId}
                    value={category}
                    aria-describedby={categoryHintId}
                    onChange={(e) => onCategoryChange(e.target.value)}
                    className={`w-full bg-transparent text-sm text-[var(--ui-text)] ${FOCUS_RING_CLASS}`}
                  >
                    {categories.map((letter) => (
                      <option key={letter} value={letter}>
                        {copy.delhi.categoryOption.replace("{letter}", letter)}
                      </option>
                    ))}
                  </select>
                </div>
                <p id={categoryHintId} className="text-xs text-[var(--ui-text-muted)]">
                  {copy.delhi.categoryHint}
                </p>
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor={delhiUseId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                  {copy.delhi.use}
                </label>
                <div className={FIELD_AUTO_BOX_CLASS}>
                  <input
                    id={delhiUseId}
                    type="text"
                    readOnly
                    value={use ?? copy.delhi.residential}
                    className={`w-full bg-transparent text-sm font-medium text-[var(--pos-text)] ${FOCUS_RING_CLASS}`}
                  />
                  <span className={BADGE_AUTO_CLASS}>{copy.rr.auto}</span>
                </div>
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor={delhiAreaId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                  {copy.rr.areaOnBasis}
                </label>
                <div className={FIELD_AUTO_BOX_CLASS}>
                  <input
                    id={delhiAreaId}
                    type="text"
                    readOnly
                    value={area ? formatArea(area, "sq_m") : "—"}
                    className={`w-full bg-transparent text-sm font-medium text-[var(--pos-text)] ${FOCUS_RING_CLASS}`}
                  />
                  <span className={BADGE_AUTO_CLASS}>{copy.rr.auto}</span>
                </div>
              </div>
            </div>
          </section>

          <section className={PANEL_CLASS}>
            <h6 className="mb-3 flex flex-wrap items-baseline gap-2 font-heading text-sm font-semibold text-[var(--ui-text)]">
              <span>{copy.rr.result}</span>
              <span className="text-xs font-normal text-[var(--ui-text-muted)]">
                {realEstateCopy.referenceExplanation}
              </span>
            </h6>
            <dl className="flex flex-col divide-y divide-[var(--ui-divider)] text-xs">
              <div className="flex items-center justify-between gap-2 py-1.5">
                <dt className="text-[var(--ui-text-muted)]">{copy.delhi.rate}</dt>
                <dd
                  data-testid="re-rr-rate"
                  className="flex flex-wrap items-center gap-1.5 font-semibold text-[var(--ui-text)]"
                >
                  <span>
                    {formatRupees(result.rate)} {copy.rr.perSqm}
                  </span>
                  {result.source_note != null && (
                    <span className={BADGE_OUTLINED_CLASS}>{copy.delhi.illustrative}</span>
                  )}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-1.5">
                <dt className="text-[var(--ui-text-muted)]">{copy.rr.value}</dt>
                <dd data-testid="re-rr-value" className="font-semibold text-[var(--ui-text)]">
                  {formatRupees(result.reference_value)}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-1.5">
                <dt className="text-[var(--ui-text-muted)]">{copy.rr.yourValue}</dt>
                <dd className="font-semibold text-[var(--ui-text)]">
                  {formatRupees(currentValue)}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-1.5">
                <dt className="text-[var(--ui-text-muted)]">{copy.rr.difference}</dt>
                <dd className="font-semibold text-[var(--ui-text)]">
                  {formatPercent(result.difference_pct)}
                </dd>
              </div>
            </dl>
          </section>
        </div>

        <p className="text-xs text-[var(--ui-text-muted)]">{copy.delhi.footer}</p>
      </div>
    );
  }

  const { result, currentValue, onCalculate, onUse } = props;
  const showIllustrativeHint = result.rr_source === "placeholder";

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-end">
        <span className={BADGE_OUTLINED_CLASS}>{realEstateCopy.referenceOnly}</span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-[1.5fr_1fr]">
        <section className={PANEL_CLASS}>
          <h6 className="mb-3 font-heading text-sm font-semibold text-[var(--ui-text)]">
            {copy.rr.inputs}
          </h6>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <label htmlFor={rateId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                {copy.rr.rate}
              </label>
              <div className={FIELD_BOX_CLASS}>
                <span aria-hidden="true" className="text-[var(--ui-text-muted)]">
                  ₹
                </span>
                <input
                  id={rateId}
                  type="text"
                  inputMode="decimal"
                  aria-describedby={showIllustrativeHint ? rateHintId : undefined}
                  value={typedInputs.rate}
                  onChange={(e) => {
                    const next = { ...typedInputs, rate: e.target.value };
                    setTypedInputs(next);
                    onCalculate(next);
                  }}
                  className={`min-w-0 flex-1 bg-transparent text-sm text-[var(--ui-text)] ${FOCUS_RING_CLASS}`}
                />
                <span className="whitespace-nowrap text-xs text-[var(--ui-text-muted)]">
                  {copy.rr.perSqm}
                </span>
              </div>
              {showIllustrativeHint && (
                <p id={rateHintId} className="text-xs text-[var(--ui-text-muted)]">
                  {copy.rr.illustrativeRate}
                </p>
              )}
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor={yearZoneId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                {copy.rr.yearZone}
              </label>
              <div className={FIELD_BOX_CLASS}>
                <input
                  id={yearZoneId}
                  type="text"
                  readOnly
                  value={`${typedInputs.year} · ${typedInputs.zone_label}`}
                  className={`w-full bg-transparent text-sm text-[var(--ui-text)] ${FOCUS_RING_CLASS}`}
                />
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor={areaBasisId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                {copy.rr.areaBasis}
              </label>
              <div className={FIELD_BOX_CLASS}>
                <select
                  id={areaBasisId}
                  value={typedInputs.area_basis}
                  aria-describedby={areaBasisHintId}
                  onChange={(e) => {
                    const nextBasis = e.target.value as "built_up" | "carpet";
                    const next = { ...typedInputs, area_basis: nextBasis };
                    setTypedInputs(next);
                    onCalculate(next);
                  }}
                  className={`w-full bg-transparent text-sm text-[var(--ui-text)] ${FOCUS_RING_CLASS}`}
                >
                  <option value="built_up">{copy.rr.builtUp}</option>
                  <option value="carpet">{copy.rr.carpet}</option>
                </select>
              </div>
              <p id={areaBasisHintId} className="text-xs text-[var(--ui-text-muted)]">
                {copy.rr.basisHint}
              </p>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor={areaId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                {copy.rr.areaOnBasis}
              </label>
              <div className={FIELD_AUTO_BOX_CLASS}>
                <input
                  id={areaId}
                  type="text"
                  readOnly
                  value={formatArea(typedInputs.area, "sq_m")}
                  className={`w-full bg-transparent text-sm font-medium text-[var(--pos-text)] ${FOCUS_RING_CLASS}`}
                />
                <span className={BADGE_AUTO_CLASS}>{copy.rr.auto}</span>
              </div>
            </div>
          </div>
        </section>

        <section className={PANEL_CLASS}>
          <h6 className="mb-3 flex flex-wrap items-baseline gap-2 font-heading text-sm font-semibold text-[var(--ui-text)]">
            <span>{copy.rr.result}</span>
            <span className="text-xs font-normal text-[var(--ui-text-muted)]">
              {realEstateCopy.referenceExplanation}
            </span>
          </h6>
          <dl className="flex flex-col divide-y divide-[var(--ui-divider)] text-xs">
            <div className="flex items-center justify-between gap-2 py-1.5">
              <dt className="text-[var(--ui-text-muted)]">{copy.rr.value}</dt>
              <dd data-testid="re-rr-value" className="font-semibold text-[var(--ui-text)]">
                {formatRupees(result.value)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2 py-1.5">
              <dt className="text-[var(--ui-text-muted)]">{copy.rr.yourValue}</dt>
              <dd className="font-semibold text-[var(--ui-text)]">
                {formatRupees(currentValue)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2 py-1.5">
              <dt className="text-[var(--ui-text-muted)]">{copy.rr.difference}</dt>
              <dd data-testid="re-rr-difference" className="font-semibold text-[var(--ui-text)]">
                {formatPercent(result.difference_percent, { digits: 2 })}
              </dd>
            </div>
          </dl>
          <div className="mt-2">
            <Button
              variant="secondary"
              size="sm"
              type="button"
              onClick={() => onUse({ value: result.value, source: "ready_reckoner" })}
            >
              {copy.rr.use}
            </Button>
          </div>
        </section>
      </div>

      <section className={PANEL_CLASS}>
        <h6 className="mb-2 font-heading text-sm font-semibold text-[var(--ui-text)]">
          {copy.rr.find}
        </h6>
        <div className="flex flex-wrap gap-2">
          {STATE_PORTAL_LINKS.map((link) =>
            link.href ? (
              <a
                key={link.label}
                href={link.href}
                target="_blank"
                rel="noopener noreferrer"
                className={`inline-flex items-center rounded-full border border-[var(--ui-border)] bg-[var(--ui-card)] px-3 py-1 text-xs font-medium text-[var(--ui-text)] hover:border-[var(--ui-border-hover)] ${FOCUS_RING_CLASS}`}
              >
                {link.label}
              </a>
            ) : (
              <span
                key={link.label}
                className="inline-flex items-center rounded-full border border-[var(--ui-border)] bg-[var(--ui-card)] px-3 py-1 text-xs font-medium text-[var(--ui-text)]"
              >
                {link.label}
              </span>
            ),
          )}
        </div>
        <p className="mt-1.5 text-xs text-[var(--ui-text-muted)]">{copy.rr.findHint}</p>
      </section>
    </div>
  );
}
