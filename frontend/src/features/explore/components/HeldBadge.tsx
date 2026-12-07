import { exploreCopy } from "../exploreCopy";

export interface HeldBadgeProps {
  held: boolean;
}

export function HeldBadge({ held }: HeldBadgeProps) {
  if (!held) return null;
  return (
    <span data-testid="ex-held-badge" className="ex-held-badge">
      {exploreCopy.heldBadge}
    </span>
  );
}
