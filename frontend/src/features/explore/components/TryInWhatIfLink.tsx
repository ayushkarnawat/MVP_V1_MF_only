import { AppLink } from "@/shell/nav/AppLink";
import { exploreCopy } from "../exploreCopy";
import { tryInWhatIfHref } from "../whatIfLink";

export interface TryInWhatIfLinkProps { schemeId: string; held: boolean }
export function TryInWhatIfLink({ schemeId, held }: TryInWhatIfLinkProps) {
  if (held) return null;
  return <span data-testid="ex-whatif-link"><AppLink to={tryInWhatIfHref(schemeId)} className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]">{exploreCopy.calculator.whatIf}</AppLink></span>;
}
