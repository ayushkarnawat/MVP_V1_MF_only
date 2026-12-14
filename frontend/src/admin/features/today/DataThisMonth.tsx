import type { DataBar } from "../../lib/adminTypes";
import { todayCopy as copy } from "./todayCopy";

interface DataThisMonthProps {
  bars: DataBar[];
}

export function DataThisMonth({ bars }: DataThisMonthProps) {
  return (
    <section className="ad-today-card">
      <h3 className="ad-today-h3 ad-today-h3-spaced">{copy.dataThisMonth}</h3>
      {bars.length === 0 ? (
        // No Today provider reports monthly bars yet (backend today_modules.py), so the list is
        // always empty for now: say so instead of drawing a blank card.
        <div className="ad-today-empty" data-testid="mf-ad-today-bars-empty">{copy.NEW_noData}</div>
      ) : null}
      <div>
        {bars.map((bar) => (
          <div
            key={bar.label}
            className="ad-today-bar-item"
            data-testid="mf-ad-today-bar"
          >
            <div className="ad-today-bar-label">
              <span>{bar.label}</span>
              <span className="ad-today-bar-val">{bar.value_text}</span>
            </div>
            <div className="ad-today-bar-track">
              <div
                className="ad-today-bar-fill"
                data-tone={bar.tone}
                style={{ width: `${Math.max(0, Math.min(100, bar.pct))}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
