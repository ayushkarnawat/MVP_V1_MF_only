import { useState } from "react";
import { Button } from "../../components/Button";
import { goldPhysicalCopy } from "./goldPhysicalCopy";

interface BandMeta {
  key: string;
  previewGrams: string;
}

const BAND_META: Record<string, BandMeta> = {
  "Under 50 g": { key: "Under 50 g", previewGrams: "25" },
  "50–100 g": { key: "50 to 100 g", previewGrams: "75" },
  "100–250 g": { key: "100 to 250 g", previewGrams: "175" },
  "250–500 g": { key: "250 to 500 g", previewGrams: "375" },
  "500 g+": { key: "500 g+", previewGrams: "600" },
};

const WEIGHT_CHIPS = ["1", "2", "5", "8", "10", "20", "50", "100"] as const;

type Selection =
  | { kind: "none" }
  | { kind: "typeNumber" }
  | { kind: "band"; label: string; key: string; previewGrams: string }
  | { kind: "weight"; grams: string };

export interface QuickCaptureProps {
  memberId: string;
  onSubmit: (payload: { member_id: string; grams: string }) => void;
  onSkip: () => void;
}

const CHIP_BASE =
  "rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]";
const CHIP_ON = "bg-[var(--ui-text)] text-[var(--ui-page)]";
const CHIP_OFF =
  "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)] hover:border-[var(--ui-border-hover)]";

export function QuickCapture({ memberId, onSubmit, onSkip }: QuickCaptureProps) {
  const [selection, setSelection] = useState<Selection | null>(null);

  const previewGrams =
    selection?.kind === "band"
      ? selection.previewGrams
      : selection?.kind === "weight"
        ? selection.grams
        : null;

  const handleSubmit = () => {
    if (selection?.kind === "band") {
      onSubmit({ member_id: memberId, grams: selection.key });
    } else if (selection?.kind === "weight") {
      onSubmit({ member_id: memberId, grams: selection.grams });
    }
  };

  return (
    <section className="space-y-[var(--space-4)]">
      <div>
        <h5 className="font-[var(--font-display)] text-[length:var(--type-data-large-size)] font-bold text-[var(--ui-text)]">
          {goldPhysicalCopy.capture.heading}
        </h5>
        <p className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldPhysicalCopy.capture.hint}
        </p>
      </div>

      <div className="space-y-[var(--space-3)] rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
        <div className="flex flex-wrap items-baseline justify-between gap-[var(--space-2)]">
          <h6 className="font-[var(--font-display)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]">
            {goldPhysicalCopy.capture.question}
          </h6>
          <span className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text-muted)]">
            {goldPhysicalCopy.capture.kinds}
          </span>
        </div>

        <div className="flex flex-wrap gap-[var(--space-2)]">
          <button
            type="button"
            aria-pressed={selection?.kind === "none"}
            onClick={() => setSelection({ kind: "none" })}
            className={`${CHIP_BASE} ${selection?.kind === "none" ? CHIP_ON : CHIP_OFF}`}
          >
            {goldPhysicalCopy.capture.none}
          </button>

          {goldPhysicalCopy.capture.bands.map((label) => {
            const pressed =
              selection?.kind === "band" && selection.label === label;
            const meta = BAND_META[label];
            return (
              <button
                key={label}
                type="button"
                aria-pressed={pressed}
                onClick={() =>
                  setSelection({
                    kind: "band",
                    label,
                    key: meta.key,
                    previewGrams: meta.previewGrams,
                  })
                }
                className={`${CHIP_BASE} ${pressed ? CHIP_ON : CHIP_OFF}`}
              >
                {label}
              </button>
            );
          })}

          <button
            type="button"
            aria-pressed={selection?.kind === "typeNumber"}
            onClick={() => setSelection({ kind: "typeNumber" })}
            className={`${CHIP_BASE} ${selection?.kind === "typeNumber" ? CHIP_ON : CHIP_OFF}`}
          >
            {goldPhysicalCopy.capture.typeNumber}
          </button>
        </div>

        <div className="flex flex-wrap gap-[var(--space-2)]">
          {WEIGHT_CHIPS.map((grams) => {
            const pressed =
              selection?.kind === "weight" && selection.grams === grams;
            return (
              <button
                key={grams}
                type="button"
                aria-pressed={pressed}
                onClick={() => setSelection({ kind: "weight", grams })}
                className={`${CHIP_BASE} ${pressed ? CHIP_ON : CHIP_OFF}`}
              >
                {goldPhysicalCopy.capture.gramsChip.replace("{n}", grams)}
              </button>
            );
          })}
        </div>

        {previewGrams !== null && (
          <p
            data-testid="gd-capture-preview"
            aria-live="polite"
            className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
          >
            {goldPhysicalCopy.capture.saved.replace("{grams}", previewGrams)}
          </p>
        )}
      </div>

      <div className="flex items-center justify-between">
        <Button type="button" variant="secondary" onClick={onSkip}>
          {goldPhysicalCopy.capture.skip}
        </Button>
        <Button type="button" variant="primary" onClick={handleSubmit}>
          {goldPhysicalCopy.capture.add}
        </Button>
      </div>
    </section>
  );
}
