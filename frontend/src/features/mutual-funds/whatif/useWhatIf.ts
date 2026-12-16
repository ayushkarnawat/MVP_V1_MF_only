import { useContext, useEffect, useMemo, useRef, useState } from "react";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import { getHoldingsBundle } from "../api";
import { DISCLAIMER_BANNER, STANDARD_LINE } from "./whatIfCopy";
import { canAdvance, draftDefaults, draftRequest, WHAT_IF_STEPS } from "./whatIfLogic";
import * as defaultApi from "./whatIfApi";
import type { SellBlock, WhatIfApi, WhatIfDraft, WhatIfResult, WhatIfScreenData, WhatIfStep } from "./whatIfTypes";

export interface UseWhatIfOptions {
  initial?: WhatIfScreenData;
  api?: WhatIfApi;
  debounceMs?: number;
  loadHoldings?: boolean;
}

export function emptyWhatIfResponse(): WhatIfResult {
  return { stage: "lots", lots: [], blocked: [], needs_input: [], withheld: null, costs: null,
    settings_used: { exemption_used: "0", exemption_source: "tax_and_gains", income_band_text: "", rates_as_on: "", rule_version: "" },
    buy_amounts: [], result: null, facts: [], disclaimer: DISCLAIMER_BANNER, standard_line: STANDARD_LINE };
}

export function useWhatIf({ initial, api = defaultApi, debounceMs = 600, loadHoldings = false }: UseWhatIfOptions = {}) {
  // Fixture hosts need no shell provider; the live host reads the same ScopeContext as useScope.
  const scope = useContext(ScopeContext);
  const scopeKey = scope ? `${scope.userId ?? ""}:${scope.scopeKey}` : initial?.scope ?? "family";
  const scopedMemberId = scope ? scope.viewMode === "member" ? scope.memberId : null : initial?.draft.memberId ?? null;
  const sell = typeof window === "undefined" ? null : new URLSearchParams(window.location.search).get("sell");
  const seed = useMemo(() => {
    const matchingInitial = initial?.draft.memberId === scopedMemberId ? initial : undefined;
    const draft = matchingInitial ? structuredClone(matchingInitial.draft) : draftDefaults();
    draft.memberId = scopedMemberId;
    if (sell && draft.sells.length === 0) draft.sells = [{ scheme_id: sell, folio_id: null, by: "amount", value: "" }];
    return { scopeKey, draft, step: matchingInitial?.step ?? "sell" as WhatIfStep, response: matchingInitial?.response ?? null };
  }, [initial, scopeKey, scopedMemberId, sell]);
  const [state, setState] = useState(() => ({ seed, ...seed, revision: 0 }));
  const active = state.seed === seed ? state : { seed, ...seed, revision: 0 };
  const { draft, step } = active;
  const [load, setLoad] = useState<{ key: string; status: "ready" | "loading" | "error"; response: WhatIfResult | null; error: unknown }>(
    { key: "", status: "ready", response: seed.response, error: null });
  const [retryCount, setRetryCount] = useState(0);
  const [runNowCount, setRunNowCount] = useState(0);
  const immediateRef = useRef(false);
  const holdingsKey = `${scope?.userId ?? ""}:${draft.memberId}`;
  const [holdingLoad, setHoldingLoad] = useState<{ key: string; rows: SellBlock[]; status: "ready" | "loading" | "error" }>({ key: "", rows: [], status: "loading" });
  useEffect(() => {
    if (!loadHoldings || !draft.memberId) return;
    const abort = new AbortController();
    setHoldingLoad({ key: holdingsKey, rows: [], status: "loading" });
    getHoldingsBundle({ viewMode: "member", memberId: draft.memberId }, abort.signal).then(bundle => {
      if (abort.signal.aborted) return;
      const rows: SellBlock[] = bundle.holdings.filter(row => row.current_value != null).map(row => ({
        scheme_id: row.scheme_id, scheme_name: row.scheme_name, holding_value: row.current_value!,
        folios: row.folios?.length ?? 1, nav_date: row.current_nav_date, nav: row.current_nav, lots: [], facts: [],
      }));
      setHoldingLoad({ key: holdingsKey, rows, status: "ready" });
    }, () => { if (!abort.signal.aborted) setHoldingLoad({ key: holdingsKey, rows: [], status: "error" }); });
    return () => abort.abort();
  }, [loadHoldings, holdingsKey, draft.memberId, retryCount]);
  const controller = useRef<AbortController | null>(null);
  const saleDate = initial?.request.sale_date ?? null;
  const request = useMemo(() => draftRequest(draft, saleDate), [draft, saleDate]);
  const key = `${scopeKey}:${JSON.stringify(request)}`;
  const currentKey = useRef(key);
  currentKey.current = key;
  const revision = useRef(active.revision);
  revision.current = active.revision;

  useEffect(() => {
    if (state.seed !== seed) {
      controller.current?.abort();
      setState({ seed, ...seed, revision: 0 });
      setLoad({ key: "", status: "ready", response: seed.response, error: null });
    }
  }, [seed, state.seed]);

  useEffect(() => {
    if ((active.revision === 0 && runNowCount === 0) || !request) return;
    const abort = new AbortController();
    controller.current = abort;
    const requestRevision = active.revision;
    const immediate = immediateRef.current;
    immediateRef.current = false;
    setLoad(prev => ({ key, status: "loading", response: prev.response, error: null }));
    const run = async () => {
      try {
        const response = await api.runWhatIf(request, abort.signal);
        if (!abort.signal.aborted && currentKey.current === key && revision.current === requestRevision)
          setLoad({ key, status: "ready", response, error: null });
      } catch (error) {
        if (!abort.signal.aborted && currentKey.current === key && revision.current === requestRevision)
          setLoad({ key, status: "error", response: null, error });
      }
    };
    if (immediate) {
      void run();
      return () => { abort.abort(); };
    }
    const timer = setTimeout(() => { void run(); }, debounceMs);
    return () => { clearTimeout(timer); abort.abort(); };
  }, [key, request, active.revision, retryCount, runNowCount, api, debounceMs]);

  const response = active.revision === 0 && runNowCount === 0 ? seed.response : request ? (load.response ?? seed.response) : null;
  const calculationStatus = (active.revision === 0 && runNowCount === 0) || !request ? "ready" : load.key === key ? load.status : "loading";
  const status = loadHoldings && draft.memberId && (holdingLoad.key !== holdingsKey || holdingLoad.status !== "ready")
    ? holdingLoad.key === holdingsKey ? holdingLoad.status : "loading" : calculationStatus;
  const holdings = holdingLoad.key === holdingsKey ? holdingLoad.rows : [];
  const members = scope?.members ?? initial?.members ?? [];
  const member = members.find(item => item.id === draft.memberId) ?? null;
  const advance = status === "ready" && canAdvance(step, draft, response);

  function setDraft(next: WhatIfDraft) {
    controller.current?.abort();
    setState(previous => ({ ...(previous.seed === seed ? previous : { seed, ...seed, revision: 0 }), draft: next, revision: previous.revision + 1 }));
  }

  function pickMember(id: string) {
    if (!members.some(item => item.id === id)) return;
    controller.current?.abort();
    setLoad({ key: "", status: "ready", response: null, error: null });
    setState(previous => ({ seed, scopeKey, draft: { ...draftDefaults(), memberId: id,
      sells: sell ? [{ scheme_id: sell, folio_id: null, by: "amount", value: "" }] : [] }, step: "sell", response: null, revision: previous.revision + 1 }));
  }

  function setStep(next: WhatIfStep) {
    setState(previous => ({ ...(previous.seed === seed ? previous : { seed, ...seed, revision: 0 }), step: next }));
  }

  function next() {
    if (advance) setStep(WHAT_IF_STEPS[WHAT_IF_STEPS.indexOf(step) + 1] ?? step);
  }

  function back() { setStep(WHAT_IF_STEPS[Math.max(0, WHAT_IF_STEPS.indexOf(step) - 1)]); }

  async function saveJournal(myView?: string) {
    if (!request || status !== "ready" || response?.stage !== "compare" || !response.result) return null;
    return api.saveWhatIfNote({ request, as: "note", ...(myView === undefined ? {} : { my_view: myView }) });
  }

  return { draft, setDraft, step, setStep, next, back, member, members, pickMember, request, response,
    status, holdings, error: load.error, canAdvance: advance, retry: () => setRetryCount(count => count + 1),
    runNow: () => { immediateRef.current = true; setRunNowCount(count => count + 1); }, saveJournal };
}
