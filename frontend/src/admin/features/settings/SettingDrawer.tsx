import { useEffect, useId, useState } from "react";
import type { HistoryRow, SettingValue } from "../../lib/adminModulesTypes";
import { Banner } from "../../ui/Banner";
import { Drawer } from "../../ui/Drawer";
import { ReasonField } from "../../ui/ReasonField";
import { fetchSettingHistory, scheduleSetting, settingKind, settingValueText, type SettingRow } from "./settingsApi";
import { settingsCopy as copy } from "./settingsCopy";
import "./settingsPage.css";

const JSON_KINDS = new Set(["json", "exit_load", "percent_list", "corporate_actions", "domain_list", "registrar_map"]);

function initialText(value: SettingValue, kind: string): string {
  if (value === null || value === undefined) return "";
  if (JSON_KINDS.has(kind) || typeof value === "object") return JSON.stringify(value, null, 2);
  return String(value);
}

// The allowed range under the value box, from the backend's min/max (no range, no hint).
export function rangeHint(min: string | null, max: string | null): string | null {
  if (min !== null && max !== null) return `Allowed: ${min} to ${max}`;
  if (min !== null) return `Allowed: ${min} or more`;
  if (max !== null) return `Allowed: up to ${max}`;
  return null;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatAdminDate(isoDate: string | null | undefined): string {
  if (!isoDate) return "—";
  const parts = isoDate.split("-");
  if (parts.length !== 3) return isoDate;
  const year = parts[0];
  const monthIdx = Number(parts[1]) - 1;
  const day = Number(parts[2]);
  if (!Number.isInteger(monthIdx) || monthIdx < 0 || monthIdx > 11 || !Number.isInteger(day)) {
    return isoDate;
  }
  return `${day} ${MONTHS[monthIdx]} ${year}`;
}

export interface SettingDrawerProps {
  setting: SettingRow;
  canWrite: boolean;
  today: string;
  onClose: () => void;
  onScheduled: (key: string, value: string, effectiveFrom: string) => void;
  /** An Owner's change needs no second approval (backend settings_admin.propose_setting). */
  ownerApproves?: boolean;
}

export function SettingDrawer({
  setting,
  canWrite,
  today,
  onClose,
  onScheduled,
  ownerApproves = false,
}: SettingDrawerProps) {
  const kind = settingKind(setting);
  const [history, setHistory] = useState<HistoryRow[]>([]);
  const [newValue, setNewValue] = useState(initialText(setting.value, kind));
  const [boolValue, setBoolValue] = useState<boolean | null>(typeof setting.value === "boolean" ? setting.value : null);
  // fix/admin-rc7: the date used to start empty, so a first try always failed; today is the usual choice.
  const [effectiveFrom, setEffectiveFrom] = useState(today);
  const [reason, setReason] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const valueId = useId();
  const dateId = useId();

  useEffect(() => {
    let active = true;
    setNewValue(initialText(setting.value, settingKind(setting)));
    setBoolValue(typeof setting.value === "boolean" ? setting.value : null);
    setEffectiveFrom(today);
    setReason("");
    setFormError(null);
    fetchSettingHistory(setting.key)
      .then((rows) => {
        if (active) setHistory(rows);
      })
      .catch(() => {
        if (active) setHistory([]);
      });
    return () => {
      active = false;
    };
  }, [setting.key, setting.value, setting.kind, today]);

  // The value as the backend wants it: a real true/false for switches, a string for numbers (decimals
  // must not pass through a float), parsed JSON for lists and maps. undefined = not valid.
  function valueToSend(): SettingValue | undefined {
    const trimmedValue = newValue.trim();
    if (kind === "bool") return boolValue === null ? undefined : boolValue;
    if (kind === "int" || kind === "decimal") {
      const parsed = Number(trimmedValue);
      const minVal = setting.min != null ? Number(setting.min) : null;
      const maxVal = setting.max != null ? Number(setting.max) : null;
      const ok = trimmedValue !== "" && Number.isFinite(parsed) && (kind !== "int" || Number.isInteger(parsed)) &&
        (minVal === null || parsed >= minVal) && (maxVal === null || parsed <= maxVal);
      return ok ? trimmedValue : undefined;
    }
    if (kind === "time") return /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(trimmedValue) ? trimmedValue : undefined;
    if (kind === "month_day") return /^\d{2}-\d{2}$/.test(trimmedValue) ? trimmedValue : undefined;
    if (kind === "str") return trimmedValue !== "" ? newValue : undefined;
    try {
      return JSON.parse(newValue) as SettingValue;
    } catch {
      return undefined;
    }
  }

  async function handleSubmit() {
    const value = valueToSend();
    const trimmedReason = reason.trim();
    const dateValid = /^\d{4}-\d{2}-\d{2}$/.test(effectiveFrom) && effectiveFrom >= today;

    if (value === undefined || !dateValid || !trimmedReason) {
      setFormError(copy.NEW_invalid);
      return;
    }

    setSubmitting(true);
    setFormError(null);
    try {
      await scheduleSetting(setting.key, {
        value,
        effective_from: effectiveFrom,
        reason: trimmedReason,
      });
      onScheduled(setting.key, settingValueText(value), effectiveFrom);
      onClose();
    } catch {
      setFormError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Drawer title={setting.key} onClose={onClose} closeLabel={copy.cancel} testId="mf-ad-settings-drawer">
      {setting.key === "overview.small_holding_pct" ? (
        <div className="ufa-set-desc">{copy.smallHoldingDescription}</div>
      ) : null}

      <div className="ufa-card ufa-set-hist-card">
        <div className="ufa-eyebrow ufa-set-hist-title">{copy.history}</div>
        {history.map((item, idx) => (
          <div key={`${item.state}-${idx}`} className="ufa-set-hist-row">
            <div>
              <div>
                <b>{item.state === "seed" ? "—" : settingValueText(item.value)}</b>{" "}
                <span className="ufa-set-xs-mu">
                  {item.from_ ? `${formatAdminDate(item.from_)} →` : copy.created}
                </span>
              </div>
              <div className="ufa-set-xs-mu">
                {item.state === "seed" ? item.reason : `${item.by} · "${item.reason}"`}
              </div>
            </div>
            <span
              className={`ufa-chip ${
                item.state === "now"
                  ? "ufa-set-chip-pos"
                  : item.state === "scheduled"
                    ? "ufa-set-chip-info"
                    : "ufa-set-chip-muted"
              }`}
            >
              {item.state === "now" ? copy.now : item.state === "seed" ? copy.seed : item.state}
            </span>
          </div>
        ))}
      </div>

      {canWrite ? (
        <>
          <div className="ufa-eyebrow">{copy.scheduleNew}</div>
          {ownerApproves ? <div className="ufa-hint" data-testid="mf-ad-settings-owner-note">{copy.NEW_ownerNote}</div> : null}
          <div className="ufa-set-form-grid">
            <div>
              {kind === "bool" ? (
                <>
                  <div className="ufa-lbl" id={valueId}>{copy.newValue}</div>
                  <div className="ufa-set-bool" role="radiogroup" aria-labelledby={valueId}>
                    {([true, false] as const).map((option) => (
                      <button
                        key={String(option)}
                        type="button"
                        role="radio"
                        aria-checked={boolValue === option}
                        className={`ufa-set-bool-opt${boolValue === option ? " is-on" : ""}`}
                        data-testid={option ? "mf-ad-settings-bool-on" : "mf-ad-settings-bool-off"}
                        data-clickable=""
                        data-effect="pick-setting-value"
                        onClick={() => setBoolValue(option)}
                      >
                        {option ? copy.NEW_on : copy.NEW_off}
                      </button>
                    ))}
                  </div>
                </>
              ) : (
                <>
                  <label htmlFor={valueId} className="ufa-lbl">
                    {copy.newValue}
                  </label>
                  {kind === "int" || kind === "decimal" ? (
                    <input
                      id={valueId}
                      type="number"
                      step={kind === "int" ? "1" : "any"}
                      className="ufa-inp ufa-set-inp"
                      value={newValue}
                      onChange={(e) => setNewValue(e.target.value)}
                    />
                  ) : kind === "time" || kind === "month_day" ? (
                    <input
                      id={valueId}
                      type="text"
                      placeholder={kind === "time" ? "HH:MM" : "MM-DD"}
                      className="ufa-inp ufa-set-inp"
                      value={newValue}
                      onChange={(e) => setNewValue(e.target.value)}
                    />
                  ) : (
                    <textarea
                      id={valueId}
                      rows={kind === "str" ? 3 : 6}
                      className="ufa-inp ufa-set-inp ufa-set-ta"
                      value={newValue}
                      onChange={(e) => setNewValue(e.target.value)}
                    />
                  )}
                  {kind === "int" || kind === "decimal" ? (
                    rangeHint(setting.min, setting.max) ? <div className="ufa-hint">{rangeHint(setting.min, setting.max)}</div> : null
                  ) : JSON_KINDS.has(kind) ? (
                    <div className="ufa-hint">{copy.NEW_jsonHint}</div>
                  ) : null}
                </>
              )}
            </div>
            <div>
              <label htmlFor={dateId} className="ufa-lbl">
                {copy.effectiveFrom}
              </label>
              <input
                id={dateId}
                type="date"
                className="ufa-inp ufa-set-inp"
                value={effectiveFrom}
                onChange={(e) => setEffectiveFrom(e.target.value)}
              />
              <div className="ufa-hint">{copy.dateHint}</div>
            </div>
          </div>

          <ReasonField
            value={reason}
            onChange={setReason}
            label={copy.reason}
            requiredLabel={copy.required}
            hint={copy.reasonHint}
            placeholder={copy.reasonExample}
          />

          {formError ? <Banner tone="neg" role="alert">{formError}</Banner> : null}

          <div className="ufa-set-drw-footer">
            <button
              type="button"
              className="ufa-btn ufa-set-drw-submit"
              data-testid="mf-ad-settings-schedule"
              data-clickable=""
              data-effect="schedule-setting"
              disabled={submitting}
              onClick={handleSubmit}
            >
              {copy.submit}
            </button>
            <button
              type="button"
              className="ufa-btn ufa-btn-o"
              data-clickable=""
              data-effect="close-drawer"
              onClick={onClose}
            >
              {copy.cancel}
            </button>
          </div>
        </>
      ) : null}
    </Drawer>
  );
}
