import { useCallback, useEffect, useState, type ChangeEvent } from "react";
import { getPreferences, getReminderSettings, putPreferences, putReminderMember } from "./api";
import { NT, ROW_LABELS } from "./notificationsCopy";
import styles from "./NotificationsSettings.module.css";
import { SettingsSwitchRow } from "./SettingsSwitchRow";
import type { KindPreference, PreferencesResponse, ReminderSettingsResponse } from "./types";

export function NotificationsSettingsPanel() {
  const [preferences, setPreferences] = useState<PreferencesResponse | null>(null);
  const [reminders, setReminders] = useState<ReminderSettingsResponse | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [saveError, setSaveError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setStatus("loading");
    setSaveError(null);
    try {
      const [prefsData, remindersData] = await Promise.all([
        getPreferences(),
        getReminderSettings(),
      ]);
      setPreferences(prefsData);
      setReminders(remindersData);
      setStatus("ready");
    } catch {
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function init() {
      try {
        const [prefsData, remindersData] = await Promise.all([
          getPreferences(),
          getReminderSettings(),
        ]);
        if (cancelled) return;
        setPreferences(prefsData);
        setReminders(remindersData);
        setStatus("ready");
      } catch {
        if (cancelled) return;
        setStatus("error");
      }
    }
    void init();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleToggleSwitch(kind: string, channel: "in_app" | "email") {
    if (!preferences) return;
    const previous = preferences.kinds.find(item => item.kind === kind);
    if (!previous || previous.required) return;

    const updated: KindPreference = {
      ...previous,
      [channel]: !previous[channel],
    };
    setSaveError(null);
    setPreferences(curr =>
      curr
        ? {
            ...curr,
            kinds: curr.kinds.map(item => (item.kind === kind ? updated : item)),
          }
        : curr
    );

    try {
      await putPreferences({ kinds: [updated] });
    } catch {
      setPreferences(curr =>
        curr
          ? {
              ...curr,
              kinds: curr.kinds.map(item => (item.kind === kind ? previous : item)),
            }
          : curr
      );
      setSaveError(NT.saveError);
    }
  }

  async function handleToggleMember(memberId: string) {
    if (!reminders) return;
    const previous = reminders.members.find(item => item.member_id === memberId);
    if (!previous) return;

    const nextOn = !previous.on;
    setSaveError(null);
    setReminders(curr =>
      curr
        ? {
            ...curr,
            members: curr.members.map(item =>
              item.member_id === memberId ? { ...item, on: nextOn } : item
            ),
          }
        : curr
    );

    try {
      await putReminderMember(memberId, { on: nextOn });
    } catch {
      setReminders(curr =>
        curr
          ? {
              ...curr,
              members: curr.members.map(item =>
                item.member_id === memberId ? { ...item, on: previous.on } : item
              ),
            }
          : curr
      );
      setSaveError(NT.saveError);
    }
  }

  async function handlePauseChange(event: ChangeEvent<HTMLInputElement>) {
    if (!preferences) return;
    const previousDate = preferences.snooze_until;
    const nextDate = event.target.value || null;
    setSaveError(null);
    setPreferences(curr => (curr ? { ...curr, snooze_until: nextDate } : curr));

    try {
      await putPreferences({ snooze_until: nextDate });
    } catch {
      setPreferences(curr => (curr ? { ...curr, snooze_until: previousDate } : curr));
      setSaveError(NT.saveError);
    }
  }

  return (
    <div className={styles.panel} data-testid="mf-nt-settings-page">
      <div className={styles.card}>
        <h2 className={styles.title}>{NT.settingsTitle}</h2>

        {status === "loading" ? (
          <div className={styles.skeletonWrap} aria-busy="true">
            <div className={styles.skeletonRow} />
            <div className={styles.skeletonRow} />
            <div className={styles.skeletonRow} />
          </div>
        ) : null}

        {status === "error" ? (
          <div className={styles.errorBox}>
            <div className={styles.alert} role="alert">
              {NT.loadError}
            </div>
            <button
              type="button"
              className={styles.retryBtn}
              data-clickable
              data-effect="reload-notification-settings"
              onClick={() => void load()}
            >
              {NT.retry}
            </button>
          </div>
        ) : null}

        {status === "ready" && preferences && reminders ? (
          <>
            <div className={styles.sub}>{NT.settingsSub(reminders.head_name)}</div>

            {saveError ? (
              <div className={styles.alert} role="alert">
                {saveError}
              </div>
            ) : null}

            <table className={styles.table}>
              <thead>
                <tr>
                  <th>{NT.colWhat}</th>
                  <th>{NT.colInApp}</th>
                  <th>{NT.colEmail}</th>
                </tr>
              </thead>
              <tbody>
                {preferences.kinds.map(preference => {
                  const meta = ROW_LABELS[preference.kind] ?? { label: preference.kind };
                  return (
                    <SettingsSwitchRow
                      key={preference.kind}
                      preference={preference}
                      label={meta.label}
                      sub={meta.sub}
                      onToggle={(kind, channel) => void handleToggleSwitch(kind, channel)}
                    />
                  );
                })}
              </tbody>
            </table>

            <div className={styles.bottomGrid}>
              <div>
                <div className={styles.fieldLabel}>{NT.remindAbout}</div>
                <div className={styles.chipsRow}>
                  {reminders.members.map(member => (
                    <button
                      key={member.member_id}
                      type="button"
                      aria-pressed={member.on}
                      data-testid={`mf-nt-remind-chip-${member.member_id}`}
                      data-clickable
                      data-effect="toggle-reminder-member"
                      className={`${styles.chip} ${styles.chipButton} ${
                        member.on ? styles.chipPos : styles.chipMuted
                      }`}
                      onClick={() => void handleToggleMember(member.member_id)}
                    >
                      {member.name}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label htmlFor="mf-nt-pause-input" className={styles.fieldLabel}>
                  {NT.pause}
                </label>
                <input
                  id="mf-nt-pause-input"
                  data-testid="mf-nt-pause-input"
                  type="date"
                  className={styles.dateInput}
                  placeholder={NT.pausePlaceholder}
                  value={preferences.snooze_until ?? ""}
                  onChange={event => void handlePauseChange(event)}
                />
              </div>
            </div>
          </>
        ) : null}

        <div className={styles.disc}>{NT.standardLine}</div>
      </div>
    </div>
  );
}
