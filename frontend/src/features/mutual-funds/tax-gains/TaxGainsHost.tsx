import { useEffect, useMemo, useState } from "react";
import { useScope } from "../../../shell/scope/ScopeContext";
import { MutualFundsFrame } from "../frame/MutualFundsFrame";
import { TaxGainsPage } from "./TaxGainsPage";
import { getTaxGains } from "./taxGainsApi";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { TaxGainsResponse } from "./taxGainsTypes";

export function TaxGainsHost() {
  const scope = useScope();
  const selected = scope.viewMode === "member" ? scope.memberId : "family";
  const key = `${scope.userId ?? ""}:${selected}`;
  const hintKey = `unifolio:tax-report-hint:${scope.userId ?? ""}`;
  const showHint = useMemo(() => {
    try { return localStorage.getItem(hintKey) !== "seen"; } catch { return true; }
  }, [hintKey]);
  const [attempt, setAttempt] = useState(0);
  const [load, setLoad] = useState<{ key: string; data?: TaxGainsResponse; error?: boolean }>({ key: "" });
  useEffect(() => {
    let live = true;
    setLoad({ key });
    if (selected) getTaxGains(selected).then(
      data => { if (live) setLoad({ key, data }); },
      () => { if (live) setLoad({ key, error: true }); },
    );
    return () => { live = false; };
  }, [key, selected, attempt]);
  const current = load.key === key ? load : null;
  useEffect(() => {
    if (!current?.data) return;
    try { localStorage.setItem(hintKey, "seen"); } catch { /* Storage may be unavailable. */ }
  }, [current?.data, hintKey]);
  return <MutualFundsFrame tab="tax-and-gains">
    {current?.data && selected ? <TaxGainsPage key={key} data={current.data} scope={selected}
      mfcentral={scope.flags?.mfcentral === true} showCreateReportHint={showHint} status="ready" />
      : current?.error ? <div role="alert">{TAX_GAINS_COPY.error}
        <button type="button" data-clickable="" data-effect="retry" onClick={() => setAttempt(value => value + 1)}>{TAX_GAINS_COPY.retry}</button>
      </div> : <div role="status">{TAX_GAINS_COPY.loading}</div>}
  </MutualFundsFrame>;
}
