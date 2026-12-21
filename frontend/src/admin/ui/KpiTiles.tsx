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
      className="ufa-kpi-grid"
      style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}
    >
      {tiles.map((tile) => {
        const tone = tile.tone ?? "neutral";
        return (
          <div
            key={tile.key}
            className="ufa-card ufa-kpi-tile"
            data-tone={tone}
            data-testid={tile.testId ?? tileTestId}
          >
            <div className="ufa-eyebrow">{tile.label}</div>
            <div className={`ufa-kpi-val ufa-tone-${tone}`}>{tile.value}</div>
            {tile.note ? <div className="ufa-kpi-note">{tile.note}</div> : null}
          </div>
        );
      })}
    </div>
  );
}
