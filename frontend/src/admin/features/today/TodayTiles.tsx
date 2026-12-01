import type { TodayTile } from "../../lib/adminTypes";

interface TodayTilesProps {
  tiles: TodayTile[];
}

export function TodayTiles({ tiles }: TodayTilesProps) {
  return (
    <div className="ad-today-tiles">
      {tiles.map((tile) => (
        <div
          key={tile.key}
          className="ad-today-card ad-today-tile"
          data-testid="mf-ad-today-tile"
          data-tone={tile.tone}
        >
          <div className="ad-today-eyebrow">{tile.label}</div>
          <div className="ad-today-tile-val" data-tone={tile.tone}>
            {tile.value}
          </div>
          {tile.note ? <div className="ad-today-tile-note">{tile.note}</div> : null}
        </div>
      ))}
    </div>
  );
}
