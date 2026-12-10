import { goldCopy } from "./goldCopy";

export function GoldDisclaimer() {
  return (
    <p className="text-[length:var(--type-caption-size)] leading-relaxed text-[var(--ui-text-muted)]">
      {goldCopy.disclaimer}
    </p>
  );
}
