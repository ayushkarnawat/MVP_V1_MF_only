import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "../apiClient";
import { getToken } from "../../features/auth/session";
import type { RenamedReport, ReportFile, ReportJob, ReportKind } from "./reportsTypes";

async function request(path: string, method = "GET", body?: unknown): Promise<Response> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (body !== undefined) headers.set("Content-Type", "application/json");
  const response = await cachedFetch(`${API_BASE_URL}${path}`, {
    method, headers, cache: "no-store", ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  return response;
}

export async function createReport(kind: ReportKind, params: Record<string, unknown>): Promise<ReportJob> {
  return (await request("/reports", "POST", { kind, params })).json();
}
export async function createWhatIfReport(requestBody: unknown, title: string): Promise<ReportJob> {
  return (await request("/what-if/report", "POST", { request: requestBody, title })).json();
}
export async function getReportJob(jobId: string): Promise<ReportJob> {
  return (await request(`/reports/jobs/${encodeURIComponent(jobId)}`)).json();
}
export async function cancelReportJob(jobId: string): Promise<void> {
  await request(`/reports/jobs/${encodeURIComponent(jobId)}`, "DELETE");
}
export async function renameReport(documentId: string, title: string): Promise<RenamedReport> {
  return (await request(`/reports/${encodeURIComponent(documentId)}`, "PATCH", { title })).json();
}
export async function createReportAgain(documentId: string): Promise<ReportJob> {
  return (await request(`/reports/${encodeURIComponent(documentId)}/again`, "POST")).json();
}
export async function downloadReportFile(jobId: string): Promise<ReportFile> {
  const response = await request(`/reports/jobs/${encodeURIComponent(jobId)}/file`);
  const disposition = response.headers.get("Content-Disposition") ?? "";
  let name = disposition.match(/filename="([^"]+)"/i)?.[1] ?? disposition.match(/filename=([^;\s]+)/i)?.[1];
  const encoded = disposition.match(/filename\*=UTF-8''([^;\s]+)/i)?.[1];
  if (encoded) { try { name = decodeURIComponent(encoded); } catch { /* Keep the ordinary filename. */ } }
  const fileName = name?.split(/[\\/]/).pop()?.replace(/[\r\n]/g, "").split("\0").join("").trim() || "Unifolio-portfolio-report.pdf";
  return { blob: await response.blob(), fileName };
}
