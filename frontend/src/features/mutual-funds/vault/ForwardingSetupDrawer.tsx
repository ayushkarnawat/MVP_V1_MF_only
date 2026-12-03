import { useEffect, useState } from "react";
import styles from "./vault.module.css";
import { vaultForwardingCopy, vaultForwardingSetupNote } from "./vaultCopy";
import type { ForwardingProvider, ForwardingSetupDrawerProps, VaultInbox } from "./vaultTypes";

const PROVIDERS: { id: ForwardingProvider; label: string }[] = [
  { id: "gmail", label: vaultForwardingCopy.providers[0] },
  { id: "outlook", label: vaultForwardingCopy.providers[1] },
  { id: "other", label: vaultForwardingCopy.providers[2] },
];

export function ForwardingSetupDrawer({
  data,
  open,
  getInbox,
  onClose,
  onGetStatements,
  onWatchTutorial,
}: ForwardingSetupDrawerProps) {
  const [step, setStep] = useState<1 | 2 | 3 | 4>(data.step);
  const [inbox, setInbox] = useState<VaultInbox>(data.inbox);
  const [provider, setProvider] = useState<ForwardingProvider>(data.provider);

  useEffect(() => {
    setStep(data.step);
    setInbox(data.inbox);
    setProvider(data.provider);
  }, [data.step, data.inbox, data.provider]);

  useEffect(() => {
    if (!open || provider !== "gmail" || step !== 2 || inbox.gmail_code) {
      return;
    }

    let cancelled = false;
    const timer = setInterval(() => {
      void getInbox().then(next => {
        if (!cancelled) {
          setInbox(next);
        }
      });
    }, 3000);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [open, step, provider, inbox.gmail_code, getInbox]);

  if (!open) {
    return null;
  }

  const copyText = (text: string) => {
    void navigator.clipboard?.writeText(text);
  };

  const stepNames = provider === "gmail" ? vaultForwardingCopy.steps : provider === "outlook" ? vaultForwardingCopy.outlookSteps : [vaultForwardingCopy.steps[0]];
  const done = step === 4;

  return (
    <div className={styles.drawerBackdrop}>
      <div
        data-testid="mf-vault-fwd"
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-fwd-title"
        className={styles.drawer}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-fwd-title" className={styles.dlgTitle}>
            {vaultForwardingCopy.title}
          </h2>
          <p className={styles.dlgSub}>{vaultForwardingCopy.subtitle}</p>
        </div>

        <div className={styles.stepper}>
          {stepNames.map((label, index) => {
            const stepNum = provider === "outlook" && index === 2 ? 4 : index + 1;
            const state = stepNum < step ? "done" : stepNum === step ? "current" : "todo";
            const circleClass =
              state === "done"
                ? styles.stepDone
                : state === "current"
                  ? styles.stepCurrent
                  : styles.stepTodo;
            return (
              <div
                key={label}
                data-testid="mf-vault-fwd-step"
                data-state={state}
                className={styles.stepItem}
              >
                <span className={`${styles.stepCircle} ${circleClass}`}>
                  {state === "done" ? "✓" : index + 1}
                </span>
                {index < stepNames.length - 1 && <span className={styles.stepLine} />}
                <span className={styles.stepLabel}>{label}</span>
              </div>
            );
          })}
        </div>

        {step === 1 && (
          <>
            <div className={styles.field}>
              <span className={styles.fieldLabel}>{vaultForwardingCopy.address}</span>
              <div className={styles.copyBox}>
                <span data-testid="mf-vault-fwd-address" className={styles.monoText}>
                  {inbox.address}
                </span>
                <button
                  type="button"
                  data-testid="mf-vault-fwd-copy"
                  data-clickable=""
                  data-effect="open"
                  className={`${styles.btnSecondary} ${styles.btnSm}`}
                  onClick={() => copyText(inbox.address)}
                >
                  {vaultForwardingCopy.copy}
                </button>
              </div>
              <span className={styles.noteMuted}>{vaultForwardingCopy.accepts}</span>
            </div>

            <div className={styles.field}>
              <span className={styles.fieldLabel}>{vaultForwardingCopy.provider}</span>
              <div className={styles.providerGrid}>
                {PROVIDERS.map(item => {
                  const selected = provider === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      data-testid="mf-vault-fwd-provider"
                      data-clickable=""
                      data-effect="select"
                      aria-pressed={selected}
                      className={`${styles.providerTile} ${selected ? styles.providerTileSelected : ""}`}
                      onClick={() => { setProvider(item.id); setStep(1); }}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {provider === "gmail" && <div>
              <button
                type="button"
                data-clickable=""
                data-effect="open"
                className={styles.btnSecondary}
                onClick={onWatchTutorial}
              >
                {vaultForwardingCopy.watch}
              </button>
            </div>}
          </>
        )}

        {provider === "gmail" && step === 2 && (
          <>
            <div className={styles.fileCard}>
              <div className={styles.fieldLabel}>{vaultForwardingCopy.inGmail}</div>
              <div>
                <strong>{vaultForwardingCopy.gmailPath}</strong>
                {vaultForwardingCopy.gmailPaste}
              </div>
            </div>

            {!inbox.gmail_code ? (
              <div className={`${styles.ban} ${styles.banI}`}>
                <div>
                  <div className={styles.banTitle}>{vaultForwardingCopy.waiting}</div>
                  <div className={styles.banDetail}>{vaultForwardingCopy.waitingHint}</div>
                </div>
              </div>
            ) : (
              <div className={styles.fileCard}>
                <span className={styles.sectionLabel}>{vaultForwardingCopy.code}</span>
                <div className={styles.copyBox}>
                  <span data-testid="mf-vault-fwd-code" className={styles.codeValue}>
                    {inbox.gmail_code}
                  </span>
                  <button
                    type="button"
                    data-clickable=""
                    data-effect="open"
                    className={`${styles.btnSecondary} ${styles.btnSm}`}
                    onClick={() => copyText(inbox.gmail_code ?? "")}
                  >
                    {vaultForwardingCopy.copyCode}
                  </button>
                </div>
                <div className={styles.noteMuted}>{vaultForwardingCopy.codeHelp}</div>
              </div>
            )}
          </>
        )}

        {provider === "gmail" && step === 3 && (
          <>
            <div className={styles.fileCard}>
              <div>{vaultForwardingCopy.filterHelp}</div>
              <div className={styles.copyBox}>
                <code data-testid="mf-vault-fwd-filter-text" className={styles.monoText}>
                  {vaultForwardingCopy.filter}
                </code>
                <button
                  type="button"
                  data-clickable=""
                  data-effect="open"
                  className={`${styles.btnSecondary} ${styles.btnSm}`}
                  onClick={() => copyText(vaultForwardingCopy.filter)}
                >
                  {vaultForwardingCopy.copyFilter}
                </button>
              </div>
              <p className={styles.noteMuted}>{vaultForwardingSetupNote}</p>
            </div>
          </>
        )}

        {provider === "outlook" && !done && <p className={styles.noteMuted}>{vaultForwardingCopy.outlookWarning}</p>}
        {provider === "outlook" && step === 2 && <p>{vaultForwardingCopy.outlookInstructions}</p>}
        {provider === "other" && <p>{vaultForwardingCopy.otherInstructions}</p>}

        {step === 4 && (
          <div className={`${styles.ban} ${styles.banP}`}>
            <div>
              <div className={styles.banTitle}>{vaultForwardingCopy.done}</div>
              <div className={styles.banDetail}>{vaultForwardingCopy.doneHelp}</div>
            </div>
          </div>
        )}

        <div className={styles.dlgFooter}>
          {!done && provider !== "other" ? (
            <>
              <button
                type="button"
                data-clickable=""
                data-effect="open"
                className={styles.btnSecondary}
                onClick={onClose}
              >
                {vaultForwardingCopy.later}
              </button>
              <button
                type="button"
                data-testid="mf-vault-fwd-next"
                data-clickable=""
                data-effect="open"
                className={styles.btn}
                onClick={() => setStep(prev => provider === "outlook" && prev === 2 ? 4 : (Math.min(prev + 1, 4) as 1 | 2 | 3 | 4))}
              >
                {vaultForwardingCopy.next}
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                data-clickable=""
                data-effect="open"
                className={styles.btnSecondary}
                onClick={onClose}
              >
                {vaultForwardingCopy.close}
              </button>
              <button
                type="button"
                data-clickable=""
                data-effect="open"
                className={styles.btn}
                onClick={onGetStatements}
              >
                {vaultForwardingCopy.getStatements}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
