import { useId } from "react";
import { DatePicker } from "../../components/DatePicker";
import { formatGrams, formatRupees } from "../../lib/format";
import { goldPhysicalCopy } from "./goldPhysicalCopy";
import { goldAddCopy } from "./goldAddCopy";
import type { GoldMember } from "./goldAdd.types";

const COIN_BAR_WEIGHTS = ["1", "2", "5", "8", "10", "20", "50", "100"] as const;

const COST_KINDS = ["purchase", "estimated_from_rate", "gift_or_inheritance"] as const;

export interface PhysicalPiece {
  member_id: string;
  name: string;
  gross_weight_g: string;
  purity_code: string;
  form: string;
  cost_basis_kind: string;
  acquired_on: string | null;
  acquired_on_precision: string;
  amount: string | null;
}

export interface PhysicalPreview {
  holding?: {
    fine_grams?: string | null;
    value?: string | null;
    invested?: string | null;
  } | null;
  gross_weight_g?: string | null;
  estimated_cost?: string | null;
  estimated_cost_formula?: string | null;
}

const BOUGHT_YEARS = Array.from({ length: 77 }, (_, idx) => String(2026 - idx));

export interface PhysicalGoldStepProps {
  value: PhysicalPiece;
  members: GoldMember[];
  preview?: PhysicalPreview | null;
  onChange: (next: PhysicalPiece) => void;
}

const CHIP_BASE =
  "rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]";
const CHIP_ON = "bg-[var(--ui-text)] text-[var(--ui-page)]";
const CHIP_OFF =
  "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)] hover:border-[var(--ui-border-hover)]";

export function PhysicalGoldStep({
  value,
  members,
  preview,
  onChange,
}: PhysicalGoldStepProps) {
  const baseId = useId();
  const whatId = `${baseId}-what`;
  const weightId = `${baseId}-weight`;
  const weightHintId = `${baseId}-weight-hint`;
  const purityId = `${baseId}-purity`;
  const ownerId = `${baseId}-owner`;
  const nameId = `${baseId}-name`;
  const boughtId = `${baseId}-bought`;
  const boughtHintId = `${baseId}-bought-hint`;
  const dateId = `${baseId}-date`;
  const amountId = `${baseId}-amount`;

  const isCoinOrBar = value.form === "coin" || value.form === "bar";
  const selectedPurity = value.purity_code.toUpperCase();
  const fineGrams = preview?.holding?.fine_grams;
  const valueToday = preview?.holding?.value;
  const estimatedCost = preview?.estimated_cost ?? preview?.holding?.invested ?? null;
  const boughtYear = value.acquired_on ? value.acquired_on.slice(0, 4) : "";
  const nameLower = value.name.trim().toLowerCase();
  const matchedPreset = goldPhysicalCopy.physical.presets.find(
    (p) => p !== "Other" && nameLower.includes(p.toLowerCase()),
  );
  const yearOptions =
    boughtYear && !BOUGHT_YEARS.includes(boughtYear)
      ? [boughtYear, ...BOUGHT_YEARS]
      : BOUGHT_YEARS;

  return (
    <section className="space-y-[var(--space-4)]">
      <div className="flex flex-col gap-[var(--space-2)]">
        <span
          id={whatId}
          className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
        >
          {goldPhysicalCopy.physical.whatIsIt}
        </span>
        <div
          role="group"
          aria-labelledby={whatId}
          className="flex flex-wrap gap-[var(--space-2)]"
        >
          {goldPhysicalCopy.physical.presets.map((preset) => {
            const pressed = matchedPreset
              ? preset === matchedPreset
              : value.name === preset;
            return (
              <button
                key={preset}
                type="button"
                aria-pressed={pressed}
                onClick={() => onChange({ ...value, name: preset })}
                className={`${CHIP_BASE} ${pressed ? CHIP_ON : CHIP_OFF}`}
              >
                {preset}
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-[var(--space-3)] sm:grid-cols-2">
        <div className="flex flex-col gap-[var(--space-1)]">
          {isCoinOrBar ? (
            <>
              <span
                id={weightId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldPhysicalCopy.physical.weight}
              </span>
              <div
                role="group"
                aria-labelledby={weightId}
                className="flex flex-wrap gap-[var(--space-2)]"
              >
                {COIN_BAR_WEIGHTS.map((grams) => {
                  const pressed = value.gross_weight_g === grams;
                  return (
                    <button
                      key={grams}
                      type="button"
                      aria-pressed={pressed}
                      onClick={() => onChange({ ...value, gross_weight_g: grams })}
                      className={`${CHIP_BASE} ${pressed ? CHIP_ON : CHIP_OFF}`}
                    >
                      {`${grams} g`}
                    </button>
                  );
                })}
              </div>
            </>
          ) : (
            <>
              <label
                htmlFor={weightId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldPhysicalCopy.physical.weight}
              </label>
              <input
                id={weightId}
                type="text"
                inputMode="decimal"
                value={value.gross_weight_g}
                aria-describedby={weightHintId}
                onChange={(e) =>
                  onChange({ ...value, gross_weight_g: e.target.value })
                }
                className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              />
              <span
                id={weightHintId}
                className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
              >
                {goldPhysicalCopy.physical.weightHint}
              </span>
            </>
          )}
        </div>

        <div className="flex flex-col gap-[var(--space-1)]">
          <span
            id={purityId}
            className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
          >
            {goldPhysicalCopy.physical.purity}
          </span>
          <div
            role="group"
            aria-labelledby={purityId}
            className="flex flex-wrap gap-[var(--space-2)]"
          >
            {goldPhysicalCopy.physical.purityChips.map((chip) => {
              const pressed = selectedPurity === chip;
              return (
                <button
                  key={chip}
                  type="button"
                  aria-pressed={pressed}
                  onClick={() =>
                    onChange({ ...value, purity_code: chip.toLowerCase() })
                  }
                  className={`${CHIP_BASE} ${pressed ? CHIP_ON : CHIP_OFF}`}
                >
                  {chip}
                </button>
              );
            })}
          </div>
          <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {goldPhysicalCopy.physical.purityHint}
          </span>
        </div>

        <div className="flex flex-col gap-[var(--space-1)]">
          <label
            htmlFor={ownerId}
            className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
          >
            {goldPhysicalCopy.physical.owner}
          </label>
          <div className="relative">
            <select
              id={ownerId}
              value={value.member_id}
              onChange={(e) => onChange({ ...value, member_id: e.target.value })}
              className="w-full appearance-none rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-[var(--space-2)] pl-[var(--space-3)] pr-[var(--space-8)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {members.map((member) => (
                <option key={member.id} value={member.id}>
                  {member.name}
                </option>
              ))}
            </select>
            <svg
              aria-hidden="true"
              viewBox="0 0 16 16"
              className="pointer-events-none absolute right-[var(--space-3)] top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--ui-text-muted)]"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.75"
            >
              <path d="M4 6l4 4 4-4" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
        </div>

        <div className="flex flex-col gap-[var(--space-1)]">
          <label
            htmlFor={nameId}
            className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
          >
            {goldPhysicalCopy.physical.name}
          </label>
          <input
            id={nameId}
            type="text"
            value={value.name}
            onChange={(e) => onChange({ ...value, name: e.target.value })}
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          />
        </div>
      </div>

      <div className="space-y-[var(--space-2)] pt-[var(--space-1)]">
        <h5 className="font-[var(--font-display)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]">
          {goldPhysicalCopy.physical.costTitle}
        </h5>
        <div className="grid grid-cols-1 gap-[var(--space-3)] sm:grid-cols-3">
          {goldPhysicalCopy.physical.costOptions.map((option, index) => {
            const kind = COST_KINDS[index];
            const selected = value.cost_basis_kind === kind;
            const titleId = `${baseId}-cost-title-${kind}`;
            const descId = `${baseId}-cost-desc-${kind}`;
            return (
              <button
                key={kind}
                type="button"
                aria-pressed={selected}
                aria-labelledby={titleId}
                aria-describedby={descId}
                onClick={() => onChange({ ...value, cost_basis_kind: kind })}
                className={`flex flex-col items-start rounded-[var(--radius-md)] border p-[var(--space-4)] text-left transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                  selected
                    ? "border-[var(--pos)] bg-[var(--pos-bg)]"
                    : "border-[var(--ui-border)] bg-[var(--ui-elevated)] hover:border-[var(--ui-border-hover)]"
                }`}
              >
                <span
                  id={titleId}
                  className="font-[var(--font-body)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]"
                >
                  {option.title}
                </span>
                <span
                  id={descId}
                  className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
                >
                  {option.hint}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {value.cost_basis_kind === "estimated_from_rate" && (
        <div className="grid grid-cols-1 gap-[var(--space-3)] sm:grid-cols-2">
          <div className="flex flex-col gap-[var(--space-1)]">
            <label
              htmlFor={boughtId}
              className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
            >
              {goldPhysicalCopy.physical.boughtAround}
            </label>
            <div className="relative">
              <select
                id={boughtId}
                value={boughtYear}
                aria-describedby={boughtHintId}
                onChange={(e) => {
                  const year = e.target.value.trim();
                  onChange({
                    ...value,
                    acquired_on: year ? `${year}-01-01` : null,
                    acquired_on_precision: "year",
                  });
                }}
                className="w-full appearance-none rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-[var(--space-2)] pl-[var(--space-3)] pr-[var(--space-8)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                <option value="">{goldPhysicalCopy.physical.selectYear}</option>
                {yearOptions.map((year) => (
                  <option key={year} value={year}>
                    {year}
                  </option>
                ))}
              </select>
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                className="pointer-events-none absolute right-[var(--space-3)] top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--ui-text-muted)]"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.75"
              >
                <path d="M4 6l4 4 4-4" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <span
              id={boughtHintId}
              className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldPhysicalCopy.physical.boughtHint}
            </span>
          </div>
          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <span className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]">
                {goldPhysicalCopy.physical.estimatedCost}
              </span>
              <span
                aria-hidden="true"
                className="rounded-full bg-[var(--pos-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--pos-text)]"
              >
                {goldAddCopy.auto}
              </span>
            </div>
            <div className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] tabular-nums text-[var(--ui-text)]">
              {estimatedCost != null
                ? `~ ${formatRupees(estimatedCost)}`
                : goldAddCopy.dash}
            </div>
            {preview?.estimated_cost_formula && (
              <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {preview.estimated_cost_formula}
              </span>
            )}
          </div>
        </div>
      )}

      {(value.cost_basis_kind === "purchase" || value.cost_basis_kind === "gift_or_inheritance") && (
        <div className="grid grid-cols-1 gap-[var(--space-3)] sm:grid-cols-2">
          <div className="flex flex-col gap-[var(--space-1)]">
            <label
              htmlFor={dateId}
              className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
            >
              {goldAddCopy.purchase.date}
            </label>
            <DatePicker
              id={dateId}
              value={value.acquired_on ?? ""}
              onChange={(nextIso) =>
                onChange({
                  ...value,
                  acquired_on: nextIso || null,
                  acquired_on_precision: "day",
                })
              }
              className="w-full rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>
          {value.cost_basis_kind === "purchase" && (
            <div className="flex flex-col gap-[var(--space-1)]">
              <label
                htmlFor={amountId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.purchase.amount}
              </label>
              {/* Decimal string end to end: never parsed to a number. */}
              <input
                id={amountId}
                type="text"
                inputMode="decimal"
                value={value.amount ?? ""}
                onChange={(e) => onChange({ ...value, amount: e.target.value.trim() || null })}
                className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              />
            </div>
          )}
        </div>
      )}

      {fineGrams != null && valueToday != null && (
        <div className="flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] bg-[var(--pos-bg)] px-[var(--space-4)] py-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--pos-text)]">
          <svg
            aria-hidden="true"
            viewBox="0 0 16 16"
            className="h-4 w-4 shrink-0"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <path d="M3.5 8.5L6.5 11.5L12.5 4.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>
            <span>{goldPhysicalCopy.physical.fineGold} </span>
            <strong data-testid="gd-physical-fine-grams">
              {formatGrams(fineGrams)}
            </strong>
            <span> {goldPhysicalCopy.physical.valueToday} </span>
            <strong data-testid="gd-physical-value">
              {formatRupees(valueToday)}
            </strong>
            {value.cost_basis_kind === "estimated_from_rate" && (
              <span>{`. ${goldPhysicalCopy.physical.estimateNote}`}</span>
            )}
          </span>
        </div>
      )}
    </section>
  );
}
