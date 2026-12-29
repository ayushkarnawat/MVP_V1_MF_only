import { MIRA_COPY } from "../copy";
import type { Lang } from "../types";

export interface GoalScenario {
  key: string;
  label: string;
}

export interface GoalPickerProps {
  scenarios: GoalScenario[];
  activeKey: string;
  language?: Lang;
  onSelect: (key: string) => void;
}

export function GoalPicker({ scenarios, activeKey, language = "en", onSelect }: GoalPickerProps) {
  const copy = MIRA_COPY[language];
  return (
    <div className="mira-bt" id="mira-lvk" role="group" aria-label={copy.livesScenarioAriaLabel}>
      {scenarios.map(item => (
        <button
          key={item.key}
          type="button"
          data-k={item.key}
          aria-pressed={activeKey === item.key}
          onClick={() => onSelect(item.key)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
