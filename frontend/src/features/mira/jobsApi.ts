import { miraFetch } from "./miraApi";
import type { Job } from "./types";

export interface CreateJobInput {
  files?: File[];
  text?: string;
  rows?: unknown[];
  kind?: Job["kind"];
}

export interface PatchJobInput {
  fields?: Record<string, string | null>;
  password?: string;
  person?: string;
  paper_id?: string;
}

export async function createJob(input: CreateJobInput, signal?: AbortSignal): Promise<Job> {
  const form = new FormData();
  for (const file of input.files ?? []) {
    form.append("files[]", file);
  }
  if (input.text !== undefined) form.append("text", input.text);
  if (input.rows !== undefined) form.append("rows", JSON.stringify(input.rows));
  if (input.kind !== undefined) form.append("kind", input.kind);

  const res = await miraFetch("/mira/jobs", {
    method: "POST",
    body: form,
    signal,
  });
  return (await res.json()) as Job;
}

export async function listJobs(signal?: AbortSignal): Promise<Job[]> {
  const res = await miraFetch("/mira/jobs", { signal });
  return (await res.json()) as Job[];
}

export async function getJob(id: string, signal?: AbortSignal): Promise<Job> {
  const res = await miraFetch(`/mira/jobs/${encodeURIComponent(id)}`, { signal });
  return (await res.json()) as Job;
}

export async function patchJob(id: string, body: PatchJobInput, signal?: AbortSignal): Promise<Job> {
  const res = await miraFetch(`/mira/jobs/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as Job;
}

export async function confirmJob(id: string, signal?: AbortSignal): Promise<Job> {
  const res = await miraFetch(`/mira/jobs/${encodeURIComponent(id)}/confirm`, {
    method: "POST",
    signal,
  });
  return (await res.json()) as Job;
}

export async function undoJob(id: string, signal?: AbortSignal): Promise<Job> {
  const res = await miraFetch(`/mira/jobs/${encodeURIComponent(id)}/undo`, {
    method: "POST",
    signal,
  });
  return (await res.json()) as Job;
}

export async function cancelJob(id: string, signal?: AbortSignal): Promise<Job> {
  const res = await miraFetch(`/mira/jobs/${encodeURIComponent(id)}/cancel`, {
    method: "POST",
    signal,
  });
  return (await res.json()) as Job;
}
