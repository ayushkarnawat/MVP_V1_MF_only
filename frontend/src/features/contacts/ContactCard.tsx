import { FileText, Mail, MessageCircle, Phone } from "lucide-react";
import { NoteThisButton } from "../../components/journal/NoteThisButton";
import { ContactMenu } from "./ContactMenu";
import { contactsCopy } from "./contactsCopy";
import { escalationLine, telHref, waHref } from "./contactsLogic";
import type { ContactOut } from "./contactsTypes";
import styles from "./contacts.module.css";

export interface ContactCardProps {
  contact: ContactOut;
  onEdit: (contact: ContactOut) => void;
  onDelete: (contactId: string) => void | Promise<void>;
}

export function ContactCard({ contact, onEdit, onDelete }: ContactCardProps) {
  const unresolved = escalationLine(contact.escalation, "card");

  return (
    <article data-testid="mf-c-card" className={styles.card}>
      <div className={styles.cardTop}>
        <span data-testid="mf-c-card-role" className={`${styles.chip} ${styles.chipInfo}`}>
          {contactsCopy.cardRoles[contact.role]}
        </span>
        {contact.from_statement ? (
          <span data-testid="mf-c-card-from-statement" className={`${styles.chip} ${styles.chipPos}`}>
            <FileText size={12} aria-hidden="true" />
            {contactsCopy.fromStatement}
          </span>
        ) : (
          <ContactMenu contact={contact} onEdit={onEdit} onDelete={onDelete} />
        )}
      </div>

      <h3 data-testid="mf-c-card-name" className={styles.cardName}>
        {contact.name}
      </h3>
      {contact.firm && (
        <div data-testid="mf-c-card-firm" className={styles.cardFirm}>
          {contact.firm}
        </div>
      )}
      {contact.registration_id && (
        <div data-testid="mf-c-card-reg" className={styles.cardReg}>
          {contact.registration_id}
        </div>
      )}
      <div data-testid="mf-c-card-for" className={styles.cardFor}>
        {contact.member_name ? contactsCopy.forMember(contact.member_name) : contactsCopy.wholeFamily}
      </div>

      {(contact.phone || contact.whatsapp || contact.email) && (
        <div className={styles.actionsRow}>
          {contact.phone && (
            <a
              data-testid="mf-c-call"
              href={telHref(contact.phone)}
              aria-label={contactsCopy.callLabel(contact.name)}
              title={contactsCopy.phoneTitle}
              className={styles.iconBtn}
            >
              <Phone size={16} aria-hidden="true" />
            </a>
          )}
          {contact.whatsapp && (
            <a
              data-testid="mf-c-whatsapp"
              href={waHref(contact.whatsapp)}
              target="_blank"
              rel="noreferrer"
              aria-label={contactsCopy.whatsappLabel(contact.name)}
              title={contactsCopy.chatTitle}
              className={styles.iconBtn}
            >
              <MessageCircle size={16} aria-hidden="true" />
            </a>
          )}
          {contact.email && (
            <a
              data-testid="mf-c-email"
              href={`mailto:${contact.email}`}
              aria-label={contactsCopy.emailLabel(contact.name)}
              title={contactsCopy.mailTitle}
              className={styles.iconBtn}
            >
              <Mail size={16} aria-hidden="true" />
            </a>
          )}
        </div>
      )}

      <div className={styles.actionsRow}>
        <NoteThisButton
          label="Note a meeting"
          prefill={{
            source: "contact",
            typeKey: "advisor_ca",
            links: [{ kind: "contact", targetId: contact.id, label: contact.name }],
          }}
        />
      </div>

      {unresolved && (
        <div data-testid="mf-c-card-unresolved" className={styles.unresolved}>
          <span className={styles.mutedLabel}>{contactsCopy.unresolved}</span> {unresolved}
        </div>
      )}
    </article>
  );
}
