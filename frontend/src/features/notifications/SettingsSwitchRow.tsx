import { Shield } from "lucide-react";
import { NT } from "./notificationsCopy";
import styles from "./NotificationsSettings.module.css";
import type { KindPreference } from "./types";

export interface SettingsSwitchRowProps {
  preference: KindPreference;
  label: string;
  sub?: string;
  onToggle: (kind: string, channel: "in_app" | "email") => void;
}

export function SettingsSwitchRow({ preference, label, sub, onToggle }: SettingsSwitchRowProps) {
  return (
    <tr data-testid={`mf-nt-settings-row-${preference.kind}`}>
      <td>
        <b className={styles.rowLabel}>{label}</b>
        {sub ? <div className={styles.rowSub}>{sub}</div> : null}
      </td>
      <td>
        {preference.required ? (
          "—"
        ) : (
          <button
            type="button"
            role="switch"
            aria-checked={preference.in_app}
            aria-label={`${label}, ${NT.colInApp.toLowerCase()}`}
            data-testid={`mf-nt-switch-${preference.kind}-app`}
            data-clickable
            data-effect="toggle-notification-pref"
            className={`${styles.switch} ${preference.in_app ? "" : styles.switchOff}`}
            onClick={() => onToggle(preference.kind, "in_app")}
          />
        )}
      </td>
      <td>
        {preference.required ? (
          <span className={`${styles.chip} ${styles.chipMuted}`} data-testid="mf-nt-required-chip">
            <Shield size={12} aria-hidden="true" />
            {NT.always}
          </span>
        ) : (
          <button
            type="button"
            role="switch"
            aria-checked={preference.email}
            aria-label={`${label}, ${NT.colEmail.toLowerCase()}`}
            data-testid={`mf-nt-switch-${preference.kind}-email`}
            data-clickable
            data-effect="toggle-notification-pref"
            className={`${styles.switch} ${preference.email ? "" : styles.switchOff}`}
            onClick={() => onToggle(preference.kind, "email")}
          />
        )}
      </td>
    </tr>
  );
}
