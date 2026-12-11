import { useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { flagEnabled } from "../../lib/featureFlags";
import { paths } from "../../shell/nav/paths";
import { useScope } from "../../shell/scope/ScopeContext";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { useAssetConsent } from "../assets-shared/hooks";
import { AddPropertyFlow } from "./AddPropertyFlow";
import type { PropertyFormState } from "./AddPropertyFlow.props";
import { addProperty, postPropertyLoan, postPropertyRent, postPropertyValuation } from "./api";
import { usePinInfo, useRealEstateEstimate } from "./hooks";
import { realEstateAddCopy } from "./realEstateAddCopy";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import type { LoanIn, PropertyIn, PropertyValueIn, RentIn } from "./types";

function today() {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
  return ["year", "month", "day"].map(type => parts.find(part => part.type === type)?.value).join("-");
}

function propertyInput(values: PropertyFormState, memberId: string): PropertyIn {
  const type = realEstateAddCopy.typeTiles.find(tile => tile.value === values.type)?.value;
  if (!type || !/^[1-9][0-9]{5}$/.test(values.pin ?? "") || !/^\d+(?:\.\d+)?$/.test(values.purchase_price ?? "") || !/[1-9]/.test(values.purchase_price ?? "") || !(values.purchase_date || values.purchase_month)) throw new Error();
  const occupancy = values.occupancy;
  const possession = values.possession_status;
  if (occupancy && occupancy !== "self_occupied" && occupancy !== "rented" && occupancy !== "vacant") throw new Error();
  if (possession && possession !== "ready" && possession !== "under_construction") throw new Error();
  return {
    type, pin: values.pin!, purchase_price: values.purchase_price!, purchase_month: values.purchase_date || values.purchase_month!, member_id: memberId,
    ...(values.name ? { name: values.name } : {}),
    ...(values.locality ? { locality: values.locality } : {}),
    ...(occupancy ? { occupancy: occupancy as PropertyIn["occupancy"] } : {}),
    ...(possession ? { possession_status: possession as PropertyIn["possession_status"] } : {}),
  };
}

function loanInput(values: PropertyFormState): LoanIn | null {
  if (![values.loan_provider, values.loan_original_amount, values.loan_start_date, values.loan_rate, values.loan_tenure_years].some(Boolean)) return null;
  if (!values.loan_original_amount || !values.loan_start_date || !values.loan_rate || !/^\d+$/.test(values.loan_tenure_years ?? "")) throw new Error();
  const months = BigInt(values.loan_tenure_years!) * 12n;
  if (months <= 0n || months > 1200n) throw new Error();
  return { amount: values.loan_original_amount, rate: values.loan_rate, months: parseInt(months.toString(), 10), first_emi_date: values.loan_start_date, ...(values.loan_provider ? { lender: values.loan_provider } : {}) };
}

function valuationInput(values: PropertyFormState): PropertyValueIn | null {
  if (!values.valuation?.value) return null;
  const { value, as_of, source } = values.valuation;
  if (!as_of || !["self", "broker", "valuation_report", "rate_per_sqft", "index_estimate_accepted"].includes(source)) throw new Error();
  return { value, as_of, source: source as PropertyValueIn["source"] };
}

export default function AddPropertyRoute() {
  const navigate = useNavigate();
  const scope = useScope();
  const consent = useAssetConsent();
  const [asOf] = useState(today);
  const [values, setValues] = useState<PropertyFormState | null>(null);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const [consentFailed, setConsentFailed] = useState(false);
  const busy = useRef(false);
  const progress = useRef<{ id: string | null; completed: Set<string> }>({ id: null, completed: new Set() });
  const member = scope.members.find(item => item.id === scope.memberId) ?? scope.members[0];
  const enabled = flagEnabled({ flags: scope.flags }, "real_estate");
  const allowed = enabled && consent.status === "ready" && consent.data?.accepted === true;
  // The flow only exposes a snapshot at Save; live previews need an onChange prop.
  const snapshot = allowed ? values : null;
  const pin = usePinInfo(snapshot && /^[1-9][0-9]{5}$/.test(snapshot.pin ?? "") ? snapshot.pin! : null);
  const previewType = realEstateAddCopy.typeTiles.find(tile => tile.value === snapshot?.type)?.value;
  const anchorDate = snapshot?.purchase_date || (snapshot?.purchase_month ? snapshot.purchase_month + "-01" : "");
  const estimate = useRealEstateEstimate(snapshot?.pin && /^[1-9][0-9]{5}$/.test(snapshot.pin) && previewType && /^\d+(?:\.\d+)?$/.test(snapshot.purchase_price ?? "") && /[1-9]/.test(snapshot.purchase_price ?? "") && anchorDate
    ? { pin: snapshot.pin, type: previewType, anchor_value: snapshot.purchase_price!, anchor_date: anchorDate } : null);

  async function save(next: PropertyFormState) {
    if (busy.current || !allowed || !member) return;
    busy.current = true; setSaving(true); setFailed(false); setValues(next);
    try {
      const property = propertyInput(next, member.id);
      const valuation = valuationInput(next);
      const loan = loanInput(next);
      const from = next.purchase_date || next.purchase_month! + "-01";
      const recurring: RentIn[] = [];
      if (next.monthly_rent) {
        if (!next.rented_since) throw new Error();
        recurring.push({ kind: "rent", amount: next.monthly_rent, from_date: next.rented_since, frequency: "monthly", ...(next.security_deposit ? { deposit: next.security_deposit } : {}) });
      }
      if (next.maintenance_amount) recurring.push({ kind: "maintenance", amount: next.maintenance_amount, from_date: from, frequency: next.maintenance_frequency ?? "monthly" });
      if (next.property_tax) recurring.push({ kind: "property_tax", amount: next.property_tax, from_date: from, frequency: "annual" });
      if (!progress.current.id) progress.current.id = (await addProperty(property)).property.id;
      const id = progress.current.id;
      const once = async (key: string, write: () => Promise<unknown>) => {
        if (progress.current.completed.has(key)) return;
        await write(); progress.current.completed.add(key);
      };
      if (valuation) await once("valuation", () => postPropertyValuation(id, valuation));
      if (loan) await once("loan", () => postPropertyLoan(id, loan));
      for (const item of recurring) await once(item.kind!, () => postPropertyRent(id, item));
      await navigate(paths.property(id));
    } catch { setFailed(true); }
    finally { busy.current = false; setSaving(false); }
  }

  if (!enabled) return <Navigate to={paths.portfolio()} replace />;
  const cancel = () => { void navigate(progress.current.id ? paths.property(progress.current.id) : paths.realEstate()); };
  if (consent.status === "loading") return <p role="status">{copy.loadingText}</p>;
  if (consent.status !== "ready" || !consent.data) return <><p role="alert">{copy.errorText}</p><button onClick={consent.retry}>{copy.retry}</button></>;
  if (!consent.data.accepted) return <>{consentFailed && <p role="alert">{copy.errorText}</p>}<AssetConsentScreen notice={consent.data} onCancel={() => { void navigate(paths.portfolio()); }} onAgree={() => {
    if (busy.current) return;
    busy.current = true; setConsentFailed(false);
    void postAssetConsent().then(() => consent.retry()).catch(() => setConsentFailed(true)).finally(() => { busy.current = false; });
  }} /></>;
  if (!member) return <><p role="alert">{copy.notAvailable}</p><button onClick={cancel}>{realEstateAddCopy.step1.cancel}</button></>;
  if (saving) return <p role="status">{copy.loadingText}</p>;
  if (failed) return <><p role="alert">{copy.errorText}</p><button onClick={() => { if (values) void save(values); }}>{copy.retry}</button>{!progress.current.id && <button onClick={() => setFailed(false)}>{assetsSharedCopy.steps.back}</button>}<button onClick={cancel}>{realEstateAddCopy.step1.cancel}</button></>;
  return <AddPropertyFlow asOf={asOf} member={member} initialValues={values ?? undefined} pinLookup={pin.data} estimatePreview={estimate.data} stampDutyEstimate={null} onSave={next => { void save(next); }} onCancel={cancel} onUseExisting={id => { void navigate(paths.property(id)); }} />;
}
