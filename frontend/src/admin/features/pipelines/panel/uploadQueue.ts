import { fileIdentity, rememberSent, wasSent } from "./folderPickup";
import type { PanelApi } from "./panelApi";
import type { LocalNote, PanelUpload, UploadResult } from "./types";

export interface UploadQueueEvents {
  uploads(value: PanelUpload[]): void;
  note(value: LocalNote): void;
  result(value: UploadResult): void;
  error(value: unknown): void;
}
export interface UploadQueue {
  add(files: File[]): void;
  retry(name: string): void;
  dispose(): void;
}
interface Entry { file: File; pct: number; status: "queued" | "sending" | "failed" | "sent" | "rejected" }

export function uploadQueue(api: PanelApi, id: number, period: string, pageUrl: string | null, events: UploadQueueEvents): UploadQueue {
  const entries = new Map<string, Entry>();
  const waiting: Entry[] = [];
  let running = false;
  let disposed = false;
  let controller: AbortController | null = null;
  function publish() {
    if (!disposed) events.uploads([...entries.values()].filter(row => row.status === "queued" || row.status === "sending")
      .map(row => ({ name: row.file.name, label: row.file.name.replace(/\.[^.]+$/, ""), pct: row.pct })));
  }
  async function drain() {
    if (running || disposed) return;
    running = true;
    while (waiting.length && !disposed) {
      const entry = waiting.shift();
      if (!entry) break;
      entry.status = "sending";
      controller = new AbortController();
      publish();
      try {
        const response = await api.upload(id, entry.file, pageUrl, pct => { entry.pct = pct; publish(); }, controller.signal);
        rememberSent(entry.file, period);
        if (disposed) break;
        entry.pct = 100;
        publish();
        entry.status = "sent";
        if (response.duplicate) events.note({ kind: "duplicate", name: entry.file.name, label: response.file.label });
        events.result(response);
      } catch (error) {
        if (disposed) break;
        entry.status = "failed";
        events.note({ kind: "send_failed", name: entry.file.name });
        events.error(error);
      } finally { controller = null; }
      publish();
    }
    running = false;
  }
  return {
    add(files) {
      if (disposed) return;
      for (const file of files) {
        const identity = fileIdentity(file);
        if (entries.has(identity) || wasSent(file, period)) continue;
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
    dispose() { disposed = true; controller?.abort(); waiting.length = 0; },
  };
}
