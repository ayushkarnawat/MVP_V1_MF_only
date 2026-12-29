import type { CSSProperties } from "react";
import { BoldText } from "../BoldText";
import { MIRA_COPY } from "../copy";
import type { Lang, Slider } from "../types";
import type { LivesGoalRow } from "../uiTypes";
import { maskMoney } from "./mask";

export interface AllGoalsProps {
  active: boolean;
  saving?: Slider;
  goals: LivesGoalRow[];
  help: string | null;
  hideTryThat?: boolean;
  hidden?: boolean;
  staticMode?: boolean;
  language?: Lang;
  onSavingChange?: (value: string) => void;
  onToggleGoal?: (goalId: string, checked: boolean) => void;
  onStepGoal?: (goalId: string, delta: -1 | 1) => void;
  onTryThat?: () => void;
}

export function AllGoals({
  active,
  saving,
  goals,
  help,
  hideTryThat = false,
  hidden = false,
  staticMode = false,
  language = "en",
  onSavingChange,
  onToggleGoal,
  onStepGoal,
  onTryThat,
}: AllGoalsProps) {
  const copy = MIRA_COPY[language];
  const from = Number(saving?.min) || 0;
  const span = (Number(saving?.max) || 0) - from;
  const pct = span > 0 ? Math.max(0, Math.min(100, ((Number(saving?.value) - from) / span) * 100)) : 0;

  return (
    <div id="mira-lva" className={active ? "" : "mira-off"}>
      <label>
        {`${copy.livesSavingEachMonth} `}
        <b id="mira-lasv">{maskMoney(saving?.shown ?? "", hidden)}</b>
        <input
          type="range"
          id="mira-las"
          min={saving?.min ?? "0"}
          max={saving?.max ?? "0"}
          step={saving?.step ?? "1000"}
          value={saving?.value ?? "0"}
          disabled={!saving}
          aria-valuetext={staticMode ? undefined : maskMoney(saving?.shown ?? "", hidden)}
          tabIndex={staticMode ? -1 : undefined}
          style={{ "--f": `${pct}%`, "--mira-f": `${pct}%` } as CSSProperties}
          onChange={e => onSavingChange?.(e.target.value)}
        />
      </label>
      <div id="mira-lar">
        {goals.map(g => (
          <div key={g.goal_id} className={g.on === false ? "mira-gr mira-no2" : "mira-gr"}>
            <label>
              <input
                type="checkbox"
                data-on={g.goal_id}
                checked={g.on !== false}
                tabIndex={staticMode ? -1 : undefined}
                onChange={e => onToggleGoal?.(g.goal_id, e.target.checked)}
              />{" "}
              <span>{hidden ? `${g.name}, ••••` : g.label}</span>
            </label>
            <span className="mira-stp">
              {g.movable ? (
                <>
                  <button
                    type="button"
                    data-mv="-1"
                    data-g={g.goal_id}
                    aria-label={copy.livesSooner.replace("{goal}", g.name)}
                    tabIndex={staticMode ? -1 : undefined}
                    disabled={g.canSooner === false}
                    onClick={() => onStepGoal?.(g.goal_id, -1)}
                  >
                    −
                  </button>
                  <b>{g.when}</b>
                  <button
                    type="button"
                    data-mv="1"
                    data-g={g.goal_id}
                    aria-label={copy.livesLater.replace("{goal}", g.name)}
                    tabIndex={staticMode ? -1 : undefined}
                    disabled={g.canLater === false}
                    onClick={() => onStepGoal?.(g.goal_id, 1)}
                  >
                    +
                  </button>
                </>
              ) : (
                <b>{g.when}</b>
              )}
            </span>
            <small>{g.sub}</small>
          </div>
        ))}
      </div>
      <p id="mira-lab" aria-live="polite">
        {help ? <BoldText text={maskMoney(help, hidden)} /> : null}
      </p>
      <button
        type="button"
        className={hideTryThat ? "mira-pl mira-s mira-off" : "mira-pl mira-s"}
        id="mira-lat"
        tabIndex={staticMode ? -1 : undefined}
        onClick={onTryThat}
      >
        {copy.livesTryThat}
      </button>
    </div>
  );
}
