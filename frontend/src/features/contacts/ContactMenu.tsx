import { useEffect, useRef, useState } from "react";
import { MoreHorizontal } from "lucide-react";
import { AppLink } from "@/shell";
import { noteMeetingHref } from "@/lib/contactLinks";
import { getEmailDraft } from "./contactsApi";
import { contactsCopy } from "./contactsCopy";
import { mailtoHref } from "./contactsLogic";
import type { ContactOut } from "./contactsTypes";
import styles from "./contacts.module.css";

export interface ContactMenuProps {
  contact: ContactOut;
  onEdit: (contact: ContactOut) => void;
  onDelete: (contactId: string) => void | Promise<void>;
}

export function ContactMenu({ contact, onEdit, onDelete }: ContactMenuProps) {
  const [open, setOpen] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [busy, setBusy] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        setConfirmingDelete(false);
        triggerRef.current?.focus();
      }
    };

    const handlePointerDown = (event: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) {
        setOpen(false);
        setConfirmingDelete(false);
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("mousedown", handlePointerDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("mousedown", handlePointerDown);
    };
  }, [open]);

  const handleDraftEmail = async () => {
    setBusy(true);
    try {
      const draft = await getEmailDraft(contact.id);
      window.location.assign(mailtoHref(draft, contactsCopy));
      setOpen(false);
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmDelete = async () => {
    setBusy(true);
    try {
      await onDelete(contact.id);
      setOpen(false);
      setConfirmingDelete(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div ref={wrapRef} className={styles.menuWrap}>
      <button
        ref={triggerRef}
        type="button"
        data-testid="mf-c-card-menu"
        data-clickable=""
        data-effect="menu"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={contact.name}
        onClick={() => {
          setOpen((prev) => !prev);
          setConfirmingDelete(false);
        }}
        className={styles.menuTrigger}
      >
        <MoreHorizontal size={16} aria-hidden="true" />
      </button>

      {open && (
        <div role="menu" className={styles.menuPopover}>
          {confirmingDelete ? (
            <div className={styles.menuConfirm}>
              <span>{contactsCopy.deleteConfirm}</span>
              <div className={styles.menuConfirmActions}>
                <button
                  type="button"
                  data-clickable=""
                  data-effect="cancel"
                  disabled={busy}
                  onClick={() => setConfirmingDelete(false)}
                  className={styles.secondaryBtnSm}
                >
                  {contactsCopy.retry}
                </button>
                <button
                  type="button"
                  data-clickable=""
                  data-effect="delete"
                  disabled={busy}
                  onClick={handleConfirmDelete}
                  className={styles.dangerBtnSm}
                >
                  {contactsCopy.delete}
                </button>
              </div>
            </div>
          ) : (
            <>
              <button
                type="button"
                role="menuitem"
                data-clickable=""
                data-effect="open"
                onClick={() => {
                  setOpen(false);
                  onEdit(contact);
                }}
                className={styles.menuItem}
              >
                {contactsCopy.edit}
              </button>
              {contact.email && (
                <button
                  type="button"
                  role="menuitem"
                  data-clickable=""
                  data-effect="mailto"
                  disabled={busy}
                  onClick={handleDraftEmail}
                  className={styles.menuItem}
                >
                  {contactsCopy.draftEmail}
                </button>
              )}
              <AppLink to={noteMeetingHref(contact.id)} className={styles.menuItem}>
                {contactsCopy.noteMeeting}
              </AppLink>
              <button
                type="button"
                role="menuitem"
                data-clickable=""
                data-effect="confirm"
                onClick={() => setConfirmingDelete(true)}
                className={`${styles.menuItem} ${styles.menuItemDanger}`}
              >
                {contactsCopy.delete}
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
