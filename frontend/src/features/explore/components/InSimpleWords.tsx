import { exploreCopy, exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import type { InSimpleWordsProps } from "./InSimpleWords.props";

/** Plain-language summary of what the category invests in and the scheme's objective. */
export function InSimpleWords({ invests, objective }: InSimpleWordsProps) {
  const investsText = invests && invests.trim().length > 0 ? invests : null;
  const objectiveText = objective && objective.trim().length > 0 ? objective : null;

  if (!investsText && !objectiveText) {
    return null;
  }

  return (
    <div
      data-testid="ex-ov-simple"
      style={{
        display: "grid",
        gap: "var(--space-1)",
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-body-size)",
        color: "var(--ui-text)",
      }}
    >
      <h3
        style={{
          margin: 0,
          fontSize: "var(--type-body-size)",
          fontWeight: "var(--type-h2-weight)",
          color: "var(--ui-text)",
        }}
      >
        {exploreCopy.fund.simpleWords}
      </h3>
      {investsText && <p style={{ margin: 0 }}>{investsText}</p>}
      {objectiveText && (
        <p
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.objectiveLine.replace("{objective}", objectiveText)}
        </p>
      )}
      <p
        style={{
          margin: 0,
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        {copy.sourceLine}
      </p>
    </div>
  );
}
