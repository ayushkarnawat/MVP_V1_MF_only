import { useState } from "react";
import type { ReactNode } from "react";
import { useNavigate, useParams } from "react-router";
import { paths } from "../../shell/nav/paths";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { useAssetConsent } from "../assets-shared/hooks";
import { patchGoldHolding } from "./api";
import { GoldFundLinkCard } from "./GoldFundLinkCard";
import { GoldHoldingHeader } from "./GoldHoldingHeader";
import { GoldRemindersPanel } from "./GoldRemindersPanel";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import { useGoldDashboard, useGoldHolding, useGoldPast, useGoldReminders } from "./hooks";
import { PastHoldingsTab } from "./PastHoldingsTab";
import { PhysicalDetail } from "./PhysicalDetail";
import { PriceSourceSheet } from "./PriceSourceSheet";
import { SgbDetail } from "./SgbDetail";
import { StalePriceSheet } from "./StalePriceSheet";

function Loading() {
  return <div data-testid="gold-route-loading" role="status" aria-label={goldCopy.title} aria-busy="true" />;
}
function LoadError({ retry }: { retry: () => void }) {
  return <div role="alert">
    <p>{goldDashboardCopy.error.message}</p>
    <button type="button" onClick={retry} className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldDashboardCopy.error.retry}</button>
  </div>;
}

// Local dashboard consent pattern; W2-E owns the shared ConsentGate extraction.
function GoldAccess({ children }: { children: ReactNode }) {
  const consent = useAssetConsent();
  const navigate = useNavigate();
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  async function agree() {
    if (saving) return;
    setSaving(true);
    setFailed(false);
    try { await postAssetConsent(); consent.retry(); }
    catch { setFailed(true); }
    finally { setSaving(false); }
  }
  if (consent.status === "loading") return <Loading />;
  if (consent.status === "error" || !consent.data) return <LoadError retry={consent.retry} />;
  if (!consent.data.accepted) return <>
    {failed && <LoadError retry={() => { void agree(); }} />}
    <fieldset disabled={saving}>
      <AssetConsentScreen notice={consent.data} onAgree={() => { void agree(); }} onCancel={() => { void navigate(paths.portfolio()); }} />
    </fieldset>
  </>;
  return children;
}

function Holding({ id }: { id: string }) {
  const detail = useGoldHolding(id);
  const dashboard = useGoldDashboard();
  const reminders = useGoldReminders(id);
  const [overrideOpen, setOverrideOpen] = useState(false);
  const [sourceOpen, setSourceOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  function retry() { detail.retry(); dashboard.retry(); reminders.retry(); setFailed(false); }
  async function pledge(pledged: boolean) {
    if (saving) return;
    setSaving(true);
    setFailed(false);
    try { await patchGoldHolding(id, { pledged }); detail.retry(); dashboard.retry(); }
    catch { setFailed(true); }
    finally { setSaving(false); }
  }
  if (detail.status === "loading") return <Loading />;
  if (detail.status === "error" || !detail.data) return <LoadError retry={retry} />;
  const data = detail.data;
  const price = dashboard.data?.price;
  return <div className="space-y-4">
    <GoldHoldingHeader data={data} asOf={dashboard.data?.as_of ?? ""} />
    {failed && <LoadError retry={retry} />}
    {price && <>
      <button type="button" onClick={() => setSourceOpen(true)} className="underline decoration-dotted focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldCopy.rateSource}</button>
      <PriceSourceSheet quote={price} open={sourceOpen} onClose={() => setSourceOpen(false)} />
    </>}
    {data.holding.gold_type === "sgb" ? <SgbDetail data={data} onCorrectPayment={() => { /* No payment correction endpoint in gold.py. */ }} />
      : data.holding.gold_type === "physical" ? <>
        {dashboard.status === "loading" ? <Loading /> : dashboard.status === "error" ? <LoadError retry={dashboard.retry} /> : price ?
          <fieldset disabled={saving}>
            <PhysicalDetail data={data} price={price} onTogglePledge={next => { void pledge(next); }}
              onAddJewellerQuote={() => { /* No jeweller quote endpoint in gold.py. */ }} onOverridePrice={() => setOverrideOpen(true)} />
          </fieldset> : <p role="status">{goldDashboardCopy.unavailable.price}</p>}
        <StalePriceSheet open={overrideOpen} holding={data.holding} onClose={() => setOverrideOpen(false)}
          onSave={() => { /* The sheet emits price_per_g; price-override accepts total value. Do not send a rate as a holding value or duplicate backend valuation math. */ }} />
      </> : <GoldFundLinkCard data={data} onOpenFund={() => { /* HoldingResponse has no scheme_id; holding.id is an asset id, not a fund id. */ }} />}
    {reminders.status === "loading" ? <Loading /> : reminders.status === "error" ? <LoadError retry={reminders.retry} /> : reminders.data &&
      <GoldRemindersPanel data={reminders.data} onRemindMe={() => { /* Gold reminders only has GET; no opt-in endpoint. */ }} />}
  </div>;
}

export default function GoldHoldingRoute() {
  const { id } = useParams<{ id: string }>();
  return <GoldAccess>{id ? <Holding key={id} id={id} /> : <LoadError retry={() => { /* The route requires an id. */ }} />}</GoldAccess>;
}

function Past() {
  const past = useGoldPast();
  if (past.status === "loading") return <Loading />;
  if (past.status === "error" || !past.data) return <LoadError retry={past.retry} />;
  return <div className="space-y-4"><h1>{goldCopy.pastHoldings}</h1><PastHoldingsTab data={past.data} /></div>;
}
export function GoldPastRoute() {
  return <GoldAccess><Past /></GoldAccess>;
}
