import { compareDecimalStrings } from "../../../lib/decimal";
import { WHAT_IF_COPY } from "./whatIfCopy";
import { heatAlpha, heatSign, lakhLabel } from "./whatIfLogic";

export interface SensitivityGridProps {
  grid: string[][];
  keepAxis: string[];
  switchAxis: string[];
  keepCagr: string;
  switchCagr: string;
}

export function SensitivityGrid({
  grid,
  keepAxis,
  switchAxis,
  keepCagr,
  switchCagr,
}: SensitivityGridProps) {
  const selectedRow = keepCagr
    ? keepAxis.findIndex(val => compareDecimalStrings(val, keepCagr) === 0)
    : -1;
  const selectedCol = switchCagr
    ? switchAxis.findIndex(val => compareDecimalStrings(val, switchCagr) === 0)
    : -1;

  return (
    <div className="wi-cd" style={{ padding: "16px 20px" }}>
      <div className="wi-h3" style={{ marginBottom: 8 }}>
        {WHAT_IF_COPY.gridTitle}{" "}
        <span className="wi-xs wi-mu" style={{ fontWeight: 500 }}>
          {WHAT_IF_COPY.gridAxes}
        </span>
      </div>

      <div className="wi-table-wrap">
        <table data-testid="mf-wi-grid" className="wi-table wi-heat">
          <thead>
            <tr>
              <th aria-label="Keep return" />
              {switchAxis.map((val, colIndex) => (
                <th key={colIndex} style={{ textAlign: "center" }}>
                  {val}%
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {grid.map((row, rowIndex) => (
              <tr key={rowIndex}>
                <td className="wi-b6">{keepAxis[rowIndex]}%</td>
                {row.map((cell, colIndex) => {
                  const label = lakhLabel(cell, 2, true);
                  const alpha = heatAlpha(label);
                  const sign = heatSign(label);
                  const pct = Math.round(alpha * 100);
                  const background =
                    sign === "pos"
                      ? `color-mix(in srgb, var(--pos) ${pct}%, transparent)`
                      : `color-mix(in srgb, var(--warn) ${pct}%, transparent)`;
                  const isSelected = rowIndex === selectedRow && colIndex === selectedCol;

                  return (
                    <td
                      key={colIndex}
                      data-testid={`mf-wi-grid-cell-${rowIndex}-${colIndex}`}
                      className="h"
                      style={{
                        background,
                        ...(isSelected
                          ? { outline: "2px solid var(--ui-text)", outlineOffset: "-2px" }
                          : {}),
                      }}
                    >
                      <span data-testid={sign === "pos" ? "mf-wi-grid-pos" : "mf-wi-grid-neg"}>
                        {label}
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div data-testid="mf-wi-grid-legend" className="wi-xs wi-mu" style={{ marginTop: 6 }}>
        {WHAT_IF_COPY.gridLegend}
      </div>
    </div>
  );
}
