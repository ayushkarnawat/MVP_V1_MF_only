import { goldCopy } from "./goldCopy";

export function GoldDisclaimer() {
  return (
    <p className="max-w-3xl border-t border-[var(--ui-divider)] pt-3 text-[length:var(--type-caption-size)] leading-relaxed text-[var(--ui-text-muted)]">
      {goldCopy.disclaimer}
    </p>
  );
}
