import { API_BASE_URL, ApiError } from "../../lib/apiClient";
import { downloadReportFile, getReportJob } from "../../lib/reports/reportsApi";
import { getToken } from "../auth/session";
import type { Briefing, Chip, ConsentKey, ConsentText, Lang, MiraStatus, Receipt, Sheet, Turn, TurnIn, WideSheet } from "./types";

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

export async function getMiraKept(signal?: AbortSignal): Promise<{ consent: boolean; data: boolean }> {
  const res = await miraFetch("/mira/kept", { signal });
  return (await res.json()) as { consent: boolean; data: boolean };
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

const REPORT_POLL_MS = 1500;
const REPORT_WAIT_MS = 180_000;

/** Starts the app's own report job and waits for the finished file. It is saved in the Vault as well. */
export async function saveReceiptPdf(id: string): Promise<Blob> {
  const started = await miraFetch(`/mira/receipts/${encodeURIComponent(id)}/pdf`, { method: "POST" });
  const { job_id } = (await started.json()) as { job_id: string };
  const until = Date.now() + REPORT_WAIT_MS;
  for (;;) {
    const job = await getReportJob(job_id);
    if (job.status === "ready") return (await downloadReportFile(job_id)).blob;
    if (job.status !== "preparing" || Date.now() > until) throw new Error("The report was not finished.");
    await new Promise(done => setTimeout(done, REPORT_POLL_MS));
  }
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

export interface PointsIn {
  chart: string;
  series: string;
  member_id: string | null;
  from: string;
  to: string;
  period: string;
  scheme_id?: string;
  thread_id?: string;
}

export async function postPoints(body: PointsIn, signal?: AbortSignal): Promise<Turn> {
  const controller = new AbortController();
  const onParentAbort = () => controller.abort();
  if (signal?.aborted) {
    controller.abort();
  } else {
    signal?.addEventListener("abort", onParentAbort, { once: true });
  }

  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, STREAM_TIMEOUT_MS);

  try {
    const res = await miraFetch("/mira/points", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    return (await res.json()) as Turn;
  } catch (error) {
    if (timedOut) {
      throw new Error("Timed out waiting for Mira");
    }
    throw error;
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", onParentAbort);
  }
}

export async function orderCheck(
  body: { lines: string[] } | { fields: Record<string, string> },
  signal?: AbortSignal,
): Promise<WideSheet> {
  const res = await miraFetch("/mira/order-check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as WideSheet;
}

export async function getOutgoings(
  month: string,
  memberId?: string | null,
  signal?: AbortSignal,
): Promise<WideSheet> {
  const query = new URLSearchParams({ month });
  if (memberId) query.set("member_id", memberId);
  const res = await miraFetch(`/mira/outgoings?${query.toString()}`, { signal });
  return (await res.json()) as WideSheet;
}

export interface AddOutgoingBody {
  label: string;
  amount: string;
  frequency: "monthly" | "annual" | "once";
  next_date: string;
  member_id?: string | null;
  confirmed: true;
}

export async function addOutgoing(
  body: AddOutgoingBody,
  month: string,
  memberId?: string | null,
  signal?: AbortSignal,
): Promise<WideSheet> {
  const query = new URLSearchParams({ month });
  if (memberId) query.set("member_id", memberId);
  const res = await miraFetch(`/mira/outgoings?${query.toString()}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as WideSheet;
}

export async function deleteOutgoing(
  id: string,
  month: string,
  memberId?: string | null,
  signal?: AbortSignal,
): Promise<WideSheet> {
  const query = new URLSearchParams({ id, month });
  if (memberId) query.set("member_id", memberId);
  const res = await miraFetch(`/mira/outgoings?${query.toString()}`, {
    method: "DELETE",
    signal,
  });
  return (await res.json()) as WideSheet;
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

/** saved_chats_days 0 turns saving off and deletes the saved chats. */
export async function setPreferences(body: { language?: Lang; popup?: boolean; saved_chats_days?: 0 | 30 | 90 | 365; remember_facts?: boolean }): Promise<MiraStatus> {
  const res = await miraFetch("/mira/preferences", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return (await res.json()) as MiraStatus;
}

export async function postVoice(
  sound: Blob,
  signal?: AbortSignal,
): Promise<{ text: string; language: Lang; chips: Chip[] }> {
  const form = new FormData();
  form.append("sound", sound, "voice.webm");
  const res = await miraFetch("/mira/voice", {
    method: "POST",
    body: form,
    signal,
  });
  return (await res.json()) as { text: string; language: Lang; chips: Chip[] };
}

export async function speakTurn(turnId: string, signal?: AbortSignal): Promise<Blob> {
  const res = await miraFetch("/mira/speak", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ turn_id: turnId }),
    signal,
  });
  return res.blob();
}

export interface Thread {
  id: string;
  title: string;
  last_turn_at: string;
}

export interface Memory {
  id: string;
  kind: string;
  text: string;
  source: string;
  confirmed_at: string;
}

export interface Watch {
  id: string;
  label: string;
  condition: string;
  active: boolean;
  last_fired_at: string | null;
}

export async function getConsentTexts(signal?: AbortSignal): Promise<ConsentText[]> {
  const res = await miraFetch("/mira/consent-texts", { signal });
  return (await res.json()) as ConsentText[];
}

export async function putConsent(
  key: ConsentKey,
  given: boolean,
  version?: string,
  signal?: AbortSignal,
): Promise<MiraStatus> {
  const res = await miraFetch("/mira/consent", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ key, given, ...(version ? { version } : {}) }),
    signal,
  });
  return (await res.json()) as MiraStatus;
}

export async function listThreads(signal?: AbortSignal): Promise<Thread[]> {
  const res = await miraFetch("/mira/threads", { signal });
  return (await res.json()) as Thread[];
}

export async function deleteThread(id: string, signal?: AbortSignal): Promise<void> {
  await miraFetch(`/mira/threads/${encodeURIComponent(id)}`, {
    method: "DELETE",
    signal,
  });
}

export async function deleteAllThreads(signal?: AbortSignal): Promise<void> {
  await miraFetch("/mira/threads", {
    method: "DELETE",
    signal,
  });
}

export async function listMemories(signal?: AbortSignal): Promise<Memory[]> {
  const res = await miraFetch("/mira/memories", { signal });
  return (await res.json()) as Memory[];
}

export async function createMemory(
  body: { kind: string; text: string },
  signal?: AbortSignal,
): Promise<Memory> {
  const res = await miraFetch("/mira/memories", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as Memory;
}

export async function deleteMemory(id: string, signal?: AbortSignal): Promise<void> {
  await miraFetch(`/mira/memories/${encodeURIComponent(id)}`, {
    method: "DELETE",
    signal,
  });
}

export async function listWatches(signal?: AbortSignal): Promise<Watch[]> {
  const res = await miraFetch("/mira/watches", { signal });
  return (await res.json()) as Watch[];
}

export async function patchWatch(
  id: string,
  body: { active?: boolean; label?: string; condition?: string },
  signal?: AbortSignal,
): Promise<Watch> {
  const res = await miraFetch(`/mira/watches/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as Watch;
}

export async function deleteWatch(id: string, signal?: AbortSignal): Promise<void> {
  await miraFetch(`/mira/watches/${encodeURIComponent(id)}`, {
    method: "DELETE",
    signal,
  });
}
