import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import type { SetupCardProps } from "./vaultTypes";

export function SetupCard({ setup, onStep }: SetupCardProps) {
  if (!setup) return null;

  if (setup.done) {
    return (
      <div data-testid="mf-vault-setup-done" className={`${styles.ban} ${styles.banP}`}>
        <div>
          <div className={styles.banTitle}>{vaultCopy.setupDone}</div>
          <div className={styles.banDetail}>{vaultCopy.setupDoneDetail}</div>
        </div>
      </div>
    );
  }

  return (
    <section className={styles.cd}>
      <div className={styles.sourceTitle}>{vaultCopy.setup}</div>
      <div className={styles.setupSteps}>
        {setup.steps.map((step, index) => {
          const circleClass =
            step.state === "done"
              ? `${styles.stepCircle} ${styles.stepDone}`
              : step.state === "current"
                ? `${styles.stepCircle} ${styles.stepCurrent}`
                : `${styles.stepCircle} ${styles.stepTodo}`;
          return (
            <div
              key={step.title}
              data-testid="mf-vault-setup-step"
              data-state={step.state}
              className={styles.setupStep}
            >
              <span className={circleClass} aria-hidden="true">
                {step.state === "done" ? "✓" : index + 1}
              </span>
              <div>
                {onStep ? <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={() => onStep(index)}>{step.title}</button> : <div className={styles.sourceTitle}>{step.title}</div>}
                <div className={styles.sourceSub}>{step.detail}</div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
