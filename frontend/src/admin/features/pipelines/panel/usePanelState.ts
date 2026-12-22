import { useEffect, useMemo, useRef, useState } from "react";
import { fileIdentity, forgetSent, wasSent, type FolderAccess } from "./folderPickup";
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
  folderState: "ready" | "ask" | "none" | null;
  folderFiles: number;
  busyElsewhere: boolean;
  /** The server refused the last action, or it failed there. */
  error: boolean;
  /** Grows with every action that did not go through, so that its button can be pressed again. */
  failures: number;
}
export interface PanelOptions { source: Source; subfolder: (item: DueItem) => string; pageUrlFor?: (file: File) => Promise<string | null> }
export interface PanelActions {
  addNote(note: LocalNote): void;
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
  chooseFolder(force?: boolean): Promise<void>;
  back(): void;
  dropFiles(files: File[]): Promise<void>;
}

const initialState = (): PanelState => ({ due: null, intake: null, screen: "list", uploads: [], notes: [],
  savedThisSession: [], offline: false, keyInvalid: false, closed: [], collecting: false,
  folderState: null, folderFiles: 0, busyElsewhere: false, error: false, failures: 0 });
const defaultOptions: PanelOptions = { source: "admin_collect", subfolder: () => "" };
const houseKey = (item: Pick<DueItem, "kind" | "amc_name">) => `${item.kind}:${item.amc_name}`;
type Later = Record<string, number>;
function readLater(key = "amc-later", fallback: Later = {}): Later {
  try {
    const stored = localStorage.getItem(key);
    if (stored === null) return fallback;
    const value: unknown = JSON.parse(stored);
    if (!value || typeof value !== "object" || Array.isArray(value)) return fallback;
    return Object.fromEntries(Object.entries(value).filter((entry): entry is [string, number] => typeof entry[1] === "number" && Number.isFinite(entry[1])));
  } catch { return fallback; }
}
function hasProblems(intake: Intake, notes: LocalNote[]): boolean {
  return intake.files.some(file => ["wrong_month", "wrong_house", "no_table", "unreadable"].includes(file.result)) ||
    notes.some(note => ["not_from_site", "too_large", "wrong_type", "send_failed"].includes(note.kind));
}

/** Dropped files not sent yet. Outside the machine: another month or a new key builds a new one. */
const unsent = new Map<string, File[]>();
export function forgetAllUnsent() { unsent.clear(); }
const unchecked = (intake: Intake) => (intake.status === "ready" || intake.status === "needs_look") && intake.files.some(file => file.result === "received");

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
  let queueId: number | null = null;
  let queueGeneration = 0;
  let starting: Promise<Intake | null> | null = null;
  let pending: File[] = [];
  let checking = false;
  let autoChecked = false;
  let intakeRevision = 0;
  let evaluating = false;
  let startedAt = 0;
  let scanGeneration = 0;
  let observations = new Map<string, { identity: string; at: number }>();
  let starts = readLater("amc-started");
  let lastSavedSub: string | null = null;
  let folderCountGeneration = 0;
  let releaseLock: (() => void) | null = null;
  let lockEnded: Promise<unknown> = Promise.resolve();
  let recheckedAt: string | null = null;
  const valid = (token: number) => active && generation === token;
  const ended = (intake: Intake) => ["saved", "cancelled", "removed"].includes(intake.status);

  function storeStarts() {
    starts = Object.fromEntries(Object.entries(starts).sort((a, b) => a[1] - b[1]).slice(-100));
    try { localStorage.setItem("amc-started", JSON.stringify(starts)); } catch { /* Keep start times for this session. */ }
  }
  async function folderStatus(token = generation) {
    if (!folder) return;
    try {
      const folderState = await folder.state();
      if (valid(token)) update({ folderState });
    } catch (error) { failed(error, token); }
  }
  async function countFolder() {
    const sub = lastSavedSub;
    const token = ++folderCountGeneration;
    if (!folder || sub === null) return;
    try {
      let folderFiles = 0;
      for (const handle of await folder.list(sub)) if (wasSent(await handle.getFile())) folderFiles++;
      if (active && token === folderCountGeneration) update({ folderFiles });
    } catch (error) { failed(error, generation); }
  }
  async function refreshDue() {
    const token = ++dueGeneration;
    try {
      const due = await api.due(state.due?.period);
      if (!active || token !== dueGeneration) return;
      serverDue = due;
      update({ offline: false, keyInvalid: false });
      reorderDue();
    } catch (error) { if (token === dueGeneration) failed(error, generation, selected !== null); }
  }
  async function acquireLock(token: number, scanToken: number): Promise<boolean> {
    if (typeof navigator === "undefined" || !navigator.locks) return true;
    // One request after another: our own earlier lock is let go a moment after stopScanning, and would
    // otherwise look like another tab.
    return new Promise(resolve => {
      lockEnded = lockEnded.then(() => navigator.locks.request("unifolio-collect", { ifAvailable: true }, async lock => {
        if (!valid(token) || scanToken !== scanGeneration) { resolve(false); return; }
        if (!lock) { update({ busyElsewhere: true }); resolve(false); return; }
        await new Promise<void>(release => { releaseLock = release; resolve(true); });
      })).catch(error => { failed(error, token); resolve(false); });
    });
  }

  function update(change: Partial<PanelState>) {
    if (!active) return;
    state = { ...state, ...change };
    publish(state);
    schedulePoll();
    if (!evaluating) {
      evaluating = true;
      queueMicrotask(() => {
        evaluating = false;
        if (!active || state.keyInvalid || checking || starting || pending.length || !selected) return;
        const intake = state.intake;
        if (!autoChecked && intake?.status === "open" && !intake.waiting && intake.error !== "check_stopped" &&
          intake.expected_labels.length > 0 && intake.missing_labels.every(label => state.closed.includes(label)) && state.uploads.length === 0 && !queue?.files().length) {
          autoChecked = true;
          void intakeAction(id => api.check(id)); // keeps the notes: nobody has had the time to read them
        } else if (intake && unchecked(intake) && !intake.waiting && intake.result && recheckedAt !== intake.result.checked_at &&
          state.uploads.length === 0 && !queue?.files().length) {
          recheckedAt = intake.result.checked_at; // a file arrived during the check: once more, with it
          void intakeAction(id => api.check(id));
        }
      });
    }
  }
  function failed(error: unknown, token: number, quiet = false) {
    if (!valid(token)) return;
    if (error instanceof PanelApiError) {
      if (error.status === 401) {
        actions.stop();
        queue?.pause();
        update({ keyInvalid: true });
      }
      if (error.status === 0 || error.status >= 502 && error.status <= 504) update({ offline: true });
      else if (error.status !== 401 && !quiet) update({ error: true });
    }
  }
  function accept(intake: Intake, token: number) {
    if (!valid(token)) return;
    if (queue && queueId !== intake.id) {
      pending.push(...queue.files());
      queue.dispose();
      queue = null;
      queueId = null;
      queueGeneration++;
      update({ uploads: [] });
    }
    intakeRevision++;
    const justEnded = ended(intake) && state.intake !== null && !ended(state.intake);
    let screen = state.screen;
    if (intake.error !== "check_stopped") {
      if (intake.status === "saved") screen = "saved";
      else if (unchecked(intake)) screen = "collect"; // Save would be refused until the new file is checked
      else if (intake.status === "ready" || intake.status === "needs_look") screen = hasProblems(intake, state.notes) ? "problems" : "check";
      else screen = "collect";
    }
    const savedThisSession = intake.status === "saved" && !state.savedThisSession.some(saved => saved.id === intake.id)
      ? [...state.savedThisSession, intake] : state.savedThisSession;
    update({ intake: { ...intake, missing_labels: intake.missing_labels.filter(label => !state.closed.includes(label)) },
      screen, savedThisSession, offline: false, keyInvalid: false });
    if (ended(intake)) {
      actions.stop();
      queue?.pause();
    }
    if (justEnded) void refreshDue(); // the save itself ends later than its answer
    if (intake.status === "saved") {
      // A later start of this house takes new downloads only, not the files of this save (they may be the wrong ones).
      endStart(`${intake.period}:${houseKey(intake)}`);
    }
    if (intake.status === "saved" && selected) {
      lastSavedSub = options().subfolder(selected);
      void countFolder();
    }
  }
  /** Moved to now, not deleted: in the shared folder another house must still see that this one was collected later. */
  function endStart(key: string) {
    starts = readLater("amc-started", starts);
    if (!(key in starts)) return;
    starts[key] = Date.now();
    storeStarts();
  }
  function addNote(note: LocalNote) {
    const notes = [...state.notes.filter(row => row.kind !== note.kind || row.name !== note.name), note];
    const checked = state.intake?.status === "ready" || state.intake?.status === "needs_look";
    update({ notes, ...(checked && state.intake && hasProblems(state.intake, notes) ? { screen: "problems" as const } : {}) });
  }
  function queueFor(intake: Intake): UploadQueue {
    if (queue && queueId === intake.id) return queue;
    queue?.dispose();
    queueId = intake.id;
    const token = generation;
    const queueToken = ++queueGeneration;
    const current = () => valid(token) && queueGeneration === queueToken;
    queue = uploadQueue(api, intake.id, intake.period, options().source === "extension" ? selected?.page_url ?? null : null, {
      uploads: uploads => { if (current()) update({ uploads }); },
      note: note => { if (current()) addNote(note); },
      result: result => {
        if (!current()) return;
        const incoming = result.intake;
        accept(state.intake?.status === "checking" && incoming.status === "open" ? {
          ...state.intake, files: incoming.files, expected_labels: incoming.expected_labels, missing_labels: incoming.missing_labels,
        } : incoming, token);
      },
      error: error => { if (current()) failed(error, token, true); }, // the file has its own note
    }, options().pageUrlFor);
    return queue;
  }
  function stopScanning() {
    releaseLock?.();
    releaseLock = null;
    scanGeneration++;
    clearTimeout(scanTimer);
    scanTimer = undefined;
    observations.clear();
  }
  const unsentKey = (item: DueItem) => `${state.due?.period ?? ""}:${houseKey(item)}`;
  function forgetUnsent() {
    queue?.dispose(true);
    queue = null;
    pending = [];
  }
  function closeHouse() {
    if (state.intake?.status === "checking") void refreshDue(); // it may be saved by the time the list is needed
    if (selected) {
      const left = [...pending, ...(queue?.files() ?? [])];
      if (left.length) unsent.set(unsentKey(selected), left);
      else unsent.delete(unsentKey(selected));
    }
    generation++;
    stopScanning();
    clearTimeout(pollTimer);
    pollTimer = undefined;
    pollController?.abort();
    pollController = null;
    polling = false;
    queue?.dispose();
    queue = null;
    queueId = null;
    queueGeneration++;
    starting = null;
    pending = [];
    selected = null;
    checking = false;
    autoChecked = false;
    recheckedAt = null;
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
      const shown = state.intake;
      if (!valid(token) || !shown) return;
      polling = true;
      const controller = new AbortController();
      pollController = controller;
      const revision = intakeRevision;
      try {
        const answer = await api.get(shown.id, controller.signal);
        if (revision === intakeRevision) { accept(answer, token); if (state.error) update({ error: false }); }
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
    if (state.intake && !forceStart && !ended(state.intake)) return state.intake;
    const token = generation;
    const item = selected;
    const promise = (async () => {
      try {
        const intake = !forceStart && !state.intake && item.intake_id !== null
          ? await api.get(item.intake_id)
          : await api.start(item.kind, item.amc_name, state.due?.period ?? "", source);
        if (!valid(token)) return null;
        accept(intake, token);
        if (ended(intake)) {
          if (forceStart) return null;
          const fresh = await api.start(item.kind, item.amc_name, state.due?.period ?? "", source);
          if (!valid(token)) return null;
          accept(fresh, token);
          return ended(fresh) ? null : fresh;
        }
        return intake;
      } catch (error) { failed(error, token); return null; }
      finally { if (valid(token)) starting = null; }
    })();
    starting = promise;
    return promise;
  }
  async function sendPending(onlyName?: string) {
    const token = generation;
    const wanted = () => pending.filter(file => onlyName === undefined || file.name === onlyName);
    if (wanted().length === 0 || state.keyInvalid) return;
    const intake = await ensure(options().source === "extension" ? "extension" : "admin_drop");
    if (!valid(token)) return;
    const files = wanted(); // after ensure: a new intake hands the old queue's files back to pending
    if (!intake) {
      for (const file of files) addNote({ kind: "send_failed", name: file.name });
      return;
    }
    const identities = new Set(files.map(fileIdentity));
    pending = pending.filter(file => !identities.has(fileIdentity(file)));
    update({ notes: state.notes.filter(note => note.kind !== "send_failed" || !files.some(file => file.name === note.name)) });
    if (!ended(intake)) queueFor(intake).add(files, true);
  }
  async function scan(token: number, scanToken: number) {
    const item = selected;
    if (!folder || !item || !valid(token) || !state.collecting || scanToken !== scanGeneration) return;
    try {
      await folderStatus(token);
      if (!valid(token) || !state.collecting || scanToken !== scanGeneration || state.folderState !== "ready") return;
      const handles = await folder.list(options().subfolder(item));
      const next = new Map<string, { identity: string; at: number }>();
      const stable: File[] = [];
      for (const handle of handles) {
        // The two kinds of one house share a folder; the server takes PDF for factsheets only.
        if (!(item.kind === "factsheet" ? /\.pdf$/i : /\.(xlsx|xls|zip)$/i).test(handle.name)) continue;
        const file = await handle.getFile();
        if (file.lastModified < startedAt || state.intake && wasSent(file, state.intake.period, state.intake.id)) continue;
        const identity = fileIdentity(file);
        const previous = observations.get(file.name);
        const observation = previous?.identity === identity ? previous : { identity, at: Date.now() };
        next.set(file.name, observation);
        if (Date.now() - observation.at >= 2000) stable.push(file);
      }
      if (!valid(token) || !state.collecting || scanToken !== scanGeneration) return;
      observations = next;
      if (state.intake && !ended(state.intake)) queueFor(state.intake).add(stable);
    } catch (error) { failed(error, token); }
    finally {
      if (valid(token) && state.collecting && scanToken === scanGeneration) scanTimer = setTimeout(() => { void scan(token, scanToken); }, 2000);
    }
  }
  async function intakeAction(action: (id: number) => Promise<Intake>) {
    const token = generation;
    if (!state.intake || checking) return;
    checking = true;
    const id = state.intake.id;
    if (state.error) update({ error: false });
    try { accept(await action(id), token); }
    catch (error) {
      failed(error, token);
      if (valid(token)) update({ failures: state.failures + 1 });
      if (error instanceof PanelApiError && error.status >= 400 && error.status < 500 && error.status !== 401) {
        try { accept(await api.get(id), token); } catch (again) { failed(again, token); } // show what the server has now
      }
    }
    finally { if (valid(token)) checking = false; }
  }
  const actions: PanelActions = {
    addNote,
    async openHouse(item) {
      closeHouse();
      selected = item;
      const token = generation;
      pending = unsent.get(unsentKey(item)) ?? [];
      update({ intake: null, screen: "collect", uploads: [], closed: [], collecting: false, busyElsewhere: false, error: false,
        notes: pending.map(file => ({ kind: "send_failed" as const, name: file.name })) });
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
      const requestedAt = Date.now();
      update({ error: false });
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
      if (state.keyInvalid || !await acquireLock(token, scanToken)) return;
      if (!valid(token) || scanToken !== scanGeneration) return;
      update({ busyElsewhere: false });
      await folderStatus(token);
      if (!valid(token) || scanToken !== scanGeneration) return;
      if (!state.due) await refreshDue();
      if (!valid(token) || scanToken !== scanGeneration) return;
      if (state.due) {
        const key = `${state.due.period}:${houseKey(item)}`;
        starts = readLater("amc-started", starts);
        startedAt = starts[key] ?? requestedAt;
        // Houses share one folder in the Admin page: after another house was collected, this house's old
        // start time would pick up the other one's files.
        if (options().subfolder(item) === "" && Object.entries(starts).some(([other, at]) => other !== key && at >= startedAt)) startedAt = requestedAt;
        starts[key] = startedAt;
        storeStarts();
      }
      const intake = await ensure(options().source, true);
      if (!valid(token) || scanToken !== scanGeneration) return;
      if (!intake || ended(intake)) { actions.stop(); return; }
      update({ collecting: true });
      queue?.resume();
      await sendPending();
      if (!valid(token) || scanToken !== scanGeneration || !state.collecting) return;
      void scan(token, scanToken);
    },
    stop() { stopScanning(); update({ collecting: false }); },
    checkNow: () => {
      const names = new Set([...pending.map(file => file.name), ...(queue?.files() ?? []).map(file => file.name)]);
      update({ notes: state.notes.filter(note => !["too_large", "wrong_type", "send_failed"].includes(note.kind) || names.has(note.name)) });
      return intakeAction(id => api.check(id));
    },
    async saveNow() {
      await intakeAction(async id => {
        // Another tab, or the Collector, may have checked other files since: save only the check on the screen.
        const shown = state.intake?.result?.checked_at;
        const now = await api.get(id);
        return now.result?.checked_at === shown && !unchecked(now) && !ended(now) ? api.save(id) : now;
      });
    },
    async cancel() {
      const token = generation;
      if (!state.intake) {
        forgetUnsent();
        if (selected && state.due) endStart(`${state.due.period}:${houseKey(selected)}`);
        actions.back();
        return;
      }
      const intake = state.intake;
      const cancellingQueue = queue;
      actions.stop();
      cancellingQueue?.pause();
      try {
        await api.cancel(intake.id);
        cancellingQueue?.dispose(true);
        forgetSent(intake.id);
        endStart(`${intake.period}:${houseKey(intake)}`);
        if (valid(token)) { forgetUnsent(); update({ offline: false }); actions.back(); }
        else void refreshDue();
      } catch (error) {
        failed(error, token);
        if (valid(token) && !state.keyInvalid) cancellingQueue?.resume();
      }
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
      if (!state.due || state.keyInvalid) await refreshDue();
      if (!valid(token)) return;
      if ((selected && !state.intake && selected.intake_id !== null) || (state.keyInvalid && state.intake)) {
        const id = state.intake?.id ?? selected?.intake_id;
        if (id === null || id === undefined) return;
        try { accept(await api.get(id), token); } catch (error) { failed(error, token); return; }
      }
      if (!valid(token) || state.keyInvalid) return;
      if (state.intake && ended(state.intake) && queue?.files().length) {
        const fresh = await ensure(options().source === "extension" ? "extension" : "admin_drop");
        if (!fresh || !valid(token)) return;
      }
      const failedNames = state.notes.filter(note => note.kind === "send_failed" && !pending.some(file => file.name === note.name)).map(note => note.name);
      await sendPending();
      if (!valid(token)) return;
      for (const name of failedNames) {
        update({ notes: state.notes.filter(note => note.name !== name || note.kind !== "send_failed") });
        queue?.retry(name);
      }
      queue?.resume();
    },
    async chooseFolder(force = false) {
      if (!folder) return;
      const token = generation;
      try { await folder.choose(force); await folderStatus(token); }
      catch (error) { if (!(error instanceof DOMException && error.name === "AbortError")) failed(error, token); }
    },
    async clearFolder() {
      if (!folder) return 0;
      const sub = lastSavedSub ?? (selected ? options().subfolder(selected) : null);
      if (sub === null) return 0;
      let count = 0;
      try { count = await folder.clear(sub); } catch (error) { failed(error, generation); }
      await countFolder();
      return count;
    },
    back() {
      closeHouse();
      update({ intake: null, screen: "list", uploads: [], notes: [], closed: [], collecting: false, error: false });
      void refreshDue();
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
      void folderStatus();
      void refreshDue();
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
