import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Segmented } from "../../ui/Segmented";
import { formatAdminDate, SettingDrawer } from "./SettingDrawer";
import { fetchSettings, type SettingRow } from "./settingsApi";
import { settingsCopy as copy } from "./settingsCopy";
import "./settingsPage.css";

export interface SettingsPageProps {
  initialData?: SettingRow[];
  me?: AdminMe;
  now?: string;
}

export function SettingsPage({ initialData, me, now }: SettingsPageProps) {
  const navigate = useNavigate();
  const [rows, setRows] = useState<SettingRow[]>(initialData ?? []);
  const [selected, setSelected] = useState<SettingRow | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const today = now ?? new Date().toISOString().slice(0, 10);
  const canWrite = Boolean(
    me &&
      me.role !== "support" &&
      (me.permissions.includes("settings.draft") || me.permissions.includes("settings.approve")),
  );

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchSettings()
      .then((data) => {
        if (active) setRows(data);
      })
      .catch(() => {
        if (active) setLoadError(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function handleScheduled(key: string, value: string, effectiveFrom: string) {
    setRows((prev) =>
      prev.map((row) =>
        row.key === key
          ? { ...row, next_change: `${value} from ${formatAdminDate(effectiveFrom)}` }
          : row,
      ),
    );
    setStatusMessage(copy.NEW_saved);
  }

  const tableRows = rows.map((row) => [
    <span key="k" className="ad-set-mono">
      {row.key}
    </span>,
    row.used_by,
    row.value_text,
    formatAdminDate(row.since),
    row.next_change !== "—" ? (
      <span key="n" className="ad-chip ad-set-chip-info">
        {row.next_change}
      </span>
    ) : (
      row.next_change
    ),
    <button
      key="h"
      type="button"
      className="ad-set-lnk"
      data-clickable=""
      data-effect="open-history"
      onClick={() => setSelected(row)}
    >
      {copy.history}
    </button>,
  ]);

  return (
    <div>
      <div className="ad-set-ph">
        <div>
          <h1 className="ad-set-h1">{copy.title}</h1>
          <div className="ad-set-sub">{copy.subtitle}</div>
        </div>
        {canWrite ? (
          <button
            type="button"
            className="ad-btn ad-btn-s"
            data-clickable=""
            data-effect="open-schedule"
            onClick={() => {
              if (rows[0]) setSelected(rows[0]);
            }}
          >
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M12 5v14M5 12h14" />
            </svg>
            {copy.schedule}
          </button>
        ) : null}
      </div>

      <Segmented
        value="settings"
        onChange={(next) => {
          if (next === "tax-rules") navigate("/admin/settings/tax-rules");
        }}
        items={[
          { value: "settings", label: copy.segments[0] },
          { value: "tax-rules", label: copy.segments[1] },
        ]}
      />

      {statusMessage ? (
        <div className="ad-set-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      {loadError ? (
        <div className="ad-set-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      <DataTable
        compact
        heads={[...copy.headers]}
        rows={tableRows}
        rowTestIds={rows.map(() => "mf-ad-settings-row")}
      />

      {selected ? (
        <SettingDrawer
          setting={selected}
          canWrite={canWrite}
          today={today}
          onClose={() => setSelected(null)}
          onScheduled={handleScheduled}
        />
      ) : null}
    </div>
  );
}
