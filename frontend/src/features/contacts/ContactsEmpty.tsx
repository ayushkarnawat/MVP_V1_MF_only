import { BookUser, Plus } from "lucide-react";
import { contactsCopy } from "./contactsCopy";
import type { ContactRole } from "./contactsTypes";
import styles from "./contacts.module.css";

export interface ContactsEmptyProps {
  onAdd: (role: ContactRole) => void;
}

export function ContactsEmpty({ onAdd }: ContactsEmptyProps) {
  const roles = Object.entries(contactsCopy.emptyRoles) as [ContactRole, string][];

  return (
    <section data-testid="mf-c-empty" className={styles.emptyCard}>
      <span className={styles.emptyTile} aria-hidden="true">
        <BookUser size={26} />
      </span>
      <h2 className={styles.emptyTitle}>{contactsCopy.emptyTitle}</h2>
      <p className={styles.emptyBody}>{contactsCopy.emptyBody}</p>
      <div className={styles.emptyActions}>
        {roles.map(([role, label]) => (
          <button
            key={role}
            type="button"
            data-testid="mf-c-empty-role"
            data-clickable=""
            data-effect="open"
            onClick={() => onAdd(role)}
            className={styles.secondaryBtnSm}
          >
            <Plus size={14} aria-hidden="true" />
            {label}
          </button>
        ))}
      </div>
    </section>
  );
}
