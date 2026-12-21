import type { DataBar } from "../../lib/adminTypes";
import { todayCopy as copy } from "./todayCopy";

interface DataThisMonthProps {
  bars: DataBar[];
}

export function DataThisMonth({ bars }: DataThisMonthProps) {
  return (
    <section className="ufa-today-card">
      <h3 className="ufa-today-h3 ufa-today-h3-spaced">{copy.dataThisMonth}</h3>
      {bars.length === 0 ? (
        // No Today provider reports monthly bars yet (backend today_modules.py), so the list is
        // always empty for now: say so instead of drawing a blank card.
        <div className="ufa-today-empty" data-testid="mf-ad-today-bars-empty">{copy.NEW_noData}</div>
      ) : null}
      <div>
        {bars.map((bar) => (
          <div
            key={bar.label}
            className="ufa-today-bar-item"
            data-testid="mf-ad-today-bar"
          >
            <div className="ufa-today-bar-label">
              <span>{bar.label}</span>
              <span className="ufa-today-bar-val">{bar.value_text}</span>
            </div>
            <div className="ufa-today-bar-track">
              <div
                className="ufa-today-bar-fill"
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
