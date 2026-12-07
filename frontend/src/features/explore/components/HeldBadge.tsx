import { exploreCopy } from "../exploreCopy";

import type { HeldBadgeProps } from "./HeldBadge.props";

export function HeldBadge({ held }: HeldBadgeProps) {
  if (!held) return null;
  return (
    <span data-testid="ex-held-badge" className="ex-held-badge">
      {exploreCopy.heldBadge}
    </span>
  );
}
