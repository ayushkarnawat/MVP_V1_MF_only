import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import type { AdminMe } from "../../lib/adminTypes";
import { can } from "../../lib/permissions";
import { signalSignedOut } from "../../lib/adminApi";
import { adminErrorCopy } from "../../shell/adminErrorCopy";
import { Banner } from "../../ui/Banner";
import { CollectorDevices, type CollectorBrowserState } from "./CollectorDevices";
import { COLLECTOR_ID, collectorStatus, connectCollector } from "./connectCollector";
import { HousePanel } from "./HousePanel";
import { IntakeHistory } from "./IntakeHistory";
import * as pageApi from "./pageApi";
import { PipelinesView, type PipelinesTab } from "./PipelinesView";
import { RemoveDialog } from "./RemoveDialog";
import { folderAccess, type FolderAccess } from "./panel/folderPickup";
import { adminPanelApi } from "./panel/panelApi";
import type { CollectorDevice, DueItem, DueList, Intake } from "./panel/types";
import { usePanelState } from "./panel/usePanelState";

/** The date in India now, as YYYY-MM-DD: moved by 5:30 h and read as UTC, because Admin code does not use Intl. */
function indiaToday(): string {
  return new Date(Date.now() + 19_800_000).toISOString().slice(0, 10);
}
function finishedMonths(): string[] {
  const [year, month] = indiaToday().split("-").map(Number);
  return Array.from({ length: 12 }, (_, index) => new Date(Date.UTC(year, month - 1 - index, 0)).toISOString().slice(0, 10));
}
const loading = <p role="status">Loading…</p>;
const errorNotice = <Banner tone="neg" role="alert">{adminErrorCopy.message}</Banner>;

export function PipelinesPage({ me }: { me: AdminMe }) {
  if (!can(me, "pipelines.run")) return <div role="alert"><p>You are not allowed to open this page.</p></div>;
  return <PageVisit me={me} />;
}

function PageVisit({ me }: { me: AdminMe }) {
  const [params] = useSearchParams();
  const [folder] = useState(() => folderAccess());
  const [way, setWay] = useState<"collect" | "drop">(() => folder ? "collect" : "drop");
  const [months] = useState(finishedMonths);
  const connecting = useRef(false);
  const candidate = params.get("month");
  const month = candidate !== null && months.includes(candidate) ? candidate : null;
  // Changing period disposes the old machine, including uploads and polling, without requesting its due list again.
  return <PageMonth key={month ?? "default"} me={me} folder={folder} way={way} onWay={setWay} month={month} months={months} connecting={connecting} />;
}

interface PageMonthProps {
  me: AdminMe;
  folder: FolderAccess | null;
  way: "collect" | "drop";
  onWay: (way: "collect" | "drop") => void;
  month: string | null;
  months: string[];
  connecting: { current: boolean };
}

function PageMonth({ me, folder, way, onWay, month, months, connecting }: PageMonthProps) {
  const [params, setParams] = useSearchParams();
  const tab: PipelinesTab = params.get("tab") === "history" ? "history" : params.get("tab") === "collector" ? "collector" : "month";
  const [dueLoading, setDueLoading] = useState(true);
  const [dueError, setDueError] = useState(false);
  const monthApi = useMemo(() => {
    const base = adminPanelApi();
    let pending: Promise<DueList> | null = null;
    let pendingPeriod: string | undefined;
    return { ...base, due: (period?: string) => {
      const requested = month ?? period;
      if (pending && pendingPeriod === requested) return pending;
      setDueLoading(true); setDueError(false);
      pendingPeriod = requested;
      const request: Promise<DueList> = base.due(requested).catch(error => { setDueError(true); throw error; }).finally(() => {
        if (pending === request) { pending = null; setDueLoading(false); }
      });
      pending = request;
      return request;
    } };
  }, [month]);
  const [state, actions] = usePanelState(monthApi, folder, { source: way === "collect" ? "admin_collect" : "admin_drop", subfolder: () => "" });
  const period = month ?? state.due?.period ?? null;
  useEffect(() => { if (state.keyInvalid) signalSignedOut(); }, [state.keyInvalid]);
  const [rows, setRows] = useState<Intake[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState(false);
  const [historyRevision, setHistoryRevision] = useState(0);
  const historyOpened = useRef(false);
  const [devices, setDevices] = useState<CollectorDevice[]>([]);
  const [devicesLoading, setDevicesLoading] = useState(false);
  const [devicesError, setDevicesError] = useState(false);
  const [browserStatus, setBrowserStatus] = useState<{ installed: boolean; deviceId: string | null } | null>(null);
  const [pendingRemove, setPendingRemove] = useState<Intake | null>(null);
  const [removeAttempt, setRemoveAttempt] = useState(0);
  const [removeError, setRemoveError] = useState(false);
  const removing = useRef(false);
  const mounted = useRef(false);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);

  function address(change: (next: URLSearchParams) => void, replace = false) {
    const next = new URLSearchParams(params); change(next); setParams(next, { replace });
  }
  function close() {
    address(next => { next.delete("house"); next.delete("kind"); });
  }
  const house = params.get("house");
  const kind = params.get("kind");
  const selected = tab === "month" && (kind === "holdings" || kind === "factsheet")
    ? state.due?.items.find(item => item.amc_name === house && item.kind === kind) ?? null : null;
  const selectedKey = selected ? JSON.stringify([period, selected.amc_name, selected.kind]) : null;
  const opened = useRef<string | null>(null);
  const wasPanel = useRef(false);
  useEffect(() => {
    if (selectedKey === null) {
      if (opened.current !== null) { opened.current = null; wasPanel.current = false; actions.back(); }
      return;
    }
    if (opened.current !== selectedKey && selected) {
      opened.current = selectedKey; wasPanel.current = false; void actions.openHouse(selected);
      return;
    }
    if (state.screen !== "list") wasPanel.current = true;
    else if (wasPanel.current) {
      opened.current = null; wasPanel.current = false;
      const next = new URLSearchParams(params); next.delete("house"); next.delete("kind"); setParams(next, { replace: true });
    }
  }, [selectedKey, selected, state.screen, actions, params, setParams]);

  useEffect(() => {
    if (tab === "history") historyOpened.current = true;
    if ((!historyOpened.current && state.savedThisSession.length === 0) || period === null) return;
    let active = true; setHistoryLoading(true); setHistoryError(false);
    void pageApi.history(period).then(value => { if (active) setRows(value); })
      .catch(() => { if (active) setHistoryError(true); }).finally(() => { if (active) setHistoryLoading(false); });
    return () => { active = false; };
  }, [tab, period, state.savedThisSession.length, historyRevision]);

  useEffect(() => {
    if (tab !== "collector") return;
    let active = true; setDevicesLoading(true); setDevicesError(false);
    void Promise.all([pageApi.devices(), collectorStatus(COLLECTOR_ID)]).then(([list, status]) => {
      if (active) { setDevices(list); setBrowserStatus(status); }
    }).catch(() => { if (active) setDevicesError(true); }).finally(() => { if (active) setDevicesLoading(false); });
    return () => { active = false; };
  }, [tab]);

  async function connect() {
    if (connecting.current) return;
    connecting.current = true; setDevicesError(false);
    try {
      const os = /Windows/i.test(navigator.userAgent) ? "Windows" : /Macintosh|Mac OS X/i.test(navigator.userAgent) ? "macOS" : /Linux/i.test(navigator.userAgent) ? "Linux" : "this computer";
      const suffix = ` · Chrome on ${os}`;
      const name = me.name.slice(0, 200 - suffix.length) + suffix;
      const connection = await pageApi.connect(name);
      if (await connectCollector(COLLECTOR_ID, { base: location.origin, id: connection.device.id, name, key: connection.key }) !== "connected") {
        await pageApi.revoke(connection.device.id);
      } else if (mounted.current) setBrowserStatus({ installed: true, deviceId: connection.device.id });
      const list = await pageApi.devices();
      if (mounted.current) setDevices(list);
    } catch { if (mounted.current) setDevicesError(true); }
    finally { connecting.current = false; }
  }
  async function revoke(device: CollectorDevice) {
    setDevicesError(false);
    try { await pageApi.revoke(device.id); const list = await pageApi.devices(); if (mounted.current) setDevices(list); }
    catch { if (mounted.current) setDevicesError(true); }
  }
  async function remove(reason: string) {
    if (!pendingRemove || removing.current) return;
    removing.current = true; setRemoveError(false);
    try {
      await pageApi.remove(pendingRemove.id, reason);
      if (mounted.current) { setPendingRemove(null); setHistoryRevision(value => value + 1); actions.back(); }
    } catch {
      if (mounted.current) { setRemoveError(true); setRemoveAttempt(value => value + 1); }
    } finally { removing.current = false; }
  }
  function select(item: DueItem) {
    if (selected?.amc_name === item.amc_name && selected.kind === item.kind) { close(); return; }
    address(next => { next.delete("tab"); next.set("house", item.amc_name); next.set("kind", item.kind); });
  }
  const currentDevice = devices.find(device => device.id === browserStatus?.deviceId && device.revoked_at === null);
  const browser: CollectorBrowserState = !browserStatus?.installed ? { state: "not_installed", expires_at: null }
    : !currentDevice ? { state: "installed", expires_at: null }
    : { state: Date.parse(currentDevice.expires_at) <= Date.now() ? "expired" : "connected", expires_at: currentDevice.expires_at };
  const next = state.due?.items.find(item => ["due", "late", "auto_failed"].includes(item.status) && !(item.amc_name === selected?.amc_name && item.kind === selected?.kind)) ?? null;
  return <>
    {dueLoading && (tab === "month" || tab === "history" && period === null) ? loading : null}
    {dueError ? errorNotice : null}
    <PipelinesView tab={tab} onTab={value => address(next => { if (value === "month") next.delete("tab"); else next.set("tab", value); next.delete("house"); next.delete("kind"); })}
      month={period} months={months} onMonth={value => { if (months.includes(value)) address(next => { next.set("month", value); next.delete("house"); next.delete("kind"); }); }}
      due={state.due} selected={selected} onSelect={select}
      panel={selected && period ? <HousePanel item={selected} period={period} state={state} actions={actions} way={way}
        onWay={value => { if (state.collecting) actions.stop(); onWay(folder ? value : "drop"); }} canCollect={folder !== null}
        next={next} onNext={select} onClose={close} onHistory={() => address(next => { next.set("tab", "history"); next.delete("house"); next.delete("kind"); })}
        onOpenPage={() => { try { const url = new URL(selected.page_url); if (url.protocol === "https:") window.open(url.href, "_blank", "noopener"); } catch { /* Invalid site addresses are ignored. */ } }} /> : null}>
      {tab === "history" ? <>
        {historyLoading ? loading : null}{historyError ? errorNotice : null}
        {!historyLoading && !historyError && <IntakeHistory rows={rows} today={indiaToday()} onRemove={row => { setRemoveError(false); setPendingRemove(row); }}
          onOpen={row => { if (months.includes(row.period)) address(next => { next.delete("tab"); next.set("month", row.period); next.set("house", row.amc_name); next.set("kind", row.kind); }); }} />}
      </> : null}
      {tab === "collector" ? <>
        {devicesLoading ? loading : null}{devicesError ? errorNotice : null}
        {/* Nothing is claimed about this browser before it has answered. */}
        {!devicesLoading && browserStatus !== null && <CollectorDevices browser={browser} devices={devices} today={indiaToday()} onConnect={() => void connect()} onRevoke={device => void revoke(device)} />}
      </> : null}
    </PipelinesView>
    {removeError ? errorNotice : null}
    {pendingRemove ? <RemoveDialog key={`${pendingRemove.id}:${removeAttempt}`} intake={pendingRemove} onConfirm={reason => void remove(reason)} onCancel={() => { setPendingRemove(null); setRemoveError(false); }} /> : null}
  </>;
}
