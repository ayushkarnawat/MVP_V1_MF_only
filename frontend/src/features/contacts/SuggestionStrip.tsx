import { Plus } from "lucide-react";
import { contactsCopy } from "./contactsCopy";
import type { ArnSuggestion } from "./contactsTypes";
import styles from "./contacts.module.css";

export interface SuggestionStripProps {
  suggestions: readonly ArnSuggestion[];
  onAdd: (arn: string) => void;
  onDismiss: () => void;
  dismissing?: boolean;
}

export function SuggestionStrip({ suggestions, onAdd, onDismiss, dismissing = false }: SuggestionStripProps) {
  if (suggestions.length === 0) return null;

  return (
    <section data-testid="mf-c-suggestions" aria-label={contactsCopy.foundInStatements} className={styles.suggestionStrip}>
      <div className={styles.stripHeader}>
        <div className={styles.stripLead}>
          <span className={styles.tileIcon} aria-hidden="true">
            <Plus size={18} />
          </span>
          <div>
            <h2 className={styles.stripTitle}>{contactsCopy.foundInStatements}</h2>
            <div className={styles.stripBody}>{contactsCopy.suggestions(suggestions.length)}</div>
          </div>
        </div>
        <button
          type="button"
          data-testid="mf-c-suggestions-dismiss"
          data-clickable=""
          data-effect="dismiss"
          disabled={dismissing}
          onClick={onDismiss}
          className={styles.linkBtn}
        >
          {contactsCopy.dismiss}
        </button>
      </div>

      <div className={styles.suggestionGrid}>
        {suggestions.map((item) => (
          <div key={item.arn} data-testid="mf-c-suggestion" className={styles.suggestionItem}>
            <div>
              <div className={styles.suggestionName}>{item.name ?? contactsCopy.nameNotFound}</div>
              <div className={styles.suggestionMeta}>
                {contactsCopy.suggestionMeta(item.arn, item.fund_count, item.member_names)}
              </div>
            </div>
            <button
              type="button"
              data-testid="mf-c-suggestion-add"
              data-clickable=""
              data-effect="open"
              onClick={() => onAdd(item.arn)}
              className={styles.secondaryBtnSm}
            >
              <Plus size={14} aria-hidden="true" />
              {contactsCopy.add}
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
