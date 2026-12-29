import { API_BASE_URL, ApiError } from "../../lib/apiClient";
import { getToken } from "../auth/session";
import type { Briefing, MiraStatus, Receipt, Sheet, Turn, TurnIn, WideSheet } from "./types";

export const STREAM_TIMEOUT_MS = 20_000;

/** Mira's errors are {code, message}, plain or inside "detail". */
async function toError(res: Response): Promise<ApiError> {
  const body = (await res.json().catch(() => null)) as { detail?: unknown; code?: unknown } | null;
  return new ApiError(res.status, body?.code ? body : (body?.detail ?? `Request failed with status ${res.status}`));
}

export async function miraFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
  if (!res.ok) {
    throw await toError(res);
  }
  return res;
}

export async function getMiraStatus(signal?: AbortSignal): Promise<MiraStatus> {
  const res = await miraFetch("/mira/status", { signal });
  return (await res.json()) as MiraStatus;
}

export async function getBriefing(signal?: AbortSignal): Promise<Briefing | null> {
  const res = await miraFetch("/mira/briefing", { signal });
  if (res.status === 204) return null;
  return (await res.json()) as Briefing;
}

export async function getReceipt(id: string, signal?: AbortSignal): Promise<Receipt> {
  const res = await miraFetch(`/mira/receipts/${encodeURIComponent(id)}`, { signal });
  return (await res.json()) as Receipt;
}

export async function saveReceiptPdf(id: string): Promise<Blob | { job_id?: string }> {
  const res = await miraFetch(`/mira/receipts/${encodeURIComponent(id)}/pdf`, { method: "POST" });
  const contentType = res.headers.get("Content-Type") ?? "";
  if (contentType.includes("application/pdf")) {
    return res.blob();
  }
  return (await res.json()) as { job_id?: string };
}

export async function sendTurnFeedback(
  id: string,
  body: { helpful: boolean; reason?: string },
): Promise<void> {
  await miraFetch(`/mira/turns/${encodeURIComponent(id)}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function parseSseEvent(raw: string): { event: string; data: string } | null {
  const lines = raw.split(/\r?\n/);
  let event = "message";
  const dataLines: string[] = [];
  for (const line of lines) {
    if (!line || line.startsWith(":")) continue;
    if (line.startsWith("event:")) {
      event = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trim());
    } else if (/^(step|turn|failed)\s+\{/.test(line)) {
      const idx = line.indexOf(" ");
      return { event: line.slice(0, idx), data: line.slice(idx + 1) };
    }
  }
  if (dataLines.length === 0) return null;
  return { event, data: dataLines.join("\n") };
}

export const askMira = async (
  body: TurnIn,
  h: { onStep(text: string): void; signal: AbortSignal },
): Promise<Turn> => {
  const controller = new AbortController();
  const onParentAbort = () => controller.abort();
  if (h.signal.aborted) {
    controller.abort();
  } else {
    h.signal.addEventListener("abort", onParentAbort, { once: true });
  }

  let timer: ReturnType<typeof setTimeout> | undefined;
  let timedOut = false;
  const resetTimer = () => {
    if (timer !== undefined) clearTimeout(timer);
    timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, STREAM_TIMEOUT_MS);
  };

  resetTimer();
  try {
    const token = getToken();
    const headers = new Headers({
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    });
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }

    const res = await fetch(`${API_BASE_URL}/mira/turns`, {
      method: "POST",
      headers,
      body: JSON.stringify(body),
      signal: controller.signal,
    });

    if (!res.ok) {
      throw await toError(res);
    }

    const contentType = res.headers.get("Content-Type") ?? "";
    if (!contentType.includes("text/event-stream") || !res.body) {
      return (await res.json()) as Turn;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      resetTimer();
      if (value) {
        buffer += decoder.decode(value, { stream: true });
        const chunks = buffer.split(/\r?\n\r?\n/);
        buffer = chunks.pop() ?? "";
        for (const chunk of chunks) {
          const parsed = parseSseEvent(chunk);
          if (!parsed) continue;
          const payload = JSON.parse(parsed.data) as Record<string, unknown>;
          if (parsed.event === "step" && typeof payload.text === "string") {
            h.onStep(payload.text);
          } else if (parsed.event === "turn") {
            return payload as unknown as Turn;
          } else if (parsed.event === "failed") {
            throw new ApiError(500, payload);
          }
        }
      }
      if (done) break;
    }

    if (buffer.trim()) {
      const parsed = parseSseEvent(buffer);
      if (parsed) {
        const payload = JSON.parse(parsed.data) as Record<string, unknown>;
        if (parsed.event === "turn") {
          return payload as unknown as Turn;
        }
        if (parsed.event === "failed") {
          throw new ApiError(500, payload);
        }
      }
    }

    throw new Error("Stream ended before answer");
  } catch (error) {
    if (timedOut) {
      throw new Error("Timed out waiting for Mira");
    }
    throw error;
  } finally {
    if (timer !== undefined) clearTimeout(timer);
    h.signal.removeEventListener("abort", onParentAbort);
  }
};

export async function getSheet(
  sheet: Sheet,
  params?: { id?: string; month?: string; member_id?: string },
  signal?: AbortSignal,
): Promise<WideSheet> {
  const query = new URLSearchParams();
  if (params?.id) query.set("id", params.id);
  if (params?.month) query.set("month", params.month);
  if (params?.member_id) query.set("member_id", params.member_id);
  const qs = query.toString();
  const res = await miraFetch(`/mira/sheets/${encodeURIComponent(sheet)}${qs ? `?${qs}` : ""}`, { signal });
  return (await res.json()) as WideSheet;
}

export async function sendReaction(body: {
  target: "briefing" | "suggestion" | "turn" | "memory";
  id: string;
  value: string;
}): Promise<void> {
  await miraFetch("/mira/reactions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function changeMemory(id: string, text: string): Promise<void> {
  await miraFetch(`/mira/memories/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
}

export interface MiraPromise {
  id: string;
  about: string;
  person: string | null;
  promised: string;
  found: string | null;
  status: "differs" | "matches" | "waiting";
  return_by: string | null;
  document: { id: string; name: string; page: number } | null;
}

export async function checkPitch(
  body: { text: string; source: string; sliders?: Record<string, string> },
  signal?: AbortSignal,
): Promise<WideSheet> {
  const res = await miraFetch("/mira/pitches", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as WideSheet;
}

export async function updatePitch(
  id: string,
  body: { text?: string; source?: string; sliders?: Record<string, string> },
  signal?: AbortSignal,
): Promise<WideSheet> {
  const res = await miraFetch(`/mira/pitches/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as WideSheet;
}

export async function listPromises(signal?: AbortSignal): Promise<MiraPromise[]> {
  const res = await miraFetch("/mira/promises", { signal });
  return (await res.json()) as MiraPromise[];
}

export async function savePromise(
  body: Partial<MiraPromise> & { pitch_id?: string },
  signal?: AbortSignal,
): Promise<MiraPromise> {
  const res = await miraFetch("/mira/promises", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as MiraPromise;
}

export async function updatePromise(
  id: string,
  body: Partial<MiraPromise>,
  signal?: AbortSignal,
): Promise<MiraPromise> {
  const res = await miraFetch(`/mira/promises/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as MiraPromise;
}

export async function deletePromise(id: string, signal?: AbortSignal): Promise<void> {
  await miraFetch(`/mira/promises/${encodeURIComponent(id)}`, {
    method: "DELETE",
    signal,
  });
}
