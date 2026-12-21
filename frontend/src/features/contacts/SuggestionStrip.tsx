import { useState } from "react";
import { Plus } from "lucide-react";
import type { ContactGroup, ContactSuggestion, ContractCContacts } from "@/types/qaFixes";
import { contactsCopy } from "./contactsCopy";
import type { ArnSuggestion } from "./contactsTypes";
import styles from "./contacts.module.css";

export interface SuggestionStripProps {
  suggestions: readonly ArnSuggestion[];
  onAdd: (arn: string) => void;
  onDismiss: () => void;
  dismissing?: boolean;
  groupedSuggestions?: ContractCContacts | null;
  onAddGrouped?: (item: ContactSuggestion, typedName: string) => void;
  onDismissGroup?: (key: ContactGroup["key"]) => void;
}

export function SuggestionStrip({
  suggestions,
  onAdd,
  onDismiss,
  dismissing = false,
  groupedSuggestions = null,
  onAddGrouped,
  onDismissGroup,
}: SuggestionStripProps) {
  const [typedNames, setTypedNames] = useState<Record<string, string>>({});

  const visibleGroups = groupedSuggestions?.groups.filter((g) => g.items.length > 0) ?? [];
  if (visibleGroups.length > 0) {
    return (
      <section data-testid="mf-c-suggestions" aria-label={contactsCopy.foundInStatements} className={styles.suggestionStrip}>
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {visibleGroups.map((group) => (
            <div key={group.key} data-testid={`qf-contacts-group-${group.key}`}>
              <div className={styles.stripHeader}>
                <div className={styles.stripLead}>
                  <h2 className={styles.stripTitle}>{contactsCopy.groupedTitles[group.key]}</h2>
                  {group.key === "distributors" && (
                    <span className={`${styles.chip} ${styles.chipPos}`}>{contactsCopy.namesFromAmfi}</span>
                  )}
                </div>
                <button
                  type="button"
                  data-testid={`qf-contacts-dismiss-${group.key}`}
                  data-clickable=""
                  data-effect="open"
                  onClick={() => onDismissGroup?.(group.key)}
                  className={styles.linkBtn}
                >
                  {contactsCopy.dismiss}
                </button>
              </div>

              <div className={styles.suggestionGrid}>
                {group.items.map((item) => (
                  <div key={item.id} data-testid={`qf-contacts-suggestion-${item.id}`} className={styles.suggestionItem}>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      {item.name !== null ? (
                        <>
                          <div className={styles.suggestionName}>{item.name}</div>
                          <div className={styles.suggestionMeta}>
                            {item.arn ? `${item.arn} · ${item.detail}` : item.detail}
                          </div>
                        </>
                      ) : (
                        <>
                          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                            <span className={styles.suggestionName}>{item.arn ?? item.id}</span>
                            <span className={styles.chip} style={{ background: "var(--ui-card)", color: "var(--ui-text-muted)" }}>
                              {contactsCopy.notInRegister}
                            </span>
                          </div>
                          <div className={styles.suggestionMeta}>{item.detail}</div>
                          <input
                            type="text"
                            data-testid={`qf-contacts-name-input-${item.id}`}
                            value={typedNames[item.id] ?? ""}
                            onChange={(e) => setTypedNames((prev) => ({ ...prev, [item.id]: e.target.value }))}
                            placeholder={contactsCopy.typeNamePlaceholder}
                            aria-label={contactsCopy.typeNamePlaceholder}
                            className={styles.drawerControl}
                            style={{ height: 30, marginTop: 6, fontSize: 12.5 }}
                          />
                        </>
                      )}
                    </div>
                    {group.key === "distributors" ? (
                      <button
                        type="button"
                        data-testid={`qf-contacts-add-${item.id}`}
                        data-clickable=""
                        data-effect="open"
                        onClick={() => onAddGrouped?.(item, typedNames[item.id] ?? "")}
                        className={styles.secondaryBtnSm}
                      >
                        <Plus size={14} aria-hidden="true" />
                        {contactsCopy.add}
                      </button>
                    ) : item.detail.startsWith("https://") ? (
                      <a
                        href={item.detail}
                        target="_blank"
                        rel="noopener noreferrer"
                        data-testid={`qf-contacts-open-${item.id}`}
                        className={styles.secondaryBtnSm}
                        style={{ textDecoration: "none" }}
                      >
                        Open
                      </a>
                    ) : null}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
        <div className={styles.suggestionMeta} style={{ marginTop: 12 }}>
          {contactsCopy.groupedNote}
        </div>
      </section>
    );
  }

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
