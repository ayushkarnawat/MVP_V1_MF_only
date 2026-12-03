import { contactsCopy } from "./contactsCopy";
import type { FieldSource } from "./contactsTypes";
import styles from "./contacts.module.css";

interface FieldSourceTagProps {
  source: FieldSource;
}

export function FieldSourceTag({ source }: FieldSourceTagProps) {
  const toneClass = source === "you" ? styles.fieldTagYou : styles.fieldTagAuto;
  return (
    <span
      data-testid="mf-c-field-tag"
      data-source={source}
      className={`${styles.fieldTag} ${toneClass}`}
    >
      {contactsCopy.fieldSources[source]}
    </span>
  );
}
