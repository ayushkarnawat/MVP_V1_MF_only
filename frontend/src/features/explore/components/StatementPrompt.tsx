import { exploreHomeCopy } from "../exploreCopy";
import type { StatementPromptProps } from "./StatementPrompt.props";

export function StatementPrompt({ onUpload }: StatementPromptProps) {
  return (
    <button
      type="button"
      data-testid="ex-home-prompt"
      onClick={() => onUpload()}
      className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
      style={{
        display: "flex",
        width: "100%",
        alignItems: "center",
        justifyContent: "space-between",
        textAlign: "left",
        padding: "var(--space-6)",
        borderRadius: "var(--radius-lg)",
        border: "1px solid var(--pos)",
        background: "var(--pos-bg)",
        color: "var(--pos-text)",
        cursor: "pointer",
      }}
    >
      <span
        style={{
          display: "inline-block",
          fontFamily: "var(--type-caption-font)",
          fontSize: "var(--type-caption-size)",
          fontWeight: "var(--type-h1-weight)",
          lineHeight: "var(--type-caption-line-height)",
          padding: "var(--space-1) var(--space-3)",
          borderRadius: "999px",
          background: "var(--ui-elevated)",
          color: "var(--pos-text)",
        }}
      >
        {exploreHomeCopy.unlock}
      </span>
    </button>
  );
}
