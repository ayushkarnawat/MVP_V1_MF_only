import { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { PanelShell } from "@panel/PanelShell";
import { PanelNotice } from "@panel/PanelNotice";
import { PanelButton } from "@panel/PanelButton";
import { HouseList } from "@panel/HouseList";
import { StartCollecting } from "@panel/StartCollecting";
import { CollectView } from "@panel/CollectView";
import { CheckResultView } from "@panel/CheckResultView";
import { ProblemsView } from "@panel/ProblemsView";
import { SavedView } from "@panel/SavedView";
import { SheetsTable } from "@panel/SheetsTable";
import { FileNotes, PanelError } from "@panel/FileNotes";
import { collectorPanelApi, type PanelApi } from "@panel/panelApi";
import { folderAccess } from "@panel/folderPickup";
import { usePanelState } from "@panel/usePanelState";
import type { DueItem } from "@panel/types";
import { collectorCopy } from "@panel/copy/U6";
import { backLabel } from "@panel/copy/U3";
import { settingsCopy } from "@panel/copy/U4";
import { startCollectingLabel, stopLabel } from "@panel/copy/U2";
import { u5bCopy } from "@panel/copy/U5b";
import { confirmHost, httpsUrl, isQuarantined, subfolder, type Confirmation, type Placed, type Quarantined } from "./downloads";
import "../../../frontend/src/styles/palette-tokens.css";
import "../../../frontend/src/shell/theme/shell-tokens.css";
import "./sidepanel.css";

const openPage = (url: string) => { if (httpsUrl(url)) void chrome.tabs.create({ url }); };
async function pageUrlFor(file: File): Promise<string | null> {
  const { placed } = await chrome.storage.session.get("placed");
  const matches = ((placed ?? []) as Placed[]).filter(row => row.path.split("/").at(-1) === file.name);
  if (matches.length !== 1) return null;
  return matches[0].pageUrl;
}
export function Panel({ api }: { api: PanelApi }) {
  const folder = useMemo(() => folderAccess(), []);
  const [selected, select] = useState<DueItem | null>(null);
  const [sheets, showSheets] = useState(false);
  const [questions, setQuestions] = useState<Confirmation[]>([]);
  const period = useRef("");
  const [state, actions] = usePanelState(api, folder, {
    source: "extension", subfolder: item => subfolder(period.current, item.short_name), pageUrlFor,
  });
  period.current = state.due?.period ?? "";
  useEffect(() => {
    const changed = (_changes: Record<string, { newValue?: unknown }>, area: string) => {
      if (area === "session") void chrome.storage.session.get("confirmations").then(value => setQuestions((value.confirmations ?? []) as Confirmation[]));
    };
    changed({}, "session");
    chrome.storage.onChanged.addListener(changed);
    return () => { chrome.storage.onChanged.removeListener(changed); };
  }, []);
  useEffect(() => {
    // Only the panel that collects may clear this: another window's panel shares the same storage.
    if (!state.collecting || !selected || !state.due) return;
    void chrome.storage.session.set({ active: { period: state.due.period, kind: selected.kind, amc_name: selected.amc_name, short_name: selected.short_name, allowed_hosts: selected.allowed_hosts } });
    return () => { void chrome.storage.session.remove("active"); };
  }, [state.collecting, selected, state.due?.period]);
  const open = (item: DueItem) => { select(item); showSheets(false); void actions.openHouse(item); };
  const question = questions.find(row => !row.answered && row.house === selected?.amc_name);
  const intake = state.intake;
  async function drop(files: File[]) {
    if (!selected) return;
    const { extra_hosts, quarantined } = await chrome.storage.local.get(["extra_hosts", "quarantined"]);
    const approved = ((extra_hosts ?? {}) as Record<string, string[]>)[selected.amc_name] ?? [];
    const allowed = files.filter(file => {
      const blocked = isQuarantined(file.name, selected.amc_name, (quarantined ?? []) as Quarantined[], approved);
      if (blocked) actions.addNote({ kind: "not_from_site", name: file.name });
      return !blocked;
    });
    await actions.dropFiles(allowed);
  }
  return <div onDragOver={event => event.preventDefault()} onDrop={event => { event.preventDefault(); void drop(Array.from(event.dataTransfer.files)); }}>
    {state.keyInvalid && <PanelNotice kind="key" onAction={() => openPage(__COLLECTOR_BASE__)} />}
    {state.offline && <PanelNotice kind="offline" onAction={() => void actions.sendWaiting()} />}
    {state.error && <PanelError />}
    {state.folderState === "none" && <PanelNotice kind="folder" onAction={() => void actions.chooseFolder()} />}
    {state.folderState === "ask" && <PanelNotice kind="folder_again" onAction={() => void actions.chooseFolder()} />}
    {state.busyElsewhere && <div className="amc-sec" role="status">{u5bCopy.busyElsewhereText}</div>}
    {intake?.error === "check_stopped" && <PanelNotice kind="stopped" onAction={() => void actions.checkNow()} />}
    {intake?.waiting && <PanelNotice kind="waiting" onAction={() => undefined} />}
    {intake?.status === "checking" && !intake.waiting && <PanelNotice kind="checking" fileCount={intake.files.length} onAction={() => undefined} />}
    {question && <PanelNotice kind="address" house={question.shortName} onAction={() => void confirmHost(question.house, question.host, true, chrome.storage)} onDecline={() => void confirmHost(question.house, question.host, false, chrome.storage)} />}
    {state.screen === "list" && state.due && <HouseList due={state.due} onOpen={open} onOpenPage={item => { open(item); openPage(item.page_url); }} onNotOutYet={actions.notOutYet} />}
    {state.screen === "collect" && selected && <>
      {!state.collecting && <StartCollecting item={selected} intake={intake} uploads={state.uploads} notes={state.notes} closed={state.closed} onStart={() => void actions.start(selected)} onOpenPage={() => openPage(selected.page_url)} onCheck={() => void actions.checkNow()} onStop={actions.stop} />}
      <FileNotes section notes={state.notes} house={selected.short_name} onRetry={name => void actions.retry(name)} />
      {!state.collecting && intake && <div className="amc-sec"><PanelButton onClick={() => void actions.start(selected)}>{startCollectingLabel}</PanelButton></div>}
      {state.collecting && intake && <><CollectView intake={intake} uploads={state.uploads} notes={state.notes} closed={state.closed} onCheck={() => void actions.checkNow()} onClosed={labels => labels.forEach(actions.markClosed)} /><div className="amc-sec"><PanelButton onClick={actions.stop}>{stopLabel}</PanelButton></div></>}
    </>}
    {state.screen === "check" && intake && (sheets ? <SheetsTable sheets={intake.result?.sheets ?? []} onBack={() => showSheets(false)} /> : <CheckResultView key={state.failures} intake={intake} allowedHosts={selected?.allowed_hosts ?? []} autoSaveOn={state.due?.auto_save ?? false} onSave={() => void actions.saveNow()} onCancel={() => void actions.cancel()} onSeeSheets={() => showSheets(true)} />)}
    {state.screen === "problems" && intake && <ProblemsView key={`${intake.result?.checked_at ?? ""}:${state.failures}`} intake={intake} notes={state.notes} onOpenPage={() => selected && openPage(selected.page_url)} onSaveGood={() => void actions.saveNow()} onRetry={name => void actions.retry(name)} />}
    {state.screen === "saved" && <SavedView saved={state.savedThisSession} next={state.due?.items.find(row => ["due", "late", "auto_failed"].includes(row.status) && !(row.amc_name === selected?.amc_name && row.kind === selected.kind)) ?? null} folderFiles={state.folderFiles} onNext={open} onHistory={() => openPage(`${__COLLECTOR_BASE__}/admin/pipelines?tab=history`)} onClearFolder={() => void actions.clearFolder()} />}
    <div className="amc-sec amc-next-actions">
      {state.screen !== "list" && <PanelButton onClick={() => { actions.back(); select(null); }}>{backLabel}</PanelButton>}
      <PanelButton onClick={() => void actions.chooseFolder(true)}>{settingsCopy.folderButtonLabel}</PanelButton>
    </div>
  </div>;
}
function App() {
  const [api, setApi] = useState<PanelApi | null>(null);
  useEffect(() => {
    const load = () => { void chrome.storage.local.get("connection").then(({ connection }) => {
      const value = connection as { base?: string; key?: string } | undefined;
      setApi(value?.base === __COLLECTOR_BASE__ && typeof value.key === "string" ? collectorPanelApi(value.base, value.key) : null);
    }); };
    const changed = (changes: Record<string, { newValue?: unknown }>, area: string) => { if (area === "local" && "connection" in changes) load(); };
    const theme = matchMedia("(prefers-color-scheme: dark)");
    const updateTheme = () => { document.documentElement.dataset.theme = theme.matches ? "dark" : "light"; document.documentElement.classList.toggle("dark", theme.matches); };
    updateTheme(); theme.addEventListener("change", updateTheme);
    load(); chrome.storage.onChanged.addListener(changed);
    return () => { chrome.storage.onChanged.removeListener(changed); theme.removeEventListener("change", updateTheme); };
  }, []);
  return <PanelShell title={collectorCopy.title}>{api ? <Panel api={api} /> : <PanelNotice kind="key" onAction={() => openPage(__COLLECTOR_BASE__)} />}</PanelShell>;
}
createRoot(document.getElementById("root")!).render(<App />);
