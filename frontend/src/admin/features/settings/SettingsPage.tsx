import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Segmented } from "../../ui/Segmented";
import { formatAdminDate, SettingDrawer } from "./SettingDrawer";
import { fetchSettings, type SettingRow } from "./settingsApi";
import { settingsCopy as copy } from "./settingsCopy";
import "./settingsPage.css";

function localToday(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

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

  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(!initialData);
  // Local date, not UTC: in IST the UTC date is still yesterday until 05:30, and the backend refuses
  // a change dated before today.
  const today = now ?? localToday();
  const canWrite = Boolean(
    me &&
      me.role !== "support" &&
      (me.permissions.includes("settings.draft") || me.permissions.includes("settings.approve")),
  );
  const isOwner = me?.role === "owner";
  const wantedKey = searchParams.get("key");

  function load() {
    return fetchSettings().then((data) => {
      setRows(data);
      setLoadError(null);
    });
  }

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchSettings()
      .then((data) => {
        if (active) setRows(data);
      })
      .catch(() => {
        if (active) setLoadError(copy.NEW_loadError);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  // fix/admin-rc7: the top search opens a setting as /admin/settings?key=<key>.
  useEffect(() => {
    if (!wantedKey) return;
    const row = rows.find((candidate) => candidate.key === wantedKey);
    if (row) setSelected(row);
  }, [wantedKey, rows]);

  function handleScheduled(key: string, value: string, effectiveFrom: string) {
    setRows((prev) =>
      prev.map((row) =>
        row.key === key
          ? { ...row, next_change: `${value} from ${formatAdminDate(effectiveFrom)}` }
          : row,
      ),
    );
    setStatusMessage(isOwner ? copy.NEW_savedOwner(key, formatAdminDate(effectiveFrom)) : copy.NEW_savedProposal(key));
    // Show what the server now holds (an Owner's change dated today is already the value now).
    if (!initialData) void load().catch(() => {});
  }

  const tableRows = rows.map((row) => [
    <span key="k" className="ufa-set-mono">
      {row.key}
    </span>,
    row.used_by,
    row.value_text,
    formatAdminDate(row.since),
    row.next_change !== "—" ? (
      <span key="n" className="ufa-chip ufa-set-chip-info">
        {row.next_change}
      </span>
    ) : (
      row.next_change
    ),
    <span key="h" className="ufa-set-actions">
      {canWrite ? (
        <button
          type="button"
          className="ufa-set-edit"
          data-testid="mf-ad-settings-edit"
          data-clickable=""
          data-effect="open-change"
          aria-label={`${isOwner ? copy.NEW_change : copy.NEW_propose} ${row.key}`}
          onClick={() => setSelected(row)}
        >
          {isOwner ? copy.NEW_change : copy.NEW_propose}
        </button>
      ) : null}
      <button
        type="button"
        className="ufa-set-lnk"
        data-clickable=""
        data-effect="open-history"
        onClick={() => setSelected(row)}
      >
        {copy.history}
      </button>
    </span>,
  ]);

  return (
    <div>
      <div className="ufa-set-ph">
        <div>
          <h1 className="ufa-set-h1">{copy.title}</h1>
          <div className="ufa-set-sub">{copy.subtitle}</div>
        </div>
        {canWrite ? (
          <button
            type="button"
            className="ufa-btn ufa-btn-s"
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
          // The mockup's count ("· 14") was fixed text; the real list is longer, so count it.
          { value: "settings", label: rows.length ? copy.NEW_segmentSettings(rows.length) : copy.segments[0] },
          { value: "tax-rules", label: copy.segments[1] },
        ]}
      />

      <div className="ufa-set-note" data-testid="mf-ad-settings-note">
        {!canWrite ? copy.NEW_pageNoteReadOnly : isOwner ? copy.NEW_pageNoteOwner : copy.NEW_pageNoteOther}
      </div>

      {loading ? <div className="ufa-set-note" role="status">{copy.NEW_loading}</div> : null}

      {statusMessage ? (
        <div className="ufa-set-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      {loadError ? (
        <div className="ufa-set-status">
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
          ownerApproves={isOwner}
        />
      ) : null}
    </div>
  );
}
