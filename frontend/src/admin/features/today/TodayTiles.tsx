import type { TodayTile } from "../../lib/adminTypes";

interface TodayTilesProps {
  tiles: TodayTile[];
}

export function TodayTiles({ tiles }: TodayTilesProps) {
  return (
    <div className="ufa-today-tiles">
      {tiles.map((tile) => (
        <div
          key={tile.key}
          className="ufa-today-card ufa-today-tile"
          data-testid="mf-ad-today-tile"
          data-tone={tile.tone}
        >
          <div className="ufa-today-eyebrow">{tile.label}</div>
          <div className="ufa-today-tile-val" data-tone={tile.tone}>
            {tile.value}
          </div>
          {tile.note ? <div className="ufa-today-tile-note">{tile.note}</div> : null}
        </div>
      ))}
    </div>
  );
}
