import { PanelButton } from "./PanelButton";
import { backLabel, formatSheetTotal, missingCellValue, sheetColumns } from "./copy/U3";
import type { CheckResult } from "./types";
import "./panel.css";
import "./check.css";

export interface SheetsTableProps {
  sheets: CheckResult["sheets"];
  onBack: () => void;
}

export function SheetsTable({ sheets, onBack }: SheetsTableProps) {
  return (
    <div className="amc-sec">
      <div className="amc-sheets-wrap">
        <table className="amc-sheets-table" data-testid="amc-sheets">
          <thead>
            <tr>
              <th scope="col">{sheetColumns[0]}</th>
              <th scope="col">{sheetColumns[1]}</th>
              <th scope="col">{sheetColumns[2]}</th>
              <th scope="col" className="amc-num">
                {sheetColumns[3]}
              </th>
              <th scope="col" className="amc-num">
                {sheetColumns[4]}
              </th>
            </tr>
          </thead>
          <tbody>
            {sheets.map((row, index) => (
              <tr key={`${row.file}-${row.sheet}-${index}`}>
                <td className="amc-sheets-file">{row.file}</td>
                <td>{row.sheet}</td>
                <td className={row.scheme ? undefined : "amc-muted"}>
                  {row.scheme ?? missingCellValue}
                </td>
                <td className="amc-num">{row.rows}</td>
                <td className={row.our_total !== null ? "amc-num" : "amc-num amc-muted"}>
                  {formatSheetTotal(row.our_total)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="amc-next-actions">
        <PanelButton effect="back-to-check" onClick={onBack}>
          {backLabel}
        </PanelButton>
      </div>
    </div>
  );
}
