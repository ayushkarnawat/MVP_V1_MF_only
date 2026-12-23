export interface FolderAccess {
  state(): Promise<"ready" | "ask" | "none">;
  choose(force?: boolean): Promise<void>;
  list(sub: string): Promise<FileSystemFileHandle[]>;
  clear(sub: string): Promise<number>;
}

interface SentFile { name: string; size: number; lastModified: number; period: string; intake_id: number }
let fallbackSent: SentFile[] = [];
let writeFailed = false;

function sentFiles(): SentFile[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem("amc-sent") ?? "[]");
    if (!Array.isArray(parsed)) return fallbackSent;
    const rows = parsed.filter((row: unknown): row is SentFile => typeof row === "object" && row !== null &&
      "name" in row && typeof row.name === "string" && "size" in row && typeof row.size === "number" &&
      "lastModified" in row && typeof row.lastModified === "number" && "period" in row && typeof row.period === "string" &&
      "intake_id" in row && typeof row.intake_id === "number").slice(-500);
    return writeFailed ? fallbackSent : rows;
  } catch { return fallbackSent; }
}

export function fileIdentity(file: Pick<File, "name" | "size" | "lastModified">): string {
  return JSON.stringify([file.name, file.size, file.lastModified]);
}
export function wasSent(file: File, period?: string, intakeId?: number): boolean {
  return sentFiles().some(row => (period === undefined || row.period === period) &&
    (intakeId === undefined || row.intake_id === intakeId) && fileIdentity(row) === fileIdentity(file));
}
function storeSent(rows: SentFile[]) {
  fallbackSent = rows;
  try { localStorage.setItem("amc-sent", JSON.stringify(fallbackSent)); writeFailed = false; }
  catch { writeFailed = true; }
}
export function rememberSent(file: File, period: string, intakeId: number): void {
  storeSent([...sentFiles().filter(row => row.intake_id !== intakeId || row.period !== period || fileIdentity(row) !== fileIdentity(file)),
    { name: file.name, size: file.size, lastModified: file.lastModified, period, intake_id: intakeId }].slice(-500));
}
export function forgetSent(intakeId: number): void {
  storeSent(sentFiles().filter(row => row.intake_id !== intakeId));
}

interface DirectoryHandle extends Omit<FileSystemDirectoryHandle, "values"> {
  queryPermission(options: { mode: "readwrite" }): Promise<PermissionState>;
  requestPermission(options: { mode: "readwrite" }): Promise<PermissionState>;
  values(): AsyncIterableIterator<FileSystemFileHandle | DirectoryHandle>;
}
interface PickerWindow {
  showDirectoryPicker?: (options: { id: string; mode: "readwrite"; startIn: "downloads" }) => Promise<DirectoryHandle>;
}

function storedHandle(write?: DirectoryHandle): Promise<DirectoryHandle | null> {
  return new Promise(resolve => {
    try {
      const opening = indexedDB.open("unifolio-collector", 1);
      opening.onupgradeneeded = () => {
        if (!opening.result.objectStoreNames.contains("handles")) opening.result.createObjectStore("handles");
      };
      opening.onerror = () => resolve(null);
      opening.onblocked = () => resolve(null);
      opening.onsuccess = () => {
        const db = opening.result;
        try {
          const tx = db.transaction("handles", write ? "readwrite" : "readonly");
          const store = tx.objectStore("handles");
          const request = write ? store.put(write, "folder") : store.get("folder");
          let result: DirectoryHandle | null = null;
          request.onsuccess = () => { result = write ?? (request.result as DirectoryHandle | undefined) ?? null; };
          tx.oncomplete = () => { db.close(); resolve(result); };
          tx.onerror = tx.onabort = () => { db.close(); resolve(null); };
        } catch { db.close(); resolve(null); }
      };
    } catch { resolve(null); }
  });
}

export function folderAccess(): FolderAccess | null {
  const picker = (globalThis as PickerWindow).showDirectoryPicker;
  if (typeof picker !== "function") return null;
  let handle: DirectoryHandle | null = null;
  const loaded = storedHandle().then(value => { handle = value; });
  async function directory(sub: string): Promise<DirectoryHandle | null> {
    await loaded;
    let current = handle;
    if (!current) return null;
    try {
      for (const part of sub.split("/").filter(Boolean)) {
        if (part === "." || part === "..") throw new Error("Invalid folder");
        current = await current.getDirectoryHandle(part) as unknown as DirectoryHandle;
      }
      return current;
    } catch (error) {
      if (error instanceof DOMException && error.name === "NotFoundError") return null;
      throw error;
    }
  }
  async function files(sub: string): Promise<FileSystemFileHandle[]> {
    const dir = await directory(sub);
    const result: FileSystemFileHandle[] = [];
    if (dir) for await (const entry of dir.values()) if (entry.kind === "file") result.push(entry);
    return result;
  }
  return {
    async state() {
      await loaded;
      if (!handle) return "none";
      try {
        if (await handle.queryPermission({ mode: "readwrite" }) !== "granted") return "ask";
        for await (const entry of handle.values()) { void entry; break; }
        return "ready";
      } catch (error) {
        return error instanceof DOMException && error.name === "NotFoundError" ? "none" : "ask";
      }
    },
    async choose(force = false) {
      await loaded;
      if (!force && handle) {
        try {
          if (await handle.requestPermission({ mode: "readwrite" }) === "granted") {
            for await (const entry of handle.values()) { void entry; break; }
            return;
          }
        } catch { /* Replacing an unreadable folder requires the picker. */ }
      }
      handle = await picker.call(globalThis, { id: "unifolio", mode: "readwrite", startIn: "downloads" });
      await storedHandle(handle);
    },
    list: files,
    async clear(sub) {
      const dir = await directory(sub);
      if (!dir) return 0;
      let count = 0;
      for (const entry of await files(sub)) {
        try { if (wasSent(await entry.getFile())) { await dir.removeEntry(entry.name); count++; } } catch { /* Open in Excel, say: the count shows that it is still there. */ }
      }
      return count;
    },
  };
}
