import { Bookmark, Download, Info } from "lucide-react";
import { formatRupees } from "../../../lib/format";
import { ResultTable } from "./ResultTable";
import { SensitivityGrid } from "./SensitivityGrid";
import { YearBars } from "./YearBars";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { CompareStepProps } from "./whatIfTypes";

export function CompareStep({
  draft,
  request,
  response,
  onSaveJournal,
  onChangeAssumptions,
  onSaveReport,
}: CompareStepProps) {
  const result =
    response.withheld || (response.unavailable_funds?.length ?? 0) > 0
      ? null
      : response.result;
  const horizonText = String(request.horizon_years || draft.horizonYears || "10");

  if (!result) {
    return (
      <div data-testid="mf-wi-step-compare-body" className="wi-cd wi-g">
        <div className="wi-mu">{WHAT_IF_COPY.assumptions}</div>
        <div className="wi-f">
          <button
            type="button"
            data-testid="mf-wi-change-assumptions"
            data-clickable=""
            data-effect="navigate"
            className="wi-btn q s"
            onClick={onChangeAssumptions}
          >
            {WHAT_IF_COPY.changeAssumptions}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="mf-wi-step-compare-body" className="wi-compare-grid">
      <div className="wi-cd" style={{ padding: "8px 20px" }}>
        <div className="wi-fb" style={{ padding: "12px 0 6px" }}>
          <h3 className="wi-h3">{WHAT_IF_COPY.compareTitle.replace("{n}", horizonText)}</h3>
          <span className="wi-xs wi-mu">{WHAT_IF_COPY.assumptions}</span>
        </div>

        <ResultTable rows={result.rows} />

        {response.surcharge_notice && (
          <div data-testid="mf-wi-surcharge-notice" className="wi-xs wi-mu" style={{ marginTop: 6 }}>
            {response.surcharge_notice}
          </div>
        )}

        <div data-testid="mf-wi-break-even" className="wi-ban wi-b-i" style={{ margin: "12px 0" }}>
          <Info size={16} aria-hidden="true" />
          {result.equal_returns_keep_ahead_by != null ? (
            <span>
              Switching comes out ahead only if the new funds return more than{" "}
              <b>{result.break_even_pct}% a year</b>. At equal returns, keeping ends{" "}
              <b>{formatRupees(result.equal_returns_keep_ahead_by)}</b> higher, because its tax is
              paid later.
            </span>
          ) : (
            <span>
              Switching comes out ahead only if the new funds return more than{" "}
              <b>{result.break_even_pct}% a year</b>.
            </span>
          )}
        </div>

        <div className="wi-f" style={{ marginBottom: 12 }}>
          <button
            type="button"
            data-testid="mf-wi-save-journal"
            data-clickable=""
            data-effect="open"
            className="wi-btn o s"
            onClick={onSaveJournal}
          >
            <Bookmark size={14} aria-hidden="true" />
            {WHAT_IF_COPY.saveJournal}
          </button>

          <button
            type="button"
            data-testid="mf-wi-change-assumptions"
            data-clickable=""
            data-effect="navigate"
            className="wi-btn q s"
            onClick={onChangeAssumptions}
          >
            {WHAT_IF_COPY.changeAssumptions}
          </button>

          <button
            type="button"
            data-testid="mf-wi-save-pdf"
            data-clickable=""
            data-effect="open"
            aria-disabled={onSaveReport ? undefined : "true"}
            title={onSaveReport ? undefined : WHAT_IF_COPY.pdfDisabled}
            className={`wi-btn q s ${onSaveReport ? "" : "off-q"}`.trim()}
            onClick={() => {
              if (onSaveReport) onSaveReport();
            }}
          >
            <Download size={14} aria-hidden="true" />
            {WHAT_IF_COPY.pdf}
          </button>
        </div>
      </div>

      <div className="wi-g" style={{ gap: 16 }}>
        <SensitivityGrid
          grid={result.grid}
          keepAxis={result.grid_keep_axis}
          switchAxis={result.grid_switch_axis}
          keepCagr={draft.keepCagr}
          switchCagr={draft.switchCagr}
        />

        <YearBars projection={result.projection} />
      </div>
    </div>
  );
}
