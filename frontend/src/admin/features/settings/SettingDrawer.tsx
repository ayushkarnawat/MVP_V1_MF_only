import { useEffect, useId, useState } from "react";
import type { HistoryRow } from "../../lib/adminModulesTypes";
import { Banner } from "../../ui/Banner";
import { Drawer } from "../../ui/Drawer";
import { ReasonField } from "../../ui/ReasonField";
import { fetchSettingHistory, scheduleSetting, settingValueText, type SettingRow } from "./settingsApi";
import { settingsCopy as copy } from "./settingsCopy";
import "./settingsPage.css";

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
}

export function SettingDrawer({
  setting,
  canWrite,
  today,
  onClose,
  onScheduled,
}: SettingDrawerProps) {
  const [history, setHistory] = useState<HistoryRow[]>([]);
  const [newValue, setNewValue] = useState(String(setting.value ?? ""));
  const [effectiveFrom, setEffectiveFrom] = useState("");
  const [reason, setReason] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const valueId = useId();
  const dateId = useId();

  useEffect(() => {
    let active = true;
    setNewValue(String(setting.value ?? ""));
    setEffectiveFrom("");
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
  }, [setting.key, setting.value]);

  async function handleSubmit() {
    const trimmedValue = newValue.trim();
    const parsed = Number(trimmedValue);
    const minVal = setting.min != null ? Number(setting.min) : null;
    const maxVal = setting.max != null ? Number(setting.max) : null;
    const trimmedReason = reason.trim();

    const valueValid =
      trimmedValue !== "" &&
      Number.isFinite(parsed) &&
      (minVal === null || parsed >= minVal) &&
      (maxVal === null || parsed <= maxVal);
    const dateValid = /^\d{4}-\d{2}-\d{2}$/.test(effectiveFrom) && effectiveFrom >= today;

    if (!valueValid || !dateValid || !trimmedReason) {
      setFormError(copy.NEW_invalid);
      return;
    }

    setSubmitting(true);
    setFormError(null);
    try {
      await scheduleSetting(setting.key, {
        value: trimmedValue,
        effective_from: effectiveFrom,
        reason: trimmedReason,
      });
      onScheduled(setting.key, trimmedValue, effectiveFrom);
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
        <div className="ad-set-desc">{copy.smallHoldingDescription}</div>
      ) : null}

      <div className="ad-card ad-set-hist-card">
        <div className="ad-eyebrow ad-set-hist-title">{copy.history}</div>
        {history.map((item, idx) => (
          <div key={`${item.state}-${idx}`} className="ad-set-hist-row">
            <div>
              <div>
                <b>{item.state === "seed" ? "—" : settingValueText(item.value)}</b>{" "}
                <span className="ad-set-xs-mu">
                  {item.from_ ? `${formatAdminDate(item.from_)} →` : copy.created}
                </span>
              </div>
              <div className="ad-set-xs-mu">
                {item.state === "seed" ? item.reason : `${item.by} · "${item.reason}"`}
              </div>
            </div>
            <span
              className={`ad-chip ${
                item.state === "now"
                  ? "ad-set-chip-pos"
                  : item.state === "scheduled"
                    ? "ad-set-chip-info"
                    : "ad-set-chip-muted"
              }`}
            >
              {item.state === "now" ? copy.now : item.state === "seed" ? copy.seed : item.state}
            </span>
          </div>
        ))}
      </div>

      {canWrite ? (
        <>
          <div className="ad-eyebrow">{copy.scheduleNew}</div>
          <div className="ad-set-form-grid">
            <div>
              <label htmlFor={valueId} className="ad-lbl">
                {copy.newValue}
              </label>
              <input
                id={valueId}
                type="number"
                step="any"
                className="ad-inp ad-set-inp"
                value={newValue}
                onChange={(e) => setNewValue(e.target.value)}
              />
              <div className="ad-hint">{copy.valueHint}</div>
            </div>
            <div>
              <label htmlFor={dateId} className="ad-lbl">
                {copy.effectiveFrom}
              </label>
              <input
                id={dateId}
                type="date"
                className="ad-inp ad-set-inp"
                value={effectiveFrom}
                onChange={(e) => setEffectiveFrom(e.target.value)}
              />
              <div className="ad-hint">{copy.dateHint}</div>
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

          <div className="ad-set-drw-footer">
            <button
              type="button"
              className="ad-btn ad-set-drw-submit"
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
              className="ad-btn ad-btn-o"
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
