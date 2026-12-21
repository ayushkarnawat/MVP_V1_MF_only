import { adminFetch } from "../../lib/adminApi";
import type { JobsResponse, RunRow } from "../../lib/adminTypes";

export type JobParameter =
  | { kind: "int"; label: string; min: number; max: number; default: number }
  | { kind: "bool"; label: string; default: boolean }
  | { kind: "choice"; label: string; choices: readonly { value: string; label: string }[]; default: string };
export interface RunNowBody { params: Record<string, string | number | boolean>; dryRun: boolean; reason: string }
export class RunConflictError extends Error {}

export function fetchJobs(): Promise<JobsResponse> { return adminFetch<JobsResponse>("/jobs"); }
export function fetchRuns(name: string, before?: number): Promise<{ rows: RunRow[]; next: number | null }> {
  const query = before === undefined ? "" : `?before=${encodeURIComponent(String(before))}`;
  return adminFetch(`/jobs/${encodeURIComponent(name)}/runs${query}`);
}
export async function runNow(name: string, body: RunNowBody): Promise<{ executionId: number }> {
  try {
    const result = await adminFetch<{ execution_id: number }>(`/jobs/${encodeURIComponent(name)}/run`, {
      method: "POST", body: JSON.stringify({ params: body.params, dry_run: body.dryRun, reason: body.reason }),
    });
    return { executionId: result.execution_id };
  } catch (error) {
    if (error instanceof Error && error.message === "Admin request failed (409)") throw new RunConflictError("Job already running");
    throw error;
  }
}
