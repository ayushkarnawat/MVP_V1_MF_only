import { contactsCopy } from "./contactsCopy";
import type { ContactRole } from "./contactsTypes";
import styles from "./contacts.module.css";

const ROLE_ORDER: readonly (ContactRole | "all")[] = [
  "all",
  "mf_distributor",
  "ria",
  "ca",
  "insurance_agent",
  "bank_rm",
  "stockbroker",
  "pms_aif",
];

export interface RoleFilterProps {
  counts: Record<ContactRole | "all", number>;
  selected: ContactRole | "all";
  onSelect: (role: ContactRole | "all") => void;
}

export function RoleFilter({ counts, selected, onSelect }: RoleFilterProps) {
  return (
    <div className={styles.filterRow} role="group" aria-label={contactsCopy.title}>
      {ROLE_ORDER.map((role) => {
        const isSelected = selected === role;
        const label =
          role === "all"
            ? contactsCopy.filter(contactsCopy.all, counts.all)
            : contactsCopy.filter(contactsCopy.filterRoles[role], counts[role]);
        return (
          <button
            key={role}
            type="button"
            data-testid="mf-c-filter"
            data-role={role}
            aria-pressed={isSelected}
            data-clickable=""
            data-effect="filter"
            onClick={() => onSelect(role)}
            className={`${styles.filterChip} ${isSelected ? styles.filterChipSelected : ""}`}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}
