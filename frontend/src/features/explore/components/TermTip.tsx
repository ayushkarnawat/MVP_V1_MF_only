import { InfoPopover } from "@/components/info/InfoPopover";
import { exploreTermTipCopy as tipCopy } from "../exploreCopy";
import { exploreTerms } from "../exploreTerms";
import type { TermTipProps } from "./TermTip.props";

export function TermTip({ term, label }: TermTipProps) {
  return (
    <span
      data-testid="ex-risk-term"
      data-term={term}
      style={{ display: "inline-flex", alignItems: "center" }}
    >
      <InfoPopover label={tipCopy.open.replace("{label}", label)}>
        <p style={{ margin: 0 }}>{exploreTerms[term]}</p>
      </InfoPopover>
    </span>
  );
}
