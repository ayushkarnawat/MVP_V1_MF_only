import { useEffect, useMemo, useRef, useState } from "react";
import { fileIdentity, wasSent, type FolderAccess } from "./folderPickup";
import { PanelApiError, type PanelApi } from "./panelApi";
import type { DueItem, DueList, Intake, LocalNote, PanelUpload, Source } from "./types";
import { uploadQueue, type UploadQueue } from "./uploadQueue";

export interface PanelState {
  due: DueList | null;
  intake: Intake | null;
  screen: "list" | "collect" | "check" | "problems" | "saved";
  uploads: PanelUpload[];
  notes: LocalNote[];
  savedThisSession: Intake[];
  offline: boolean;
  keyInvalid: boolean;
  closed: string[];
  collecting: boolean;
}
export interface PanelOptions { source: Source; subfolder: (item: DueItem) => string }
export interface PanelActions {
  openHouse(item: DueItem): Promise<void>;
  notOutYet(item: DueItem): void;
  start(item: DueItem): Promise<void>;
  stop(): void;
  checkNow(): Promise<void>;
  saveNow(): Promise<void>;
  cancel(): Promise<void>;
  markClosed(label: string): void;
  retry(name: string): Promise<void>;
  sendWaiting(): Promise<void>;
  clearFolder(): Promise<number>;
  back(): void;
  dropFiles(files: File[]): Promise<void>;
}

const initialState = (): PanelState => ({ due: null, intake: null, screen: "list", uploads: [], notes: [],
  savedThisSession: [], offline: false, keyInvalid: false, closed: [], collecting: false });
const defaultOptions: PanelOptions = { source: "admin_collect", subfolder: () => "" };
const houseKey = (item: DueItem) => `${item.kind}:${item.amc_name}`;
type Later = Record<string, number>;
function readLater(): Later {
  try {
    const value: unknown = JSON.parse(localStorage.getItem("amc-later") ?? "{}");
    if (!value || typeof value !== "object" || Array.isArray(value)) return {};
    return Object.fromEntries(Object.entries(value).filter((entry): entry is [string, number] => typeof entry[1] === "number"));
  } catch { return {}; }
}
function hasProblems(intake: Intake, notes: LocalNote[]): boolean {
  return intake.files.some(file => ["wrong_month", "wrong_house", "no_table", "unreadable"].includes(file.result)) ||
    notes.some(note => ["not_from_site", "too_large", "wrong_type", "send_failed"].includes(note.kind));
}

function panelMachine(api: PanelApi, folder: FolderAccess | null, options: () => PanelOptions, publish: (state: PanelState) => void) {
  let state = initialState();
  let active = false;
  let generation = 0;
  let dueGeneration = 0;
  let selected: DueItem | null = null;
  let serverDue: DueList | null = null;
  let later = readLater();
  let laterTimer: ReturnType<typeof setTimeout> | undefined;
  let pollTimer: ReturnType<typeof setTimeout> | undefined;
  let scanTimer: ReturnType<typeof setTimeout> | undefined;
  let polling = false;
  let pollController: AbortController | null = null;
  let queue: UploadQueue | null = null;
  let starting: Promise<Intake | null> | null = null;
  let pending: File[] = [];
  let checking = false;
  let autoChecked = false;
  let intakeRevision = 0;
  let evaluating = false;
  let startedAt = 0;
  let scanGeneration = 0;
  let observations = new Map<string, { identity: string; at: number }>();
  const valid = (token: number) => active && generation === token;

  function update(change: Partial<PanelState>) {
    if (!active) return;
    state = { ...state, ...change };
    publish(state);
    schedulePoll();
    if (!evaluating) {
      evaluating = true;
      queueMicrotask(() => {
        evaluating = false;
        if (!active || autoChecked || checking || starting || pending.length || !selected) return;
        const intake = state.intake;
        if (intake?.status === "open" && !intake.waiting && intake.error !== "check_stopped" &&
          intake.expected_labels.length > 0 && intake.missing_labels.every(label => state.closed.includes(label)) && state.uploads.length === 0) {
          autoChecked = true;
          void actions.checkNow();
        }
      });
    }
  }
  function failed(error: unknown, token: number) {
    if (!valid(token)) return;
    if (error instanceof PanelApiError) {
      if (error.status === 401) update({ keyInvalid: true });
      if (error.status === 0 || error.status >= 502 && error.status <= 504) update({ offline: true });
    }
  }
  function accept(intake: Intake, token: number) {
    if (!valid(token)) return;
    intakeRevision++;
    let screen = state.screen;
    if (intake.error !== "check_stopped") {
      if (intake.status === "saved") screen = "saved";
      else if (hasProblems(intake, state.notes)) screen = "problems";
      else if (intake.status === "ready" || intake.status === "needs_look") screen = "check";
      else screen = "collect";
    }
    const savedThisSession = intake.status === "saved" && !state.savedThisSession.some(saved => saved.id === intake.id)
      ? [...state.savedThisSession, intake] : state.savedThisSession;
    update({ intake: { ...intake, missing_labels: intake.missing_labels.filter(label => !state.closed.includes(label)) },
      screen, savedThisSession, offline: false, keyInvalid: false });
    if (intake.status === "saved" || intake.status === "cancelled" || intake.status === "removed") actions.stop();
  }
  function addNote(note: LocalNote) {
    const notes = [...state.notes.filter(row => row.kind !== note.kind || row.name !== note.name), note];
    update({ notes, ...(note.kind === "duplicate" || state.screen === "collect" ? {} : { screen: "problems" as const }) });
  }
  function queueFor(intake: Intake): UploadQueue {
    if (queue) return queue;
    const token = generation;
    queue = uploadQueue(api, intake.id, intake.period, options().source === "extension" ? selected?.page_url ?? null : null, {
      uploads: uploads => { if (valid(token)) update({ uploads }); },
      note: note => { if (valid(token)) addNote(note); },
      result: result => accept(result.intake, token),
      error: error => failed(error, token),
    });
    return queue;
  }
  function stopScanning() {
    scanGeneration++;
    clearTimeout(scanTimer);
    scanTimer = undefined;
    observations.clear();
  }
  function closeHouse() {
    generation++;
    stopScanning();
    clearTimeout(pollTimer);
    pollTimer = undefined;
    pollController?.abort();
    pollController = null;
    polling = false;
    queue?.dispose();
    queue = null;
    starting = null;
    pending = [];
    selected = null;
    checking = false;
    autoChecked = false;
  }
  function schedulePoll() {
    const intake = state.intake;
    if (!selected || !intake || !(intake.status === "checking" || intake.waiting)) {
      clearTimeout(pollTimer);
      pollTimer = undefined;
      return;
    }
    if (pollTimer !== undefined || polling) return;
    const token = generation;
    pollTimer = setTimeout(async () => {
      pollTimer = undefined;
      if (!valid(token)) return;
      polling = true;
      const controller = new AbortController();
      pollController = controller;
      const revision = intakeRevision;
      try {
        const answer = await api.get(intake.id, controller.signal);
        if (revision === intakeRevision) accept(answer, token);
      } catch (error) { failed(error, token); }
      finally {
        if (valid(token)) { pollController = null; polling = false; schedulePoll(); }
      }
    }, 2000);
  }
  function reorderDue() {
    clearTimeout(laterTimer);
    if (!active || !serverDue) return;
    const due = serverDue;
    const until = (item: DueItem) => later[`${due.period}:${houseKey(item)}`] ?? 0;
    const now = Date.now();
    update({ due: { ...due, items: [...due.items.filter(item => until(item) <= now), ...due.items.filter(item => until(item) > now)] } });
    const expiries = due.items.map(until).filter(time => time > now);
    if (expiries.length) laterTimer = setTimeout(reorderDue, Math.min(...expiries) - now);
  }
  async function ensure(source: Source, forceStart = false): Promise<Intake | null> {
    if (!selected || !state.due) return null;
    if (starting) return starting;
    if (state.intake && !forceStart) return state.intake;
    const token = generation;
    const item = selected;
    const promise = (async () => {
      try {
        const intake = await api.start(item.kind, item.amc_name, state.due?.period ?? "", source);
        if (!valid(token)) return null;
        accept(intake, token);
        return intake;
      } catch (error) { failed(error, token); return null; }
      finally { if (valid(token)) starting = null; }
    })();
    starting = promise;
    return promise;
  }
  async function sendPending(onlyName?: string) {
    const token = generation;
    const files = pending.filter(file => onlyName === undefined || file.name === onlyName);
    if (files.length === 0) return;
    const intake = await ensure(options().source === "extension" ? "extension" : "admin_drop");
    if (!valid(token)) return;
    if (!intake) {
      for (const file of files) addNote({ kind: "send_failed", name: file.name });
      return;
    }
    const identities = new Set(files.map(fileIdentity));
    pending = pending.filter(file => !identities.has(fileIdentity(file)));
    update({ notes: state.notes.filter(note => note.kind !== "send_failed" || !files.some(file => file.name === note.name)) });
    queueFor(intake).add(files);
  }
  async function scan(token: number, scanToken: number) {
    const item = selected;
    if (!folder || !item || !valid(token) || !state.collecting || scanToken !== scanGeneration) return;
    try {
      if (await folder.state() !== "ready") return;
      const handles = await folder.list(options().subfolder(item));
      const next = new Map<string, { identity: string; at: number }>();
      const stable: File[] = [];
      for (const handle of handles) {
        if (!/\.(xlsx|xls|zip|pdf)$/i.test(handle.name)) continue;
        const file = await handle.getFile();
        if (file.lastModified < startedAt || wasSent(file, state.intake?.period)) continue;
        const identity = fileIdentity(file);
        const previous = observations.get(file.name);
        const observation = previous?.identity === identity ? previous : { identity, at: Date.now() };
        next.set(file.name, observation);
        if (Date.now() - observation.at >= 2000) stable.push(file);
      }
      if (!valid(token) || !state.collecting || scanToken !== scanGeneration) return;
      observations = next;
      if (state.intake) queueFor(state.intake).add(stable);
    } catch (error) { failed(error, token); }
    finally {
      if (valid(token) && state.collecting && scanToken === scanGeneration) scanTimer = setTimeout(() => { void scan(token, scanToken); }, 2000);
    }
  }
  async function intakeAction(action: (id: number) => Promise<Intake>) {
    const token = generation;
    if (!state.intake || checking) return;
    checking = true;
    try { accept(await action(state.intake.id), token); } catch (error) { failed(error, token); }
    finally { if (valid(token)) checking = false; }
  }
  const actions: PanelActions = {
    async openHouse(item) {
      closeHouse();
      selected = item;
      const token = generation;
      update({ intake: null, screen: "collect", uploads: [], notes: [], closed: [], collecting: false });
      if (item.intake_id !== null) {
        const revision = intakeRevision;
        try {
          const intake = await api.get(item.intake_id);
          if (revision === intakeRevision) accept(intake, token);
        } catch (error) { failed(error, token); }
      }
    },
    notOutYet(item) {
      if (!state.due) return;
      later = { ...later, [`${state.due.period}:${houseKey(item)}`]: Date.now() + 2 * 86400_000 };
      try { localStorage.setItem("amc-later", JSON.stringify(later)); } catch { /* Keep the current session's order. */ }
      reorderDue();
    },
    async start(item) {
      if (!selected || houseKey(selected) !== houseKey(item)) {
        const opening = actions.openHouse(item);
        const token = generation;
        const intent = scanGeneration;
        await opening;
        if (!valid(token) || intent !== scanGeneration) return;
      }
      if (state.collecting) return;
      const token = generation;
      stopScanning();
      const scanToken = scanGeneration;
      startedAt = Date.now();
      const intake = await ensure(options().source, true);
      if (!intake || !valid(token) || scanToken !== scanGeneration) return;
      update({ collecting: true });
      void scan(token, scanToken);
    },
    stop() { stopScanning(); update({ collecting: false }); },
    checkNow: () => intakeAction(id => api.check(id)),
    saveNow: () => intakeAction(id => api.save(id)),
    async cancel() {
      const token = generation;
      if (!state.intake) { actions.back(); return; }
      try { await api.cancel(state.intake.id); if (valid(token)) actions.back(); } catch (error) { failed(error, token); }
    },
    markClosed(label) {
      if (state.closed.includes(label)) return;
      update({ closed: [...state.closed, label], intake: state.intake ? {
        ...state.intake, missing_labels: state.intake.missing_labels.filter(value => value !== label),
      } : null });
    },
    async retry(name) {
      update({ notes: state.notes.filter(note => note.name !== name || note.kind !== "send_failed") });
      if (pending.some(file => file.name === name)) {
        await sendPending(name);
      } else queue?.retry(name);
    },
    async sendWaiting() {
      const token = generation;
      const failedNames = state.notes.filter(note => note.kind === "send_failed" && !pending.some(file => file.name === note.name)).map(note => note.name);
      await sendPending();
      if (!valid(token)) return;
      for (const name of failedNames) {
        update({ notes: state.notes.filter(note => note.name !== name || note.kind !== "send_failed") });
        queue?.retry(name);
      }
    },
    async clearFolder() { return folder && selected ? folder.clear(options().subfolder(selected)) : 0; },
    back() {
      closeHouse();
      update({ intake: null, screen: "list", uploads: [], notes: [], closed: [], collecting: false });
    },
    async dropFiles(files) {
      if (!selected) return;
      for (const file of files) if (!pending.some(row => fileIdentity(row) === fileIdentity(file))) pending.push(file);
      await sendPending();
    },
  };
  return {
    actions,
    mount() {
      active = true;
      const token = ++dueGeneration;
      void api.due().then(due => {
        if (!active || token !== dueGeneration) return;
        serverDue = due;
        reorderDue();
      }).catch(error => { if (token === dueGeneration) failed(error, generation); });
    },
    dispose() {
      active = false;
      dueGeneration++;
      closeHouse();
      clearTimeout(laterTimer);
    },
  };
}

export function usePanelState(api: PanelApi, folder: FolderAccess | null, options: PanelOptions = defaultOptions): [PanelState, PanelActions] {
  const [state, setState] = useState(initialState);
  const optionsRef = useRef(options);
  optionsRef.current = options;
  const machine = useMemo(() => panelMachine(api, folder, () => optionsRef.current, setState), [api, folder]);
  useEffect(() => { machine.mount(); return () => machine.dispose(); }, [machine]);
  return [state, machine.actions];
}
