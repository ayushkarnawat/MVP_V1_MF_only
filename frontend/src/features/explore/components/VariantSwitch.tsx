import { useId, useRef } from "react";
import type { KeyboardEvent } from "react";
import { exploreCopy as copy } from "../exploreCopy";
import type { Variant, VariantSwitchProps } from "./VariantSwitch.props";

type Plan = Exclude<Variant["plan"], null>;
type Option = Variant["option"];

const PLAN_ORDER: readonly Plan[] = ["direct", "regular"];
const OPTION_ORDER: readonly Option[] = ["growth", "idcw_payout", "idcw_reinvest", "bonus", "other"];
const UNRANKED_OPTIONS: ReadonlySet<Option> = new Set(["idcw_payout", "idcw_reinvest", "bonus"]);

function planLabel(plan: Plan): string {
  return plan === "direct" ? copy.variant.direct : copy.variant.regular;
}

function optionLabel(option: Option): string {
  switch (option) {
    case "growth":
      return copy.variant.growth;
    case "idcw_payout":
      return copy.variant.idcwPayout;
    case "idcw_reinvest":
      return copy.variant.idcwReinvest;
    case "bonus":
      return copy.variant.bonus;
    case "other":
      return copy.variant.other;
  }
}

function pickByPlan(variants: readonly Variant[], targetPlan: Plan, preferredOption: Option | undefined): Variant | undefined {
  const candidates = variants.filter(v => v.plan === targetPlan);
  if (candidates.length === 0) return undefined;
  if (preferredOption) {
    const exact = candidates.find(v => v.option === preferredOption);
    if (exact) return exact;
  }
  for (const option of OPTION_ORDER) {
    const match = candidates.find(v => v.option === option);
    if (match) return match;
  }
  return candidates[0];
}

function pickByOption(variants: readonly Variant[], targetOption: Option, preferredPlan: Plan | null | undefined): Variant | undefined {
  const candidates = variants.filter(v => v.option === targetOption);
  if (candidates.length === 0) return undefined;
  if (preferredPlan !== undefined) {
    const exact = candidates.find(v => v.plan === preferredPlan);
    if (exact) return exact;
  }
  for (const plan of PLAN_ORDER) {
    const match = candidates.find(v => v.plan === plan);
    if (match) return match;
  }
  return candidates[0];
}

export function VariantSwitch({ variants, current, onSelect }: VariantSwitchProps) {
  const planLabelId = useId();
  const optionLabelId = useId();
  // One ref per radio so an arrow-key move can put focus on the radio it just selected.
  const radioRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  if (variants.length === 0) {
    return null;
  }

  const currentVariant = variants.find(v => v.scheme_id === current);
  const availablePlans = PLAN_ORDER.filter(plan => variants.some(v => v.plan === plan));
  const availableOptions = OPTION_ORDER.filter(option => variants.some(v => v.option === option));
  // Name every held plan: a family can hold both Direct and Regular.
  const heldPlans = PLAN_ORDER.filter(plan => variants.some(v => v.held && v.plan === plan));

  // The plan switch is only live when there is a plan to move to. A null-plan page has no selected
  // plan, so a single known plan is still a destination from there.
  const hasOtherPlan = availablePlans.some(plan => plan !== currentVariant?.plan);
  const planDisabled = variants.length < 2 || !hasOtherPlan;
  const optionDisabled = availableOptions.length <= 1;
  const showUnrankedNote = currentVariant !== undefined &&
    (UNRANKED_OPTIONS.has(currentVariant.option) || currentVariant.option === "other");

  function selectPlan(plan: Plan) {
    if (planDisabled || currentVariant?.plan === plan) return;
    const next = pickByPlan(variants, plan, currentVariant?.option);
    if (next && next.scheme_id !== current) {
      onSelect(next.scheme_id);
    }
  }

  function selectOption(option: Option) {
    if (optionDisabled || currentVariant?.option === option) return;
    const next = pickByOption(variants, option, currentVariant?.plan);
    if (next && next.scheme_id !== current) {
      onSelect(next.scheme_id);
    }
  }

  function handleRadioGroupKeyDown<T extends string>(
    event: KeyboardEvent<HTMLDivElement>,
    group: string,
    items: readonly T[],
    selected: T | undefined,
    disabled: boolean,
    onPick: (item: T) => void,
  ) {
    if (disabled || items.length <= 1) return;
    if (event.key !== "ArrowRight" && event.key !== "ArrowDown" && event.key !== "ArrowLeft" && event.key !== "ArrowUp") {
      return;
    }
    event.preventDefault();
    const currentIndex = selected !== undefined ? items.indexOf(selected) : -1;
    const delta = event.key === "ArrowRight" || event.key === "ArrowDown" ? 1 : -1;
    const nextIndex = currentIndex === -1
      ? (delta > 0 ? 0 : items.length - 1)
      : (currentIndex + delta + items.length) % items.length;
    onPick(items[nextIndex]);
    radioRefs.current[`${group}:${items[nextIndex]}`]?.focus();
  }

  // Roving tabindex: only the checked radio is in the tab order (the first one when none is checked).
  function radioTabIndex<T>(items: readonly T[], selected: T | undefined, item: T): 0 | -1 {
    const tabStop = selected !== undefined && items.includes(selected) ? selected : items[0];
    return item === tabStop ? 0 : -1;
  }

  return (
    <section
      data-testid="ex-variant-switch"
      style={{
        background: "var(--ui-elevated)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        boxShadow: "var(--shadow-sm)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "var(--space-3)",
          marginBottom: "var(--space-3)",
        }}
      >
        <h3
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            // Same heading token as SectionUnavailable so the two cards read alike.
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {copy.variant.title}
        </h3>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.variant.count.replace("{count}", String(variants.length))}
        </span>
      </div>

      <div
        style={{
          display: "flex",
          gap: "var(--space-6)",
          flexWrap: "wrap",
          alignItems: "flex-start",
        }}
      >
        {availablePlans.length > 0 && (
          <div>
            <div
              id={planLabelId}
              style={{
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
                marginBottom: "var(--space-1)",
              }}
            >
              {copy.variant.plan}
            </div>
            <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: "var(--space-2)" }}>
              <div
                role="radiogroup"
                data-testid="ex-variant-plan"
                aria-labelledby={planLabelId}
                aria-disabled={planDisabled ? "true" : undefined}
                onKeyDown={e => handleRadioGroupKeyDown(e, "plan", availablePlans, currentVariant?.plan ?? undefined, planDisabled, selectPlan)}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  background: "var(--ui-card)",
                  padding: "var(--space-1)",
                  borderRadius: "999px",
                  gap: "var(--space-1)",
                }}
              >
                {availablePlans.map(plan => {
                  const selected = currentVariant?.plan === plan;
                  return (
                    <button
                      key={plan}
                      ref={node => { radioRefs.current[`plan:${plan}`] = node; }}
                      type="button"
                      role="radio"
                      tabIndex={radioTabIndex(availablePlans, currentVariant?.plan ?? undefined, plan)}
                      aria-checked={selected}
                      aria-disabled={planDisabled ? "true" : undefined}
                      onClick={() => selectPlan(plan)}
                      className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
                      style={{
                        border: "none",
                        borderRadius: "999px",
                        padding: "var(--space-1) var(--space-3)",
                        fontFamily: "var(--font-body)",
                        fontSize: "var(--type-caption-size)",
                        lineHeight: "var(--type-caption-line-height)",
                        fontWeight: selected ? "var(--type-body-medium-weight)" : "var(--type-caption-weight)",
                        background: selected ? "var(--ui-elevated)" : "transparent",
                        color: selected ? "var(--ui-text)" : "var(--ui-text-muted)",
                        boxShadow: selected ? "var(--shadow-sm)" : "none",
                        cursor: planDisabled ? "default" : "pointer",
                      }}
                    >
                      {planLabel(plan)}
                    </button>
                  );
                })}
              </div>

              {heldPlans.length > 0 && (
                <span
                  data-testid="ex-variant-held-note"
                  style={{ display: "inline-flex", alignItems: "center", flexWrap: "wrap", gap: "var(--space-1)" }}
                >
                  {heldPlans.map(plan => (
                    <span
                      key={plan}
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        background: "var(--pos-bg)",
                        color: "var(--pos-text)",
                        fontSize: "var(--type-caption-size)",
                        lineHeight: "var(--type-caption-line-height)",
                        fontWeight: "var(--type-body-medium-weight)",
                        padding: "var(--space-1) var(--space-2)",
                        borderRadius: "999px",
                      }}
                    >
                      {copy.variant.held.replace("{plan}", planLabel(plan))}
                    </span>
                  ))}
                </span>
              )}
            </div>
          </div>
        )}

        <div>
          <div
            id={optionLabelId}
            style={{
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
              marginBottom: "var(--space-1)",
            }}
          >
            {copy.variant.option}
          </div>
          <div
            role="radiogroup"
            data-testid="ex-variant-option"
            aria-labelledby={optionLabelId}
            aria-disabled={optionDisabled ? "true" : undefined}
            onKeyDown={e => handleRadioGroupKeyDown(e, "option", availableOptions, currentVariant?.option, optionDisabled, selectOption)}
            style={{
              display: "inline-flex",
              alignItems: "center",
              background: "var(--ui-card)",
              padding: "var(--space-1)",
              borderRadius: "999px",
              gap: "var(--space-1)",
            }}
          >
            {availableOptions.map(option => {
              const selected = currentVariant?.option === option;
              return (
                <button
                  key={option}
                  ref={node => { radioRefs.current[`option:${option}`] = node; }}
                  type="button"
                  role="radio"
                  tabIndex={radioTabIndex(availableOptions, currentVariant?.option, option)}
                  aria-checked={selected}
                  aria-disabled={optionDisabled ? "true" : undefined}
                  onClick={() => selectOption(option)}
                  className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
                  style={{
                    border: "none",
                    borderRadius: "999px",
                    padding: "var(--space-1) var(--space-3)",
                    fontFamily: "var(--font-body)",
                    fontSize: "var(--type-caption-size)",
                    lineHeight: "var(--type-caption-line-height)",
                    fontWeight: selected ? "var(--type-body-medium-weight)" : "var(--type-caption-weight)",
                    background: selected ? "var(--ui-elevated)" : "transparent",
                    color: selected ? "var(--ui-text)" : "var(--ui-text-muted)",
                    boxShadow: selected ? "var(--shadow-sm)" : "none",
                    cursor: optionDisabled ? "default" : "pointer",
                  }}
                >
                  {optionLabel(option)}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {showUnrankedNote && (
        <p
          data-testid="ex-variant-unranked-note"
          style={{
            marginTop: "var(--space-2)",
            marginBottom: 0,
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {currentVariant?.option === "other" ? copy.variant.otherUnranked : copy.variant.unranked}
        </p>
      )}
    </section>
  );
}
