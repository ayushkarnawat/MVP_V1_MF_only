import "./adminUi.css";

export type StepState = "done" | "current" | "pending";

export interface StepItem {
  label: string;
  state: StepState;
}

export interface StepperProps {
  steps: StepItem[];
  testId?: string;
}

export function Stepper({ steps, testId }: StepperProps) {
  return (
    <ol className="ufa-stepper" data-testid={testId}>
      {steps.map((step, index) => {
        const isCurrent = step.state === "current";
        const isDone = step.state === "done";
        const stateClass = isCurrent ? " is-on" : isDone ? " is-dn" : "";
        return (
          <li
            key={step.label}
            className="ufa-step-item"
            aria-current={isCurrent ? "step" : undefined}
          >
            <div className={`ufa-step${stateClass}`}>
              <i className="ufa-step-dot" aria-hidden="true">
                {isDone ? (
                  <svg
                    viewBox="0 0 24 24"
                    width="12"
                    height="12"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="m5 12 5 5 9-10" />
                  </svg>
                ) : (
                  index + 1
                )}
              </i>
              <span>{step.label}</span>
            </div>
            {index < steps.length - 1 ? (
              <span className="ufa-stepline" aria-hidden="true" />
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
