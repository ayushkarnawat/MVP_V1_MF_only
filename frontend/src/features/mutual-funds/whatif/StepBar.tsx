import { Fragment } from "react";
import { Check } from "lucide-react";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { WhatIfStep } from "./whatIfTypes";

const STEPS: readonly WhatIfStep[] = ["sell", "replace", "costs", "assumptions", "compare"];

export interface StepBarProps {
  current: WhatIfStep;
}

export function StepBar({ current }: StepBarProps) {
  const currentIndex = STEPS.indexOf(current);

  return (
    <div data-testid="mf-wi-stepbar" className="wi-cd wi-stepbar-card">
      <div className="wi-stepbar">
        {STEPS.map((stepId, index) => {
          const state = index < currentIndex ? "dn" : index === currentIndex ? "on" : "";
          return (
            <Fragment key={stepId}>
              {index > 0 && <span className="wi-stepline" aria-hidden="true" />}
              <span
                data-testid={`mf-wi-step-${stepId}`}
                className={`wi-step ${state}`.trim()}
                aria-current={index === currentIndex ? "step" : undefined}
              >
                <i>{index < currentIndex ? <Check size={13} aria-hidden="true" /> : index + 1}</i>
                {WHAT_IF_COPY.steps[index]}
              </span>
            </Fragment>
          );
        })}
      </div>
    </div>
  );
}
