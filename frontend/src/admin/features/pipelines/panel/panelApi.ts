import type { DueList, Intake, Kind, Source, UploadResult } from "./types";

export interface PanelApi {
  due(period?: string): Promise<DueList>;
  start(kind: Kind, amc: string, period: string, source: Source): Promise<Intake>;
  get(id: number, signal?: AbortSignal): Promise<Intake>;
  upload(id: number, file: File, pageUrl: string | null, onProgress: (pct: number) => void, signal?: AbortSignal): Promise<UploadResult>;
  removeFile(id: number, sha: string): Promise<Intake>;
  check(id: number): Promise<Intake>;
  save(id: number): Promise<Intake>;
  cancel(id: number): Promise<void>;
}

export class PanelApiError extends Error {
  status: number;
  code: string | null;
  constructor(status: number, code: string | null) {
    super(`Request failed (${status})`);
    this.name = "PanelApiError";
    this.status = status;
    this.code = code;
  }
}

function detail(value: unknown, key?: string): string | null {
  if (typeof value !== "object" || value === null || !("detail" in value) || typeof value.detail !== "string") return null;
  return key ? value.detail.split(key).join("[redacted]") : value.detail;
}

function panelApi(base: string, key?: string): PanelApi {
  const credentials = key === undefined ? "same-origin" : "omit";
  const auth: Record<string, string> = key === undefined ? {} : { Authorization: `Collector ${key}` };
  async function request<T>(path: string, method = "GET", body?: unknown, signal?: AbortSignal): Promise<T> {
    const controller = new AbortController();
    const abort = () => controller.abort();
    if (signal?.aborted) controller.abort();
    else signal?.addEventListener("abort", abort, { once: true });
    const timer = setTimeout(() => controller.abort(), 20_000);
    try {
      const response = await fetch(base + path, {
        method, credentials, signal: controller.signal,
        headers: body === undefined ? auth : { ...auth, "Content-Type": "application/json" },
        ...(body === undefined ? {} : { body: JSON.stringify(body) }),
      });
      if (!response.ok) {
        const value: unknown = await response.json().catch(() => null);
        throw new PanelApiError(response.status, detail(value, key));
      }
      return response.status === 204 ? undefined as T : await response.json() as T;
    } catch (error) {
      if (error instanceof PanelApiError) throw error;
      throw new PanelApiError(0, null);
    } finally { clearTimeout(timer); signal?.removeEventListener("abort", abort); }
  }
  return {
    due: period => request(`/due${period === undefined ? "" : `?period=${encodeURIComponent(period)}`}`),
    start: (kind, amc, period, source) => request("/intakes", "POST", { kind, amc_name: amc, period, source }),
    get: (id, signal) => request(`/intakes/${id}`, "GET", undefined, signal),
    removeFile: (id, sha) => request(`/intakes/${id}/files/${encodeURIComponent(sha)}`, "DELETE"),
    check: id => request(`/intakes/${id}/check`, "POST"),
    save: id => request(`/intakes/${id}/save`, "POST"),
    cancel: async id => { await request<unknown>(`/intakes/${id}/cancel`, "POST"); },
    upload: (id, file, pageUrl, onProgress, signal) => new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      const abort = () => xhr.abort();
      let timer: ReturnType<typeof setTimeout> | undefined;
      const cleanup = () => { clearTimeout(timer); signal?.removeEventListener("abort", abort); };
      const fail = () => { cleanup(); reject(new PanelApiError(0, null)); };
      const progress = () => {
        clearTimeout(timer);
        timer = setTimeout(() => { xhr.abort(); fail(); }, 60_000);
      };
      xhr.open("POST", `${base}/intakes/${id}/files`);
      xhr.withCredentials = credentials === "same-origin";
      for (const [name, value] of Object.entries(auth)) xhr.setRequestHeader(name, value);
      xhr.upload.onprogress = event => {
        progress();
        if (event.lengthComputable && event.total > 0) onProgress(Math.min(100, Math.round(event.loaded * 100 / event.total)));
      };
      xhr.onerror = fail;
      xhr.ontimeout = fail;
      xhr.onabort = fail;
      xhr.onload = () => {
        cleanup();
        let value: unknown = null;
        try { value = JSON.parse(xhr.responseText); } catch { /* Preserve HTTP status for a non-JSON error. */ }
        if (xhr.status < 200 || xhr.status >= 300) reject(new PanelApiError(xhr.status, detail(value, key)));
        else if (value === null) reject(new PanelApiError(xhr.status, null));
        else { onProgress(100); resolve(value as UploadResult); }
      };
      if (signal?.aborted) { fail(); return; }
      signal?.addEventListener("abort", abort, { once: true });
      const body = new FormData();
      body.append("file", file);
      if (pageUrl !== null) body.append("page_url", pageUrl);
      progress();
      try { xhr.send(body); } catch { fail(); }
    }),
  };
}

export function adminPanelApi(): PanelApi { return panelApi("/admin/api/pipelines"); }
export function collectorPanelApi(base: string, key: string): PanelApi {
  return panelApi(`${base.replace(/\/+$/, "")}/admin/api/collector`, key);
}
