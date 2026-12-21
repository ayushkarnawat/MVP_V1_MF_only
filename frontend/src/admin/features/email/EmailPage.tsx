import { useEffect, useState } from "react";
import { Link } from "react-router";
import type { BannerRecord } from "../../lib/adminModulesTypes";
import type { AdminMe, TodayTile } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Drawer } from "../../ui/Drawer";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { BannerEditor } from "./BannerEditor";
import { SuppressionsPanel } from "./SuppressionsPanel";
import { fetchEmailLog, fetchEmailTiles, type EmailData, type EmailRow } from "./emailApi";
import { emailCopy as copy } from "./emailCopy";
import "./emailPage.css";

export interface EmailPageProps {
  initialData?: EmailData;
  me?: AdminMe;
}

function outcomeChipClass(cameBack: string): string {
  const lower = cameBack.toLowerCase();
  if (lower.includes("bounced")) return "ufa-chip ufa-chip-neg";
  if (lower.includes("complaint")) return "ufa-chip ufa-em-chip-warn";
  return "ufa-chip ufa-em-chip-pos";
}

export function EmailPage({ initialData, me }: EmailPageProps) {
  const [tiles, setTiles] = useState<TodayTile[]>(initialData?.tiles ?? []);
  const [rows, setRows] = useState<EmailRow[]>(initialData?.rows ?? []);
  const [bannerRecord, setBannerRecord] = useState<BannerRecord | null>(null);
  const [bannerOpen, setBannerOpen] = useState(false);
  const [suppressOpen, setSuppressOpen] = useState(false);
  const [suppressTarget, setSuppressTarget] = useState("");
  const [sentOnly, setSentOnly] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const canWrite = me ? me.role !== "support" : false;

  useEffect(() => {
    if (initialData) return;
    let active = true;
    Promise.all([fetchEmailTiles(), fetchEmailLog(undefined, sentOnly ? "sent" : undefined)])
      .then(([nextTiles, nextRows]) => {
        if (!active) return;
        setTiles(nextTiles);
        setRows(nextRows);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof Error ? err.message : copy.title);
      });
    return () => {
      active = false;
    };
  }, [initialData, sentOnly]);

  const kpiItems: KpiTileItem[] = tiles.map((tile, index) => ({
    key: tile.key,
    // The tile's own label and note win: the copy's notes include a sample "0.4%"
    // that must not replace the real bounce rate.
    label: tile.label || copy.tileLabels[index],
    value: tile.value,
    tone: tile.tone,
    note: tile.note || copy.tileNotes[index],
  }));

  const tableRows = rows.map((row) => {
    const actionCell = !row.action_label ? null : row.action_label === copy.account ? (
      <Link to="/admin/users" className="ufa-em-lnk">
        {row.action_label}
      </Link>
    ) : canWrite ? (
      <button
        type="button"
        className="ufa-em-lnk"
        data-clickable=""
        data-effect="open-suppression"
        onClick={() => {
          setSuppressTarget("");
          setSuppressOpen(true);
        }}
      >
        {row.action_label}
      </button>
    ) : (
      <span>{row.action_label}</span>
    );

    return [
      row.at_label,
      row.to_masked,
      row.email_label,
      <span key="outcome" className={outcomeChipClass(row.came_back)}>
        {row.came_back}
      </span>,
      actionCell,
    ];
  });

  return (
    <div className="ufa-em-page">
      <div className="ufa-em-ph">
        <div>
          <h1 className="ufa-em-h1">{copy.title}</h1>
          <div className="ufa-em-sub">{copy.subtitle}</div>
        </div>
        {canWrite ? (
          <div className="ufa-em-actions">
            <button
              type="button"
              className="ufa-btn ufa-btn-o ufa-btn-s"
              data-clickable=""
              data-effect="open-suppressions"
              onClick={() => {
                setSuppressTarget("");
                setSuppressOpen(true);
              }}
            >
              {copy.NEW_suppressions}
            </button>
            <button
              type="button"
              className="ufa-btn ufa-btn-s"
              data-testid="mf-ad-email-banner-edit"
              data-clickable=""
              data-effect="open-banner-editor"
              onClick={() => setBannerOpen(true)}
            >
              {copy.NEW_editBanner}
            </button>
          </div>
        ) : null}
      </div>

      {loadError ? (
        <div className="ufa-em-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      <KpiTiles columns={4} tileTestId="mf-ad-email-tile" tiles={kpiItems} />

      <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: "8px" }}>
        <label className="ufa-em-sent-only" style={{ display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "13px", cursor: "pointer" }}>
          <input
            type="checkbox"
            data-testid="qf-admin-email-sent-only"
            checked={sentOnly}
            onChange={(e) => setSentOnly(e.target.checked)}
          />
          <span>{copy.sentOnly}</span>
        </label>
      </div>

      <DataTable
        heads={[...copy.headers, ""]}
        rows={tableRows}
        rowTestIds={rows.map(() => "mf-ad-email-row")}
      />

      {bannerOpen ? (
        <Drawer title={copy.NEW_editBanner} onClose={() => setBannerOpen(false)}>
          <BannerEditor
            initialData={bannerRecord}
            onSaved={(saved) => {
              setBannerRecord(saved);
              setBannerOpen(false);
            }}
            onCancel={() => setBannerOpen(false)}
          />
        </Drawer>
      ) : null}

      {suppressOpen ? (
        <Drawer title={copy.NEW_suppressions} onClose={() => setSuppressOpen(false)}>
          <SuppressionsPanel
            initialEmail={suppressTarget}
            onSaved={() => setSuppressOpen(false)}
            onCancel={() => setSuppressOpen(false)}
          />
        </Drawer>
      ) : null}
    </div>
  );
}
