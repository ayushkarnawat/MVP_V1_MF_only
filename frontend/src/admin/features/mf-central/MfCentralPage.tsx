import { useEffect, useState } from "react";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { fetchMfCentral, type MfcData } from "./mfCentralApi";
import { mfCentralCopy as copy } from "./mfCentralCopy";
import "./mfCentralPage.css";

export interface MfCentralPageProps {
  initialData?: MfcData | null;
  me?: AdminMe;
}

export function MfCentralPage({ initialData, me }: MfCentralPageProps) {
  const flagEnabled = me ? me.features.mfcentral : true;
  const [data, setData] = useState<MfcData | null>(initialData ?? null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    if (!flagEnabled || initialData !== undefined) return;
    let active = true;
    setLoadError(null);
    fetchMfCentral()
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) setLoadError(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [flagEnabled, initialData, reloadTick]);

  if (!flagEnabled || initialData === null) {
    return null;
  }

  if (loadError) {
    return (
      <Banner tone="neg" role="alert">
        <div className="ufa-mfc-err">
          <span>{loadError}</span>
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-clickable=""
            data-effect="retry-mf-central"
            onClick={() => setReloadTick((n) => n + 1)}
          >
            {copy.NEW_retry}
          </button>
        </div>
      </Banner>
    );
  }

  if (!data) {
    return null;
  }

  const tiles: KpiTileItem[] = [
    { key: "used", label: copy.NEW_used, value: data.used.toLocaleString("en-US") },
    { key: "limit", label: copy.NEW_limit, value: data.limit.toLocaleString("en-US") },
    { key: "pct", label: copy.NEW_percent, value: `${data.pct}%` },
  ];

  const policyRows: [string, string][] = [
    [copy.NEW_memberPulls, String(data.policy.member_pulls)],
    [copy.NEW_memberPeriod, String(data.policy.member_period_days)],
    [copy.NEW_familyPulls, String(data.policy.family_pulls_per_month)],
    [copy.NEW_reserve, String(data.policy.reserve)],
    [copy.NEW_yearStart, data.policy.year_start],
  ];

  return (
    <div>
      <div className="ufa-mfc-ph">
        <div>
          <h1 className="ufa-mfc-h1">{copy.NEW_title}</h1>
          <div className="ufa-mfc-sub">{copy.NEW_subtitle}</div>
        </div>
      </div>

      <KpiTiles columns={3} tiles={tiles} tileTestId="mf-ad-mfc-tile" />

      <div className="ufa-mfc-grid">
        <div>
          <h2 className="ufa-mfc-section-title">{copy.NEW_byDay}</h2>
          <DataTable
            compact
            heads={[copy.NEW_day, copy.NEW_hits]}
            rows={data.by_day.map((row) => [row.date, String(row.used)])}
            empty={<div className="ufa-mfc-empty">{copy.NEW_empty}</div>}
          />
        </div>

        <div>
          <h2 className="ufa-mfc-section-title">{copy.NEW_byMember}</h2>
          <DataTable
            compact
            heads={[copy.NEW_member, copy.NEW_hits]}
            rows={data.by_member.map((row) => [row.member_label, String(row.used)])}
            rowTestIds={data.by_member.map(() => "mf-ad-mfc-member-row")}
            empty={<div className="ufa-mfc-empty">{copy.NEW_empty}</div>}
          />
        </div>

        <div className="ufa-card">
          <h2 className="ufa-mfc-section-title">{copy.NEW_policy}</h2>
          {policyRows.map(([label, val]) => (
            <div key={label} className="ufa-mfc-rw">
              <span>{label}</span>
              <b>{val}</b>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
