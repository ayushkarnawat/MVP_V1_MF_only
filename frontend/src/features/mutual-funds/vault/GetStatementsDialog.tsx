import styles from "./vault.module.css";
import { vaultCardBCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { GetStatementsDialogProps } from "./vaultTypes";

interface ChoiceOptionProps {
  route: "R1" | "R2" | "R3";
  icon: string;
  title: string;
  description: string;
  meta?: string;
  onSelect: () => void;
}

function ChoiceOption({ route, icon, title, description, meta, onSelect }: ChoiceOptionProps) {
  return (
    <button
      type="button"
      data-testid="mf-vault-choice-option"
      data-route={route}
      data-clickable=""
      data-effect="open"
      className={styles.optionBtn}
      onClick={onSelect}
    >
      <span className={styles.optionTile} aria-hidden="true">
        {icon}
      </span>
      <div>
        <div className={styles.optionTitle}>{title}</div>
        <div className={styles.optionDesc}>{description}</div>
        {meta && <div className={styles.sourceSub}>{meta}</div>}
      </div>
    </button>
  );
}

export function GetStatementsDialog({ data, onChoose, onClose }: GetStatementsDialogProps) {
  const title = data.folio
    ? formatTemplate(vaultCardBCopy.oneFolioTitle, {
        fund: data.folio.fund,
        4: data.folio.last4,
      })
    : vaultCardBCopy.choiceTitle;

  const folioId = data.folio?.id;

  return (
    <div className={styles.dlgBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-choice-title"
        data-testid="mf-vault-choice"
        className={styles.dlg}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-choice-title" className={styles.dlgTitle}>
            {title}
          </h2>
          <p className={styles.dlgSub}>{vaultCardBCopy.choiceSubtitle}</p>
        </div>

        <div>
          <div className={styles.sectionLabel}>{vaultCardBCopy.now}</div>
          <div className={styles.optionList}>
            <ChoiceOption
              route="R3"
              icon="↑"
              title={vaultCardBCopy.uploadOption}
              description={vaultCardBCopy.uploadDescription}
              onSelect={() => onChoose("R3", folioId)}
            />
            <ChoiceOption
              route="R1"
              icon="↗"
              title={vaultCardBCopy.requestOption}
              description={vaultCardBCopy.requestDescription}
              meta={vaultCardBCopy.tutorial}
              onSelect={() => onChoose("R1", folioId)}
            />
          </div>
        </div>

        {data.forwarding_enabled && (
          <div>
            <div className={styles.sectionLabel}>{vaultCardBCopy.automatic}</div>
            <div className={styles.optionList}>
              <ChoiceOption
                route="R2"
                icon="✉"
                title={vaultCardBCopy.forwardOption}
                description={vaultCardBCopy.forwardDescription}
                meta={vaultCardBCopy.tutorial}
                onSelect={() => onChoose("R2", folioId)}
              />
            </div>
          </div>
        )}
        {onClose && <div className={styles.dlgFooter}><button type="button" data-clickable="" data-effect="close" className={styles.btnSecondary} onClick={onClose}>{vaultCardBCopy.close}</button></div>}
      </div>
    </div>
  );
}
