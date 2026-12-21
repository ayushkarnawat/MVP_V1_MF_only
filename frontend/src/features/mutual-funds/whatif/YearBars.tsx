import { compareDecimalStrings } from "../../../lib/decimal";
import { WHAT_IF_COPY } from "./whatIfCopy";
import { barHeightPx, lakhLabel } from "./whatIfLogic";

export function YearBars({ projection }: { projection: string[] }) {
  const maxVal = projection.reduce(
    (best, cur) => (compareDecimalStrings(cur, best) > 0 ? cur : best),
    "0"
  );

  return (
    <div className="wi-cd" style={{ padding: "16px 20px" }}>
      <div className="wi-h3" style={{ marginBottom: 10 }}>
        {WHAT_IF_COPY.projectionTitle}
      </div>

      <div data-testid="mf-wi-year-bars" className="wi-bars">
        {projection.map((value, index) => {
          const year = index + 1;
          const height = barHeightPx(value, maxVal);
          return (
            <div key={year} data-testid={`mf-wi-year-bar-${year}`} className="wi-bar-col">
              <span className="wi-xs wi-num">{lakhLabel(value, 1, false)}</span>
              <i className="wi-bar" style={{ height: `${height}px` }} />
              <span className="wi-xs wi-mu">{year}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
