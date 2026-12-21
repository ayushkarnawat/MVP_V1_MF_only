import { useEffect, useState } from "react";
import type { TodayTile } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { fetchSystem, type SystemData } from "./systemApi";
import { systemCopy as copy } from "./systemCopy";
import "./systemPage.css";

export interface SystemPageProps {
  initialData?: SystemData;
}

export function SystemPage({ initialData }: SystemPageProps) {
  const [tiles, setTiles] = useState<TodayTile[]>(initialData?.tiles ?? []);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchSystem()
      .then((data) => {
        if (active) setTiles(data.tiles);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof Error ? err.message : copy.title);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  const kpiItems: KpiTileItem[] = tiles.map((tile, index) => ({
    key: tile.key,
    label: tile.label || copy.tileLabels[index] || tile.key,
    value: tile.value,
    tone: tile.tone,
    // No fallback to the mockup's example notes: they read as real values ("SES_FEEDBACK_TOPIC missing").
    note: tile.note,
  }));

  return (
    <div className="ufa-sys-page">
      <div className="ufa-sys-ph">
        <div>
          <h1 className="ufa-sys-h1">{copy.title}</h1>
          <div className="ufa-sys-sub">{copy.subtitle}</div>
        </div>
      </div>

      {loadError ? (
        <div className="ufa-sys-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      <KpiTiles columns={3} tileTestId="mf-ad-system-tile" tiles={kpiItems} />
    </div>
  );
}
