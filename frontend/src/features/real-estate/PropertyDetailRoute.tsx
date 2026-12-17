import { useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { Button } from "../../components/Button";
import { DatePicker } from "../../components/DatePicker";
import { Modal } from "../../components/Modal";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { paths } from "../../shell/nav/paths";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { useAssetConsent } from "../assets-shared/hooks";
import { patchProperty, postPropertyValuation, patchPropertyLoan, postPropertyLoan,
  postPropertyRent, postRentCheck, solveLoan, postReadyReckoner, postReadyReckonerUse, deletePropertyLoan, putReminderSettings } from "./api";
import { useProperty, useReadyReckoner, usePropertyReminders, useReminderSettings } from "./hooks";
import { istToday } from "../../lib/homeToday";
import { LoanPanel } from "./LoanPanel";
import { LoanSolveSheet } from "./LoanSolveSheet";
import { RentExpensesPanel } from "./RentExpensesPanel";
import { RentCheckCard } from "./RentCheckCard";
import { OwnershipSplitEditor } from "./OwnershipSplitEditor";
import { BorrowerShareChips } from "./BorrowerShareChips";
import { ReadyReckonerCard } from "./ReadyReckonerCard";
import type { ReadyReckonerTypedInputs } from "./ReadyReckonerCard";
import { PropertyReminderCard } from "./PropertyReminderCard";
import { RemindersSettingsBlock } from "./RemindersSettingsBlock";
import { realEstateLoanRentCopy as panelCopy } from "./realEstateLoanRentCopy";
import { realEstateAddCopy as addCopy } from "./realEstateAddCopy";
import { realEstateRrReminderCopy as rrCopy } from "./realEstateRrReminderCopy";
import type { Loan, Owner } from "./loanRent.props";
import { IndexCheckCard } from "./IndexCheckCard";
import { IndexEstimateBlock } from "./IndexEstimateBlock";
import { PropertyValuationTab } from "./PropertyValuationTab";
import type { PropertyValuationProperty, UpdateValuePayload } from "./PropertyValuationTab.props";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import { realEstateValuationCopy } from "./realEstateValuationCopy";
import type { LoanView, PropertyResponse, PropertyValueIn, PropertyView } from "./types";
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
      <PropertyPanels id={id} data={resource.data} change={change} onUpdateValue={() => setSheetOpen(true)} />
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

function completeLoan(loan: LoanView): loan is LoanView & Loan {
  return loan.amount !== null && loan.emi !== null && loan.rate !== null && loan.months !== null
    && loan.first_emi_date !== null && loan.outstanding !== null && loan.ltv !== null;
}

const detailInputClass = "rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]";

type Change = (action: () => Promise<unknown>) => Promise<void>;
function PropertyPanels({ id, data, change, onUpdateValue }: {
  id: string; data: PropertyResponse; change: Change; onUpdateValue: () => void;
}) {
  const { property } = data;
  const [ownersDraft, setOwnersDraft] = useState<Owner[] | null>(null);
  const [selectedLoan, setSelectedLoan] = useState<(LoanView & Loan) | null>(null);
  const loanInitial = useMemo(() => selectedLoan ? { ...selectedLoan, emi: "" } : null, [selectedLoan]);
  const [addLoan, setAddLoan] = useState(false);
  const [closingLoan, setClosingLoan] = useState<string | null>(null);
  const [rentMode, setRentMode] = useState<"new" | "changed" | null>(null);
  const [rentAmount, setRentAmount] = useState("");
  const [rentDate, setRentDate] = useState(istToday);
  const reminders = usePropertyReminders(id);
  const settings = useReminderSettings();
  const owners = ownersDraft ?? data.owners ?? [];
  const loans = (data.loans ?? []).filter(completeLoan);
  const rent = data.rent;
  const rentData = rent && rent.gross_yield !== null && rent.yield_on_cost !== null && rent.net_yield !== null
    ? { ...rent, gross_yield: rent.gross_yield, yield_on_cost: rent.yield_on_cost, net_yield: rent.net_yield } : null;
  const reminder = reminders.data;

  function editRent(mode: "new" | "changed") {
    setRentMode(mode);
    setRentAmount(rent?.items.find(item => item.kind === "rent" && item.to_date === null)?.amount ?? "");
    setRentDate(istToday());
  }

  return <>
    {property.current_value !== null && property.net_value !== null && <>
      <LoanPanel loans={loans} propertyValue={property.current_value} netValue={property.net_value}
        onAddLoan={() => setAddLoan(true)}
        onUseEstimate={loan => {
          const original = loans.find(item => item === loan);
          if (original) void change(() => patchPropertyLoan(id, original.id, {
            outstanding: original.outstanding, as_on: original.as_on, source: "manual",
          }));
        }} />
      {loans.map(loan => <div key={loan.id}>
        <Button onClick={() => setSelectedLoan(loan)}>{panelCopy.loan.title}</Button>
        <Button onClick={() => setClosingLoan(loan.id)}>{assetsSharedCopy.close}</Button>
        {loan.borrower_share_pct === null && <BorrowerShareChips owners={data.owners ?? []} value={null} readOnly
          onChange={() => { /* API stores one family share, not the component's per-member shares. */ }} />}
      </div>)}
      {owners.length > 0 && <OwnershipSplitEditor owners={owners} familyNetValue={property.net_value}
        onChange={setOwnersDraft} onSave={next => {
          void change(async () => {
            await patchProperty(id, { owners: next.map(owner => owner.member_id
              ? { member_id: owner.member_id, share_pct: owner.share_pct }
              : { external_label: owner.relation ?? owner.name, share_pct: owner.share_pct }) });
            setOwnersDraft(null);
          });
        }} />}
    </>}
    <Modal isOpen={closingLoan !== null} onClose={() => setClosingLoan(null)} title={panelCopy.loan.closeConfirm.title}>
      <p>{panelCopy.loan.closeConfirm.body}</p>
      <div className="flex gap-3">
        <Button onClick={() => { const loanId = closingLoan; setClosingLoan(null); if (loanId) void change(() => deletePropertyLoan(id, loanId)); }}>{panelCopy.loan.closeConfirm.confirm}</Button>
        <Button onClick={() => setClosingLoan(null)}>{panelCopy.loan.closeConfirm.keep}</Button>
      </div>
    </Modal>
    {(property.current_value === null || property.net_value === null) && <Button onClick={() => setAddLoan(true)}>{panelCopy.loan.add}</Button>}
    {addLoan && <NewLoan id={id} change={change} onSaved={() => setAddLoan(false)} />}
    {selectedLoan && <LoanSolveSheet open loan={selectedLoan} propertyName={property.name} initialValue={loanInitial ?? selectedLoan}
      onSolve={async known => {
        try { return await solveLoan(known); }
        catch (error) {
          // The sheet does not catch solve failures; surface the shared error and keep its inputs.
          await change(() => Promise.reject(error));
          return new Promise<never>(() => {});
        }
      }}
      onSave={solution => { void change(async () => { await patchPropertyLoan(id, selectedLoan.id, solution); setSelectedLoan(null); }); }}
      onCancel={() => setSelectedLoan(null)} />}
    {rentData ? <>
      <RentExpensesPanel data={rentData} occupancy={property.occupancy === "rented" ? "rented" : "vacant"}
        investedCost={property.invested}
        onEditRent={() => editRent(property.occupancy === "rented" ? "changed" : "new")} />
      {property.occupancy === "rented" && <RentCheckCard propertyName={property.name} data={rentData}
        onKeep={() => { void change(() => postRentCheck(id, { action: "same", from_date: istToday() })); }}
        onVacant={() => { void change(() => postRentCheck(id, { action: "vacant", from_date: istToday() })); }}
        onChanged={() => editRent("changed")} />}
    </> : <Button onClick={() => editRent(property.occupancy === "rented" ? "changed" : "new")}>{panelCopy.rent.edit}</Button>}
    {rentMode && <form className="flex flex-wrap items-end gap-3" onSubmit={event => {
      event.preventDefault();
      void change(async () => {
        if (rentMode === "changed") await postRentCheck(id, { action: "changed", from_date: rentDate, amount: rentAmount });
        else await postPropertyRent(id, { amount: rentAmount, from_date: rentDate });
        setRentMode(null);
      });
    }}>
      <label>{addCopy.step3.monthlyRentLabel}<input className={detailInputClass} required inputMode="decimal" value={rentAmount}
        onChange={event => setRentAmount(event.target.value)} /></label>
      <label>{addCopy.step3.rentedSinceLabel}<DatePicker className={detailInputClass} required value={rentDate}
        onChange={nextIso => { if (!nextIso || nextIso <= istToday()) setRentDate(nextIso); }} /></label>
      <Button type="submit">{panelCopy.owners.save}</Button>
      <Button type="button" onClick={() => setRentMode(null)}>{addCopy.step1.cancel}</Button>
    </form>}
    <PropertyReference id={id} currentValue={property.current_value} pin={property.pin} change={change} />
    {reminder && typeof reminder.value_used === "string" && typeof reminder.typed_value === "string" && typeof reminder.net_value === "string"
      && typeof reminder.source_label === "string" && typeof reminder.message === "string" && <PropertyReminderCard
        data={{ ...reminder, value_used: reminder.value_used, typed_value: reminder.typed_value,
          net_value: reminder.net_value, source_label: reminder.source_label, message: reminder.message }}
        onUpdateValue={onUpdateValue}
        onKeep={() => { /* No property reminder answer endpoint. */ }}
        onSnooze={() => { /* No property reminder snooze endpoint. */ }} />}
    {settings.data?.family_limit && <RemindersSettingsBlock data={settings.data} kinds={settings.data.kinds}
      onChannelChange={(kind, channel, on) => {
        // Send only the changed channel; the backend skips null channels.
        void change(async () => { await putReminderSettings({ kinds: [{ kind, [channel]: on }] }); settings.retry(); });
      }} />}
    {[reminders, settings].filter(resource => resource.status === "error").map((resource, index) =>
      <p key={index} role="alert">{copy.errorText}<Button onClick={resource.retry}>{copy.retry}</Button></p>)}
  </>;
}

function NewLoan({ id, change, onSaved }: { id: string; change: Change; onSaved: () => void }) {
  const [amount, setAmount] = useState("");
  const [emi, setEmi] = useState("");
  const [rate, setRate] = useState("");
  const [months, setMonths] = useState("");
  const [firstEmi, setFirstEmi] = useState("");
  return <form className="flex flex-wrap items-end gap-3" onSubmit={event => {
    event.preventDefault();
    const tenure = months === "" ? undefined : Number(months);
    if (tenure !== undefined && (!Number.isInteger(tenure) || tenure <= 0)) return;
    if (!firstEmi) return; // DatePicker has no native "required" check, so guard here
    void change(async () => {
      const known = { ...(amount ? { amount } : {}), ...(emi ? { emi } : {}),
        ...(rate ? { rate } : {}), ...(tenure !== undefined ? { months: tenure } : {}) };
      if (Object.keys(known).length < 3) throw new Error(copy.notAvailable);
      const terms = Object.keys(known).length === 3 ? await solveLoan(known) : known;
      await postPropertyLoan(id, { amount: terms.amount, emi: terms.emi, rate: terms.rate, months: terms.months, first_emi_date: firstEmi });
      onSaved();
    });
  }}>
    <label>{panelCopy.solve.amount}<input className={detailInputClass} inputMode="decimal" value={amount} onChange={event => setAmount(event.target.value)} /></label>
    <label>{panelCopy.solve.emi}<input className={detailInputClass} inputMode="decimal" value={emi} onChange={event => setEmi(event.target.value)} /></label>
    <label>{panelCopy.solve.rate}<input className={detailInputClass} inputMode="decimal" value={rate} onChange={event => setRate(event.target.value)} /></label>
    <label>{panelCopy.solve.tenure}<input className={detailInputClass} type="number" min="1" max="1200" step="1" value={months} onChange={event => setMonths(event.target.value)} /></label>
    <label>{addCopy.step3.startDateLabel}<DatePicker className={detailInputClass} required value={firstEmi} onChange={nextIso => { if (!nextIso || nextIso <= istToday()) setFirstEmi(nextIso); }} /></label>
    <Button type="submit">{panelCopy.solve.save}</Button>
    <Button type="button" onClick={onSaved}>{addCopy.step1.cancel}</Button>
  </form>;
}

function PropertyReference({ id, currentValue, pin, change }: {
  id: string; currentValue: string | null; pin: string | null; change: Change;
}) {
  const [category, setCategory] = useState<string>();
  const [draft, setDraft] = useState<ReadyReckonerTypedInputs | null>(null);
  const resource = useReadyReckoner(id, category);
  const rr = resource.data;
  const use = (value: string) => { void change(() => postReadyReckonerUse(id, { value, on: istToday() })); };
  if (resource.status === "error") return <p role="alert">{copy.errorText}<Button onClick={resource.retry}>{copy.retry}</Button></p>;
  if (!rr || currentValue === null || rr.rr_source === undefined) return null;
  const complete = rr.rate !== null && rr.reference_value !== null && rr.difference_pct !== null;
  if (rr.rr_source === "delhi_circle_rates" && complete && rr.unit && rr.area_basis && rr.source_url) return <>
    <ReadyReckonerCard mode="delhi" pin={pin ?? ""} category={category ?? rr.category ?? ""} categories={rr.categories ?? []}
      currentValue={currentValue} area={rr.area_sqm ?? undefined} onCategoryChange={setCategory}
      result={{ ...rr, rate: rr.rate!, reference_value: rr.reference_value!, difference_pct: rr.difference_pct!,
        unit: rr.unit, area_basis: rr.area_basis, source_url: rr.source_url, source_note: null }} />
    <Button onClick={() => use(rr.reference_value!)}>{rrCopy.rr.use}</Button>
  </>;
  if (rr.rr_source === "typed" && rr.unit === "sqm" && rr.value !== null && rr.difference_percent !== null) return <>
    <ReadyReckonerCard mode="typed" currentValue={currentValue}
      initialInputs={{ rate: rr.rate ?? "", unit: "sqm", area_basis: rr.area_basis === "built_up" ? "built_up" : "carpet",
        year: rr.year ?? Number(istToday().slice(0, 4)), zone_label: rr.zone_label ?? "", area: rr.area_sqm ?? "" }}
      result={{ rr_source: rr.rr_source, value: rr.value, difference_percent: rr.difference_percent, label: rr.label }}
      onCalculate={setDraft} onUse={() => {
        if (!draft) { use(rr.value!); return; }
        void change(async () => {
          const result = await postReadyReckoner(id, { rate: draft.rate, unit: draft.unit, area_basis: draft.area_basis });
          if (result.value === null) throw new Error(copy.notAvailable);
          await postReadyReckonerUse(id, { value: result.value, on: istToday() });
        });
      }} />
    {draft && <Button onClick={() => { void change(() => postReadyReckoner(id, {
      rate: draft.rate, unit: draft.unit, area_basis: draft.area_basis,
    })); }}>{panelCopy.owners.save}</Button>}
  </>;
  return <>
    {(rr.categories ?? []).length > 0 && <label>{rrCopy.delhi.category}<select className={detailInputClass} value={category ?? ""}
      onChange={event => setCategory(event.target.value)}>
      <option value="">{copy.notAvailable}</option>
      {rr.categories.map(letter => <option key={letter} value={letter}>{rrCopy.delhi.categoryOption.replace("{letter}", letter)}</option>)}
    </select></label>}
    <form className="flex flex-wrap items-end gap-3" onSubmit={event => { event.preventDefault(); if (draft) void change(() => postReadyReckoner(id, {
      rate: draft.rate, unit: "sqm", area_basis: draft.area_basis,
    })); }}>
      <label>{rrCopy.rr.rate}<input className={detailInputClass} required inputMode="decimal" value={draft?.rate ?? ""}
        onChange={event => setDraft({ rate: event.target.value, unit: "sqm", area_basis: draft?.area_basis ?? "carpet",
          year: Number(istToday().slice(0, 4)), zone_label: "", area: "" })} /></label>
      <span>{rrCopy.rr.perSqm}</span>
      <label>{rrCopy.rr.areaBasis}<select className={detailInputClass} value={draft?.area_basis ?? "carpet"}
        onChange={event => setDraft({ rate: draft?.rate ?? "", unit: "sqm",
          area_basis: event.target.value === "built_up" ? "built_up" : "carpet",
          year: Number(istToday().slice(0, 4)), zone_label: "", area: "" })}>
        <option value="carpet">{rrCopy.rr.carpet}</option>
        <option value="built_up">{rrCopy.rr.builtUp}</option>
      </select></label>
      <Button type="submit">{panelCopy.owners.save}</Button>
    </form>
  </>;
}
