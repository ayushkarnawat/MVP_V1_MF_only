import { useId } from "react";
import { goldCopy } from "./goldCopy";
import { goldAddCopy } from "./goldAddCopy";
import type { GoldMember, GoldType } from "./goldAdd.types";

const TYPE_KEYS: readonly GoldType[] = ["sgb", "etf", "fund", "physical"];

export interface GoldTypeStepValue {
  gold_type?: GoldType | string;
  member_id?: string;
  held_in?: string;
  [key: string]: unknown;
}

export interface GoldTypeStepProps {
  members: GoldMember[];
  value: GoldTypeStepValue;
  onChange: (next: GoldTypeStepValue) => void;
}

export function GoldTypeStep({ members, value, onChange }: GoldTypeStepProps) {
  const baseId = useId();
  const ownerId = `${baseId}-owner`;
  const ownerHintId = `${baseId}-owner-hint`;
  const heldInId = `${baseId}-held-in`;
  const heldInHintId = `${baseId}-held-in-hint`;

  return (
    <section className="space-y-[var(--space-4)]">
      <div>
        <h5
          tabIndex={-1}
          className="font-[var(--font-display)] text-[length:var(--type-data-large-size)] font-bold text-[var(--ui-text)] focus:outline-none"
        >
          {goldAddCopy.type.title}
        </h5>
        <p className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldAddCopy.type.hint}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-[var(--space-3)] sm:grid-cols-4">
        {TYPE_KEYS.map((key) => {
          const selected = value.gold_type === key;
          const titleId = `${baseId}-type-title-${key}`;
          const descId = `${baseId}-type-desc-${key}`;
          return (
            <button
              key={key}
              type="button"
              aria-pressed={selected}
              aria-labelledby={titleId}
              aria-describedby={descId}
              onClick={() => onChange({ ...value, gold_type: key })}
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
                {goldCopy.types[key]}
              </span>
              <span
                id={descId}
                className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
              >
                {goldAddCopy.type.desc[key]}
              </span>
            </button>
          );
        })}
      </div>

      {(
        // A fund-of-funds still needs an owner; only the "Held in" choice is skipped because it is always a folio.
        <div className="grid grid-cols-1 gap-[var(--space-4)] pt-[var(--space-2)] sm:grid-cols-2">
          <div className="flex flex-col gap-[var(--space-1)]">
            <label
              htmlFor={ownerId}
              className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
            >
              {goldAddCopy.owner.label}
            </label>
            <div className="relative">
              <select
                id={ownerId}
                value={value.member_id ?? ""}
                aria-required="true"
                aria-describedby={ownerHintId}
                onChange={(e) => onChange({ ...value, member_id: e.target.value })}
                className="w-full appearance-none rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-[var(--space-2)] pl-[var(--space-3)] pr-[var(--space-8)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                <option value="" disabled hidden />
                {members.map((member) => (
                  <option key={member.id} value={member.id}>
                    {member.name}
                  </option>
                ))}
              </select>
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                fill="none"
                className="pointer-events-none absolute right-[var(--space-3)] top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--ui-text-muted)]"
              >
                <path
                  d="M4 6l4 4 4-4"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <p
              id={ownerHintId}
              className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldAddCopy.owner.hint}
            </p>
          </div>

          {value.gold_type === "physical" && (
          <div className="flex flex-col gap-[var(--space-1)]">
            <label
              htmlFor={heldInId}
              className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
            >
              {goldAddCopy.heldIn.label}
            </label>
            <div className="relative">
              <select
                id={heldInId}
                value={value.held_in ?? ""}
                aria-describedby={heldInHintId}
                onChange={(e) => onChange({ ...value, held_in: e.target.value })}
                className="w-full appearance-none rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-[var(--space-2)] pl-[var(--space-3)] pr-[var(--space-8)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                <option value="locker_home">{goldAddCopy.heldIn.lockerHome}</option>
              </select>
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                fill="none"
                className="pointer-events-none absolute right-[var(--space-3)] top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--ui-text-muted)]"
              >
                <path
                  d="M4 6l4 4 4-4"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <p
              id={heldInHintId}
              className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldAddCopy.heldIn.hint}
            </p>
          </div>
          )}
        </div>
      )}
    </section>
  );
}
