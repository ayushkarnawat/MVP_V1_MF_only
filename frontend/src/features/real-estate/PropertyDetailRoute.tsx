import { useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { Button } from "../../components/Button";
import { paths } from "../../shell/nav/paths";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { useAssetConsent } from "../assets-shared/hooks";
import { patchProperty, postPropertyValuation } from "./api";
import { useProperty } from "./hooks";
import { IndexCheckCard } from "./IndexCheckCard";
import { IndexEstimateBlock } from "./IndexEstimateBlock";
import { PropertyValuationTab } from "./PropertyValuationTab";
import type { PropertyValuationProperty, UpdateValuePayload } from "./PropertyValuationTab.props";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import { realEstateValuationCopy } from "./realEstateValuationCopy";
import type { PropertyValueIn, PropertyView } from "./types";
import { UpdateValueSheet } from "./UpdateValueSheet";

// These presentation props cannot represent unknown amounts. Keep the update action
// available separately rather than manufacture values for the valuation cards.
function valuationProperty(property: PropertyView): PropertyValuationProperty | null {
  if (property.current_value === null || property.net_value === null || property.loans === null
    || property.appreciation_pct === null || property.as_of === null || property.source_label === null) return null;
  return { ...property, group: property.group ?? "", type: property.type ?? "",
    current_value: property.current_value, net_value: property.net_value, loans: property.loans,
    appreciation_pct: property.appreciation_pct, as_of: property.as_of, source_label: property.source_label };
}

function isValueSource(source: string): source is PropertyValueIn["source"] {
  return ["purchase", "self", "broker", "valuation_report", "ready_reckoner",
    "index_estimate_accepted", "rate_per_sqft", "manual_override"].includes(source);
}

function PropertyDetail({ id }: { id: string }) {
  const resource = useProperty(id);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [checkDismissed, setCheckDismissed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(false);
  const inFlight = useRef(false);

  async function change(action: () => Promise<unknown>, closeSheet = false) {
    if (inFlight.current) return;
    inFlight.current = true;
    setSaving(true);
    setSaveError(false);
    try {
      await action();
      if (closeSheet) setSheetOpen(false);
      resource.retry();
    } catch {
      setSaveError(true);
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }

  function saveValue(value: UpdateValuePayload) {
    if (!isValueSource(value.source)) { setSaveError(true); return; }
    const body: PropertyValueIn = { ...value, source: value.source };
    void change(() => postPropertyValuation(id, body), true);
  }

  if (resource.status === "loading") return <p role="status">{copy.loadingText}</p>;
  if (resource.status === "error") return <div role="alert">{copy.errorText}<Button onClick={resource.retry}>{copy.retry}</Button></div>;
  if (!resource.data) return <p>{copy.notAvailable}</p>;

  const { property, valuations, estimate_preview: estimate } = resource.data;
  const mapped = valuationProperty(property);
  const latest = [...valuations].reverse().sort((a, b) => b.as_of.localeCompare(a.as_of))[0];
  // Valuation writes are for the whole property, not the family's scoped current_value.
  const initial = { value: latest?.value ?? "", as_of: latest?.as_of ?? "",
    source: latest && isValueSource(latest.source) ? latest.source : null, note: latest?.note ?? null };

  return <div className="space-y-4">
    <h1 className="font-heading text-2xl font-bold text-[var(--ui-text)]">{property.name}</h1>
    {saveError && <p role="alert">{copy.errorText}</p>}
    <fieldset disabled={saving} className="min-w-0 space-y-4 border-0 p-0" aria-busy={saving}>
      {mapped ? <PropertyValuationTab data={{ property: mapped, valuations }} estimate={estimate} onUpdateValue={() => setSheetOpen(true)} />
        : <><p>{copy.notAvailable}</p><Button onClick={() => setSheetOpen(true)}>{realEstateValuationCopy.tab.updateValue}</Button></>}
      {estimate && <IndexEstimateBlock estimate={estimate} previousEstimate={null}
        fixed={property.value_mode === "fixed"}
        onFixedChange={fixed => { void change(() => patchProperty(id, { value_mode: fixed ? "fixed" : "follow_index" })); }} />}
      {mapped && estimate && !checkDismissed && <IndexCheckCard property={mapped} estimate={estimate}
        onKeep={() => setCheckDismissed(true)}
        onUse={body => { void change(() => postPropertyValuation(id, body)); }}
        onEnter={() => setSheetOpen(true)}
        onRatePerSqFt={() => { /* No rate/area entry component or calculation endpoint. */ }} />}
    </fieldset>
    {sheetOpen && <fieldset disabled={saving} className="border-0 p-0" aria-busy={saving}>
      <UpdateValueSheet open initialValue={initial} estimate={estimate} onSave={saveValue}
        onCancel={() => { if (!inFlight.current) { setSheetOpen(false); setSaveError(false); } }} />
    </fieldset>}
  </div>;
}

export default function PropertyDetailRoute() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const consent = useAssetConsent();
  const [agreeError, setAgreeError] = useState(false);
  const [agreePending, setAgreePending] = useState(false);
  const agreeing = useRef(false);

  async function agree() {
    if (agreeing.current) return;
    agreeing.current = true;
    setAgreePending(true);
    setAgreeError(false);
    try { await postAssetConsent(); consent.retry(); }
    catch { setAgreeError(true); }
    finally { agreeing.current = false; setAgreePending(false); }
  }

  if (consent.status === "loading") return <p role="status">{copy.loadingText}</p>;
  if (consent.status === "error" || !consent.data) return <div role="alert">{copy.errorText}<Button onClick={consent.retry}>{copy.retry}</Button></div>;
  if (!consent.data.accepted) return <>
    {agreeError && <p role="alert">{copy.errorText}</p>}
    <fieldset disabled={agreePending} className="border-0 p-0" aria-busy={agreePending}>
      <AssetConsentScreen notice={consent.data} onAgree={() => { void agree(); }} onCancel={() => { void navigate(paths.portfolio()); }} />
    </fieldset>
  </>;
  return id ? <PropertyDetail key={id} id={id} /> : <p>{copy.notAvailable}</p>;
}
