import { useEffect, useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { flagEnabled } from "../../lib/featureFlags";
import { paths } from "../../shell/nav/paths";
import { useScope } from "../../shell/scope/ScopeContext";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { useAssetConsent } from "../assets-shared/hooks";
import { AddGoldFlow } from "./AddGoldFlow";
import { addGoldHolding } from "./api";
import type { AddGoldValues, SeriesRow } from "./goldAdd.types";
import { goldAddCopy } from "./goldAddCopy";
import { useSgbSeriesSearch } from "./hooks";
import { PhysicalGoldStep, type PhysicalPiece } from "./PhysicalGoldStep";
import type { GoldHoldingIn } from "./types";

type SearchResult = { series: SeriesRow[] };
interface SearchRequest { id: number; query: string; resolve: (result: SearchResult) => void }

// Each request mounts with its own query, so the debounced hook cannot resolve it with an older result.
function SeriesSearch({ request }: { request: SearchRequest }) {
  const result = useSgbSeriesSearch(request.query);
  useEffect(() => {
    if (result.status === "ready" || result.status === "empty") request.resolve(result.data ?? { series: [] });
    if (result.status === "error") request.resolve({ series: [] });
  }, [request, result.status, result.data]);
  return null;
}

export function toGoldHoldingInput(values: AddGoldValues, physical: PhysicalPiece | null): GoldHoldingIn | null {
  if (values.gold_type === "physical" && physical) {
    if (!physical.name || !physical.member_id || !physical.gross_weight_g || !physical.acquired_on || physical.acquired_on_precision !== "day") return null;
    if (!["24k", "22k", "18k", "14k"].includes(physical.purity_code) || !["jewellery", "coin", "bar", "mixed"].includes(physical.form)) return null;
    if (!["purchase", "estimated_from_rate", "gift_or_inheritance", "unknown"].includes(physical.cost_basis_kind)) return null;
    if (physical.cost_basis_kind !== "unknown" && physical.amount === null) return null;
    return {
      gold_type: "physical", name: physical.name, member_id: physical.member_id,
      quantity: physical.gross_weight_g, acquired_on: physical.acquired_on,
      amount_paid: physical.cost_basis_kind === "unknown" ? null : physical.amount,
      cost_basis_kind: physical.cost_basis_kind as GoldHoldingIn["cost_basis_kind"],
      purity_code: physical.purity_code as GoldHoldingIn["purity_code"],
      form: physical.form as GoldHoldingIn["form"], held_in: "locker_home",
    };
  }
  if (!values.member_id) return null;
  if (values.gold_type === "sgb") {
    // purchase_price is per gram. Only a supplied total can be sent as amount_paid.
    if (!values.sgb_series_id || !values.grams || !values.purchase_date || !values.totals?.amount) return null;
    return {
      gold_type: "sgb", name: typeof values.investment_name === "string" ? values.investment_name : values.series?.name ?? "",
      member_id: values.member_id, quantity: values.grams, acquired_on: values.purchase_date,
      amount_paid: values.totals.amount, sgb_series_id: values.sgb_series_id,
      bought_online_discount: values.bought_online_discount,
    };
  }
  if (values.gold_type === "etf" || values.gold_type === "fund") {
    const purchase = values.purchases?.[0];
    if (values.purchases?.length !== 1 || !purchase?.date || !purchase.units || !purchase.amount || !values.scheme_id) return null;
    return {
      gold_type: values.gold_type, name: typeof values.investment_name === "string" ? values.investment_name : values.scheme?.name ?? "",
      member_id: values.member_id, scheme_id: values.scheme_id, held_in: values.gold_type === "etf" ? "demat" : "mf_folio",
      quantity: purchase.units, acquired_on: purchase.date, amount_paid: purchase.amount,
    };
  }
  // The flow disables fund progression; it cannot currently collect a manual folio holding.
  return null;
}

function AddGoldContent() {
  const navigate = useNavigate();
  const scope = useScope();
  const consent = useAssetConsent();
  const [error, setError] = useState<string | null>(null);
  const saving = useRef(false);
  const [busy, setBusy] = useState(false);
  const [request, setRequest] = useState<SearchRequest | null>(null);
  const pending = useRef<SearchRequest | null>(null);
  const sequence = useRef(0);
  const [physical, setPhysical] = useState<PhysicalPiece>({
    member_id: scope.memberId ?? "", name: "", gross_weight_g: "", purity_code: "22k", form: "jewellery",
    cost_basis_kind: "unknown", acquired_on: null, acquired_on_precision: "year", amount: null,
  });
  useEffect(() => () => { pending.current?.resolve({ series: [] }); }, []);
  const cancel = () => { void navigate(paths.gold()); };
  const agree = async () => {
    try { await postAssetConsent(); setError(null); consent.retry(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : goldAddCopy.dash); }
  };
  if (consent.status === "loading") return <div aria-busy="true" />;
  if (consent.status === "error") return <div role="alert">{goldAddCopy.dash}</div>;
  if (!consent.data?.accepted) return <>
    {error && <p role="alert">{error}</p>}
    {consent.data && <AssetConsentScreen notice={consent.data} onAgree={() => { void agree(); }} onCancel={() => { void navigate(paths.portfolio()); }} />}
  </>;
  const save = async (values: AddGoldValues) => {
    if (saving.current) return;
    const body = toGoldHoldingInput(values, physical);
    if (!body) { setError(goldAddCopy.review.invested); return; }
    saving.current = true; setBusy(true); setError(null);
    try { await addGoldHolding(body); cancel(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : goldAddCopy.dash); }
    finally { saving.current = false; setBusy(false); }
  };
  return <>
    {error && <p role="alert">{error}</p>}
    <fieldset disabled={busy} aria-busy={busy} className="m-0 min-w-0 border-0 p-0">
      <AddGoldFlow
        members={scope.members}
        initialValues={{ member_id: scope.memberId ?? undefined }}
        onCancel={cancel}
        onSave={values => { void save(values); }}
        physicalStep={<PhysicalGoldStep members={scope.members} value={physical} onChange={setPhysical} />}
        onSearchSgb={query => new Promise<SearchResult>(resolve => {
          pending.current?.resolve({ series: [] });
          const next = { id: ++sequence.current, query, resolve };
          pending.current = next; setRequest(next);
        })}
        // No gold-scheme search endpoint exists in the current API.
        onSearchEtf={async () => ({ schemes: [] })}
      />
    </fieldset>
    {request && <SeriesSearch key={request.id} request={request} />}
  </>;
}

export default function AddGoldRoute() {
  const { flags } = useScope();
  return flagEnabled({ flags }, "gold") ? <AddGoldContent /> : <Navigate to={paths.portfolio()} replace />;
}
