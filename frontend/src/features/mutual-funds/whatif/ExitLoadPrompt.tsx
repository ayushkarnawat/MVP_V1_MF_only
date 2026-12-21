import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { formatRupees } from "../../../lib/format";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { CostLines, NeedsInput, WhatIfDraft } from "./whatIfTypes";

export interface ExitLoadPromptProps {
  needsInput: NeedsInput[];
  costs: CostLines | null;
  draft: WhatIfDraft;
  onDraftChange: (draft: WhatIfDraft) => void;
}

export function ExitLoadPrompt({
  needsInput,
  costs,
  draft,
  onDraftChange,
}: ExitLoadPromptProps) {
  const item = needsInput.find(n => n.kind === "exit_load");
  const existingLoad = item
    ? draft.overrides.exit_loads.find(entry => entry.scheme_id === item.scheme_id)
    : undefined;
  const [daysText, setDaysText] = useState(() => String(existingLoad?.days ?? 365));

  if (!item) return null;

  const isNoLoad = draft.overrides.no_exit_load.includes(item.scheme_id);
  const pctText = existingLoad?.pct ?? "";
  const hasError = !isNoLoad && pctText.trim() === "";

  const bannerFull = WHAT_IF_COPY.exitLoadUnknown.replace("{fund}", item.scheme_name);
  const dotIndex = bannerFull.indexOf(". ");
  const bannerLead = dotIndex >= 0 ? bannerFull.slice(0, dotIndex + 1) : bannerFull;
  const bannerRest = dotIndex >= 0 ? bannerFull.slice(dotIndex + 1) : "";

  const parsedDays = /^\d+$/.test(daysText.trim()) && Number(daysText.trim()) > 0
    ? Number(daysText.trim())
    : 365;

  const handlePctChange = (val: string) => {
    const nextNoLoad = draft.overrides.no_exit_load.filter(id => id !== item.scheme_id);
    const otherLoads = draft.overrides.exit_loads.filter(entry => entry.scheme_id !== item.scheme_id);
    const nextLoads =
      val.trim() === ""
        ? otherLoads
        : [...otherLoads, { scheme_id: item.scheme_id, pct: val, days: parsedDays }];
    onDraftChange({
      ...draft,
      overrides: {
        ...draft.overrides,
        no_exit_load: nextNoLoad,
        exit_loads: nextLoads,
      },
    });
  };

  const handleDaysChange = (val: string) => {
    setDaysText(val);
    if (!existingLoad || !/^\d+$/.test(val.trim())) return;
    const days = Number(val.trim());
    if (days <= 0) return;
    const nextLoads = draft.overrides.exit_loads.map(entry =>
      entry.scheme_id === item.scheme_id ? { ...entry, days } : entry
    );
    onDraftChange({
      ...draft,
      overrides: {
        ...draft.overrides,
        exit_loads: nextLoads,
      },
    });
  };

  const handleToggleNoLoad = () => {
    const nextNoLoad = isNoLoad
      ? draft.overrides.no_exit_load.filter(id => id !== item.scheme_id)
      : [...draft.overrides.no_exit_load, item.scheme_id];
    const nextLoads = isNoLoad
      ? draft.overrides.exit_loads
      : draft.overrides.exit_loads.filter(entry => entry.scheme_id !== item.scheme_id);
    onDraftChange({
      ...draft,
      overrides: {
        ...draft.overrides,
        no_exit_load: nextNoLoad,
        exit_loads: nextLoads,
      },
    });
  };

  return (
    <div className="wi-cd wi-g" style={{ gap: 14, maxWidth: 760 }}>
      <h3 className="wi-h3">{WHAT_IF_COPY.costsSelling}</h3>

      <div data-testid="mf-wi-exit-load-banner" className="wi-ban wi-b-w" style={{ marginBottom: 0 }}>
        <AlertTriangle size={16} aria-hidden="true" />
        <span>
          <b>{bannerLead}</b>
          {bannerRest}
        </span>
      </div>

      <div className="wi-exit-load-grid">
        <div>
          <label htmlFor="wi-exit-load-pct" className="wi-lbl">
            {WHAT_IF_COPY.exitLoad}
          </label>
          <div className={`wi-inp ${hasError ? "err" : ""}`.trim()}>
            <input
              id="wi-exit-load-pct"
              data-testid="mf-wi-exit-load-input"
              type="text"
              inputMode="decimal"
              placeholder={WHAT_IF_COPY.exitLoadPlaceholder}
              value={pctText}
              disabled={isNoLoad}
              onChange={e => handlePctChange(e.target.value)}
            />
            <span className="wi-mu" aria-hidden="true">
              {WHAT_IF_COPY.percent}
            </span>
          </div>
          {hasError && (
            <div data-testid="mf-wi-exit-load-error" className="wi-hint e">
              {WHAT_IF_COPY.required}
            </div>
          )}
        </div>

        <div>
          <label htmlFor="wi-exit-load-days" className="wi-lbl">
            {WHAT_IF_COPY.soldWithin}
          </label>
          <div className="wi-inp">
            <input
              id="wi-exit-load-days"
              data-testid="mf-wi-exit-load-days"
              type="text"
              inputMode="numeric"
              value={daysText}
              disabled={isNoLoad}
              onChange={e => handleDaysChange(e.target.value)}
            />
            <span className="wi-mu" aria-hidden="true">
              days
            </span>
          </div>
        </div>
      </div>

      <div className="wi-f">
        <button
          type="button"
          role="switch"
          aria-checked={isNoLoad}
          aria-label={WHAT_IF_COPY.noExitLoad}
          data-testid="mf-wi-exit-load-none"
          data-clickable=""
          data-effect="switch"
          className={`wi-sw ${isNoLoad ? "" : "off"}`.trim()}
          onClick={handleToggleNoLoad}
        />
        <span className="wi-sm">{WHAT_IF_COPY.noExitLoad}</span>
      </div>

      <div>
        <div data-testid="mf-wi-stt-row" className="wi-rw wi-sm">
          <span>{WHAT_IF_COPY.sttRule.replace("{rate}", "0.001")}</span>
          <b>{costs?.stt != null ? formatRupees(costs.stt) : "—"}</b>
        </div>
        <div data-testid="mf-wi-stamp-row" className="wi-rw wi-sm">
          <span>{WHAT_IF_COPY.stampRule.replace("{rate}", "0.005")}</span>
          <b>{costs?.stamp_duty != null ? formatRupees(costs.stamp_duty) : "—"}</b>
        </div>
      </div>
    </div>
  );
}
