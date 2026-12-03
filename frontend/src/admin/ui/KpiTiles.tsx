import "./adminUi.css";

export type KpiTone = "neutral" | "pos" | "warn" | "neg" | "info";

export interface KpiTileItem {
  key: string;
  label: string;
  value: string | number;
  tone?: KpiTone;
  note?: string;
  testId?: string;
}

export interface KpiTilesProps {
  tiles: KpiTileItem[];
  columns?: number;
  tileTestId?: string;
}

export function KpiTiles({ tiles, columns, tileTestId }: KpiTilesProps) {
  const cols = columns ?? (tiles.length || 1);
  return (
    <div
      className="ad-kpi-grid"
      style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}
    >
      {tiles.map((tile) => {
        const tone = tile.tone ?? "neutral";
        return (
          <div
            key={tile.key}
            className="ad-card ad-kpi-tile"
            data-tone={tone}
            data-testid={tile.testId ?? tileTestId}
          >
            <div className="ad-eyebrow">{tile.label}</div>
            <div className={`ad-kpi-val ad-tone-${tone}`}>{tile.value}</div>
            {tile.note ? <div className="ad-kpi-note">{tile.note}</div> : null}
          </div>
        );
      })}
    </div>
  );
}
