import { fileIdentity, rememberSent, wasSent } from "./folderPickup";
import { PanelApiError, type PanelApi } from "./panelApi";
import type { LocalNote, PanelUpload, UploadResult } from "./types";

export interface UploadQueueEvents {
  uploads(value: PanelUpload[]): void;
  note(value: LocalNote): void;
  result(value: UploadResult): void;
  error(value: unknown): void;
}
export interface UploadQueue {
  /** `again`: a person chose these files, so one that failed before is sent again; the folder look never does that. */
  add(files: File[], again?: boolean): void;
  retry(name: string): void;
  pause(): void;
  resume(): void;
  files(): File[];
  dispose(forget?: boolean): void;
}
interface Entry { file: File; pct: number; status: "queued" | "sending" | "failed" | "sent" | "rejected" }

export function uploadQueue(api: PanelApi, id: number, period: string, pageUrl: string | null, events: UploadQueueEvents, pageUrlFor?: (file: File) => Promise<string | null>): UploadQueue {
  const entries = new Map<string, Entry>();
  const waiting: Entry[] = [];
  let running = false;
  let disposed = false;
  let keepSent = true;
  let paused = false;
  let controller: AbortController | null = null;
  function publish() {
    if (!disposed) events.uploads([...entries.values()].filter(row => row.status === "queued" || row.status === "sending")
      .map(row => ({ name: row.file.name, label: row.file.name.replace(/\.[^.]+$/, ""), pct: row.pct })));
  }
  async function drain() {
    if (running || disposed || paused) return;
    running = true;
    while (waiting.length && !disposed && !paused) {
      const entry = waiting.shift();
      if (!entry) break;
      if (wasSent(entry.file, period, id)) { entry.status = "sent"; publish(); continue; }
      entry.status = "sending";
      controller = new AbortController();
      publish();
      try {
        let source = pageUrl;
        if (pageUrlFor) {
          source = await pageUrlFor(entry.file);
          if (disposed || paused || controller.signal.aborted) throw new Error("Upload stopped");
          if (source !== null) {
            const url = new URL(source);
            url.search = ""; url.hash = "";
            source = url.href;
          }
        }
        const response = await api.upload(id, entry.file, source, pct => { entry.pct = pct; publish(); }, controller.signal);
        if (keepSent) rememberSent(entry.file, period, id);
        if (disposed) break;
        entry.pct = 100;
        publish();
        entry.status = "sent";
        if (response.duplicate) events.note({ kind: "duplicate", name: entry.file.name, label: response.file.label });
        events.result(response);
      } catch (error) {
        if (disposed) break;
        const unauthorized = error instanceof PanelApiError && error.status === 401;
        if (paused || controller?.signal.aborted || unauthorized) {
          if (unauthorized) paused = true;
          entry.status = "queued";
          entry.pct = 0;
          waiting.unshift(entry);
          if (unauthorized) events.error(error);
          publish();
          if (paused) break;
          continue;
        }
        entry.status = "failed";
        events.note({ kind: "send_failed", name: entry.file.name });
        events.error(error);
      } finally { controller = null; }
      publish();
    }
    running = false;
  }
  return {
    add(files, again = false) {
      if (disposed) return;
      for (const file of files) {
        const identity = fileIdentity(file);
        const known = entries.get(identity);
        if (again && known?.status === "failed") {
          known.status = "queued";
          known.pct = 0;
          waiting.push(known);
          continue;
        }
        if (known || wasSent(file, period, id)) continue;
        for (const [key, row] of entries) {
          if (row.status === "failed" && row.file.name === file.name && row.file.lastModified <= file.lastModified) entries.delete(key);
        }
        const entry: Entry = { file, pct: 0, status: "queued" };
        entries.set(identity, entry);
        const kind = file.size > 62_914_560 ? "too_large" : !/\.(xlsx|xls|zip|pdf)$/i.test(file.name) ? "wrong_type" : null;
        if (kind) { entry.status = "rejected"; events.note({ kind, name: file.name }); }
        else waiting.push(entry);
      }
      publish();
      void drain();
    },
    retry(name) {
      if (disposed) return;
      const entry = [...entries.values()].find(row => row.file.name === name && row.status === "failed");
      if (!entry) return;
      entry.status = "queued";
      entry.pct = 0;
      waiting.push(entry);
      publish();
      void drain();
    },
    pause() { paused = true; controller?.abort(); },
    resume() { if (!disposed) { paused = false; void drain(); } },
    files: () => [...entries.values()].filter(row => row.status === "queued" || row.status === "sending" || row.status === "failed").map(row => row.file),
    dispose(forget = false) { keepSent = keepSent && !forget; disposed = true; controller?.abort(); waiting.length = 0; },
  };
}
