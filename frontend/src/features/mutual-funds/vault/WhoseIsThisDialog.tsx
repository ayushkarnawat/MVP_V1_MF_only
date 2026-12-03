import { useEffect, useId, useState } from "react";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCardCCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { WhoseIsThisDialogProps } from "./vaultTypes";

export function WhoseIsThisDialog({
  data, onClose, onError,
  createMember,
  assign,
  onDelete,
}: WhoseIsThisDialogProps) {
  const [selectedMemberId, setSelectedMemberId] = useState<string | null>(
    data.selected_member_id,
  );
  const [addingMember, setAddingMember] = useState<boolean>(Boolean(data.suggested_name));
  const [name, setName] = useState<string>(data.suggested_name ?? "");
  const [relationship, setRelationship] = useState<string>("daughter");
  const [submitting, setSubmitting] = useState(false);

  const nameId = useId();
  const relationshipId = useId();

  useEffect(() => {
    setSelectedMemberId(data.selected_member_id);
    setAddingMember(Boolean(data.suggested_name));
    setName(data.suggested_name ?? "");
  }, [data.document_id, data.selected_member_id, data.suggested_name]);

  const selectedMember = data.members.find(m => m.id === selectedMemberId) ?? null;

  const title = data.moving ? vaultCardCCopy.move : data.suggested_name
    ? vaultCardBCopy.whoseStatementTitle
    : vaultCardBCopy.whoseTitle;

  const detail = data.moving ? data.filename : data.suggested_name
    ? formatTemplate(vaultCardBCopy.whoseStatementDetail, {
        file: data.filename,
        "last 4": data.folio_last4,
      })
    : formatTemplate(vaultCardBCopy.whoseDetail, { file: data.filename });

  const firstName = name.trim().split(/\s+/)[0] || "";
  const primaryLabel = addingMember
    ? firstName === "Kavya"
      ? vaultCardBCopy.addAndSave
      : `Add ${firstName || "member"} and save`
    : selectedMember
      ? formatTemplate(vaultCardBCopy.saveMember, { member: selectedMember.name })
      : vaultCardBCopy.save;

  const canSubmit = addingMember ? name.trim().length > 0 : selectedMember !== null;

  const handleSave = async () => {
    if (!canSubmit || submitting) return;
    setSubmitting(true);
    try {
      if (addingMember) {
        const created = await createMember({ name: name.trim(), relationship });
        await assign(data.document_id, created.id);
      } else if (selectedMember) {
        await assign(data.document_id, selectedMember.id);
      }
    } catch {
      onError?.();
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (submitting) return;
    setSubmitting(true);
    try {
      await onDelete(data.document_id);
    } catch {
      onError?.();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.dlgBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-whose-title"
        className={styles.dlg}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-whose-title" className={styles.dlgTitle}>
            {title}
          </h2>
          <p className={styles.dlgSub}>{detail}</p>
        </div>

        <div className={styles.memberPills}>
          {data.members.map(member => {
            const isSelected = !addingMember && selectedMemberId === member.id;
            return (
              <button
                key={member.id}
                type="button"
                data-testid="mf-vault-whose-member"
                data-clickable=""
                data-effect="select"
                aria-pressed={isSelected}
                className={`${styles.memberPill} ${isSelected ? styles.memberPillOn : ""}`}
                onClick={() => {
                  setAddingMember(false);
                  setSelectedMemberId(member.id);
                }}
              >
                {member.name}
              </button>
            );
          })}

          <button
            type="button"
            data-testid="mf-vault-add-member"
            data-clickable=""
            data-effect="select"
            aria-pressed={addingMember}
            className={`${styles.memberPill} ${addingMember ? styles.memberPillOn : ""}`}
            onClick={() => setAddingMember(true)}
          >
            {vaultCardBCopy.addMember}
          </button>
        </div>

        {addingMember && (
          <div className={styles.fileCard}>
            {data.suggested_name && (
              <div className={styles.sourceSub}>{vaultCardBCopy.nameRead}</div>
            )}
            <div className={styles.fieldGrid}>
              <label className={styles.field} htmlFor={nameId}>
                <span className={styles.fieldLabel}>{vaultCardBCopy.name}</span>
                <input
                  id={nameId}
                  type="text"
                  className={styles.inp}
                  value={name}
                  onChange={e => setName(e.target.value)}
                />
              </label>

              <label className={styles.field} htmlFor={relationshipId}>
                <span className={styles.fieldLabel}>{vaultCardBCopy.relationship}</span>
                <select
                  id={relationshipId}
                  className={styles.inp}
                  value={relationship}
                  onChange={e => setRelationship(e.target.value)}
                >
                  <option value="daughter">{vaultCardBCopy.daughter}</option>
                  <option value="son">Son</option>
                  <option value="spouse">Spouse</option>
                  <option value="parent">Parent</option>
                  <option value="other">Other</option>
                </select>
              </label>
            </div>
            {data.suggested_name && (
              <div className={styles.sourceSub}>{vaultCardBCopy.kavyaHelp}</div>
            )}
          </div>
        )}

        <div className={styles.dlgFooter}>
          {onClose && <button type="button" data-clickable="" data-effect="close" className={styles.btnSecondary} onClick={onClose}>{vaultCardBCopy.close}</button>}
          {!data.moving && <button
            type="button"
            data-testid="mf-vault-not-ours"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            disabled={submitting}
            onClick={() => void handleDelete()}
          >
            {vaultCardBCopy.notOurs}
          </button>}
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            disabled={!canSubmit || submitting}
            onClick={() => void handleSave()}
          >
            {primaryLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
