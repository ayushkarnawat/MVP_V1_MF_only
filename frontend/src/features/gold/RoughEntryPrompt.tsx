import { formatGrams } from "../../lib/format";
import { goldCopy } from "./goldCopy";
import { goldAddCopy } from "./goldAddCopy";
import type { RoughPromptData } from "./goldAdd.types";

export interface RoughEntryPromptProps {
  prompt: RoughPromptData;
  fineGramsAdded: string;
  remainingFineGrams: string;
  onAnswer: (yes: boolean) => void;
  value?: boolean;
}

export function RoughEntryPrompt({
  prompt,
  fineGramsAdded,
  remainingFineGrams,
  onAnswer,
  value = true,
}: RoughEntryPromptProps) {
  const question = goldCopy.todoCopy.roughPrompt.replace("{grams}", prompt.fine_grams);
  const leftText = goldAddCopy.rough.left.replace("{grams}", formatGrams(remainingFineGrams));
  const reductionText = goldAddCopy.rough.reduction.replace("{grams}", formatGrams(fineGramsAdded));

  return (
    <div className="space-y-[var(--space-3)]">
      <div className="flex items-start gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-[var(--space-4)] py-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--warn-text)]">
        <svg
          aria-hidden="true"
          viewBox="0 0 16 16"
          fill="none"
          className="mt-[2px] h-4 w-4 shrink-0"
        >
          <path
            d="M8 2.2 14.2 13H1.8L8 2.2Z"
            stroke="currentColor"
            strokeWidth="1.4"
            strokeLinejoin="round"
          />
          <path
            d="M8 6.2v3.3M8 11.4h.01"
            stroke="currentColor"
            strokeWidth="1.4"
            strokeLinecap="round"
          />
        </svg>
        <span>{question}</span>
      </div>

      <div className="flex flex-wrap gap-[var(--space-2)]">
        <button
          type="button"
          aria-pressed={value}
          onClick={() => onAnswer(true)}
          className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
            value
              ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
              : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
          }`}
        >
          {`${goldAddCopy.rough.yes} ${leftText}`}
        </button>

        <button
          type="button"
          aria-pressed={!value}
          onClick={() => onAnswer(false)}
          className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
            !value
              ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
              : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
          }`}
        >
          {goldCopy.todoCopy.extraGold}
        </button>
      </div>

      <p
        data-testid="gd-rough-reduction"
        className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
      >
        {reductionText}
      </p>
    </div>
  );
}
