import { useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { ApiError } from "../../lib/apiClient";
import { multiplyDecimalStrings, roundToPaise } from "../../lib/decimal";
import { formatDate } from "../../lib/format";
import { Button } from "../../components/Button";
import { DatePicker } from "../../components/DatePicker";
import { Modal } from "../../components/Modal";
import { paths } from "../../shell/nav/paths";
import { ConsentGate } from "../assets-shared/ConsentGate";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { exploreCompareCopy } from "../explore/exploreCopy";
import { patchGoldHolding, postGoldPaymentCorrection, postGoldPriceOverride, postGoldReminder } from "./api";
import { GoldFundLinkCard } from "./GoldFundLinkCard";
import { GoldHoldingHeader } from "./GoldHoldingHeader";
import { GoldRemindersPanel } from "./GoldRemindersPanel";
import { goldCopy } from "./goldCopy";
import { goldAddCopy } from "./goldAddCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import { goldDetailCopy } from "./goldDetailCopy";
import { useGoldDashboard, useGoldHolding, useGoldPast, useGoldReminders, useGoldSplits } from "./hooks";
import { PastHoldingsTab } from "./PastHoldingsTab";
import { PhysicalDetail } from "./PhysicalDetail";
import { PriceSourceSheet } from "./PriceSourceSheet";
import { SgbDetail } from "./SgbDetail";
import { StalePriceSheet } from "./StalePriceSheet";
import { UnitSplitRow } from "./UnitSplitRow";
import type { GoldPriceOverrideIn, GoldReminderIn } from "./types";

function Loading() {
  return <div data-testid="gold-route-loading" role="status" aria-label={goldCopy.title} aria-busy="true" />;
}
function LoadError({ retry }: { retry: () => void }) {
  return <div role="alert">
    <p>{goldDashboardCopy.error.message}</p>
    <button type="button" onClick={retry} className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldDashboardCopy.error.retry}</button>
  </div>;
}

function Holding({ id }: { id: string }) {
  const navigate = useNavigate();
  const detail = useGoldHolding(id);
  const dashboard = useGoldDashboard();
  const reminders = useGoldReminders(id);
  const isFund = detail.data?.holding.gold_type === "etf" || detail.data?.holding.gold_type === "fund";
  const splits = useGoldSplits(isFund ? id : null);
  const [overrideSource, setOverrideSource] = useState<GoldPriceOverrideIn["source"] | null>(null);
  const [sourceOpen, setSourceOpen] = useState(false);
  const [paymentOpen, setPaymentOpen] = useState(false);
  const [amount, setAmount] = useState("");
  const [asOf, setAsOf] = useState("");
  const [saving, setSaving] = useState(false);
  const busy = useRef(false);
  const [failed, setFailed] = useState(false);
  const [responseError, setResponseError] = useState<string | null>(null);
  const [redemptionAnswered, setRedemptionAnswered] = useState(false);
  function retry() { detail.retry(); dashboard.retry(); reminders.retry(); splits.retry(); setFailed(false); setResponseError(null); }
  async function mutate(action: () => Promise<unknown>, onSuccess?: () => void) {
    if (busy.current) return;
    busy.current = true;
    setSaving(true); setFailed(false); setResponseError(null);
    try { await action(); onSuccess?.(); detail.retry(); dashboard.retry(); reminders.retry(); }
    catch (error) {
      if (error instanceof ApiError && typeof error.payload === "string") setResponseError(error.payload);
      else setFailed(true);
    }
    finally { busy.current = false; setSaving(false); }
  }
  function remind(body: GoldReminderIn) { void mutate(() => postGoldReminder(id, body)); }
  if (detail.status === "loading") return <Loading />;
  if (detail.status === "error" || !detail.data) return <LoadError retry={retry} />;
  const data = detail.data;
  const price = dashboard.data?.price;
  const schemeId = data.scheme_id ?? data.holding.scheme_id;
  const due = data.holding.gold_type === "sgb" && data.holding.status !== "past" && data.maturity_date !== null
    && dashboard.data !== null && data.maturity_date <= dashboard.data.as_of && !redemptionAnswered;
  return <div className="space-y-4">
    <GoldHoldingHeader data={data} asOf={dashboard.data?.as_of ?? ""} />
    {failed && <LoadError retry={retry} />}
    {responseError && !paymentOpen && <p role="alert">{responseError}</p>}
    {price && <>
      <button type="button" onClick={() => setSourceOpen(true)} className="underline decoration-dotted focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldCopy.rateSource}</button>
      <PriceSourceSheet quote={price} open={sourceOpen} onClose={() => setSourceOpen(false)} />
    </>}
    {data.holding.gold_type === "sgb" ? <>
      <SgbDetail data={data} onCorrectPayment={() => { setPaymentOpen(true); setResponseError(null); }} />
      <Modal isOpen={paymentOpen} onClose={() => { if (!saving) setPaymentOpen(false); }} title={goldDetailCopy.sgb.correct} variant="sheet">
        <form className="space-y-3" onSubmit={event => {
          event.preventDefault();
          if (amount.trim() && asOf) void mutate(() => postGoldPaymentCorrection(id, { amount_paid: amount.trim(), as_of: asOf }), () => setPaymentOpen(false));
        }}>
          <fieldset disabled={saving} className="space-y-3">
            <label className="block">{goldAddCopy.purchase.amount}<input className="block rounded border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]" inputMode="decimal" value={amount} onChange={event => setAmount(event.target.value)} required /></label>
            <label className="block">{goldDetailCopy.sheet.asOn}<DatePicker className="block rounded border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]" required value={asOf} onChange={setAsOf} /></label>
            {responseError && <p role="alert">{responseError}</p>}
            <Button type="submit" disabled={!amount.trim() || !asOf}>{assetsSharedCopy.steps.save}</Button>
          </fieldset>
        </form>
      </Modal>
      {due && <fieldset disabled={saving} className="space-x-3">
        <legend>{goldDetailCopy.sgb.maturity} {formatDate(data.maturity_date!)}</legend>
        <Button onClick={() => { void mutate(() => postGoldReminder(id, { kind: "redemption_asked", held: true }), () => setRedemptionAnswered(true)); }}>{exploreCompareCopy.yes}</Button>
        <Button onClick={() => { void mutate(() => postGoldReminder(id, { kind: "redemption_asked", held: false }), () => setRedemptionAnswered(true)); }}>{exploreCompareCopy.no}</Button>
      </fieldset>}
    </> : data.holding.gold_type === "physical" ? <>
      {dashboard.status === "loading" ? <Loading /> : dashboard.status === "error" ? <LoadError retry={dashboard.retry} /> : price ?
        <fieldset disabled={saving}>
          <PhysicalDetail data={data} price={price} onTogglePledge={pledged => { void mutate(() => patchGoldHolding(id, { pledged })); }}
            onAddJewellerQuote={() => setOverrideSource("jeweller_quote")} onOverridePrice={() => setOverrideSource("manual_override")} />
        </fieldset> : <>
          <p role="status">{goldDashboardCopy.unavailable.price}</p>
          <Button disabled={saving} onClick={() => setOverrideSource("jeweller_quote")}>{goldDetailCopy.physical.addQuote}</Button>
        </>}
      <fieldset disabled={saving}>
        <StalePriceSheet open={overrideSource !== null} holding={data.holding} onClose={() => { if (!saving) setOverrideSource(null); }}
          onSave={payload => {
            if (overrideSource === null) return;
            if (data.holding.fine_grams === null) { setFailed(true); return; }
            let value: string;
            // Typed prices may carry commas, a rupee sign or spaces; the API Money field takes 2 decimals.
            try { value = roundToPaise(multiplyDecimalStrings(payload.price_per_g.replace(/[,\s₹]/g, ""), data.holding.fine_grams!)); }
            catch { setFailed(true); return; }
            void mutate(() => postGoldPriceOverride(id, {
              source: overrideSource,
              value,
              as_of: payload.as_of, note: payload.note,
            }), () => setOverrideSource(null));
          }} />
      </fieldset>
    </> : <GoldFundLinkCard data={data} onOpenFund={() => { if (schemeId) void navigate(paths.mutualFunds.fund(schemeId)); }} />}
    {isFund && (splits.status === "loading" ? <Loading /> : splits.status === "error" ? <LoadError retry={splits.retry} /> : splits.data && splits.data.banner ?
      <UnitSplitRow data={{ ...splits.data, rows: splits.data.rows.map(row => ({ ...row, note: row.note ?? undefined })) }} onReport={() => { /* No split-report endpoint. Confirmation is admin-only. */ }} /> : null)}
    {reminders.status === "loading" ? <Loading /> : reminders.status === "error" ? <LoadError retry={reminders.retry} /> : reminders.data &&
      <fieldset disabled={saving}><GoldRemindersPanel data={reminders.data} onRemindMe={payload => {
        remind(payload.kind === "sgb_early_exit" ? { kind: "sgb_early_exit_opt_in", held: true } : { kind: "snooze", date: payload.date });
      }} /></fieldset>}
  </div>;
}

export default function GoldHoldingRoute() {
  const { id } = useParams<{ id: string }>();
  return <ConsentGate>{id ? <Holding key={id} id={id} /> : <LoadError retry={() => { /* The route requires an id. */ }} />}</ConsentGate>;
}

function Past() {
  const past = useGoldPast();
  if (past.status === "loading") return <Loading />;
  if (past.status === "error" || !past.data) return <LoadError retry={past.retry} />;
  return <div className="space-y-4"><h1>{goldCopy.pastHoldings}</h1><PastHoldingsTab data={past.data} /></div>;
}
export function GoldPastRoute() {
  return <ConsentGate><Past /></ConsentGate>;
}
