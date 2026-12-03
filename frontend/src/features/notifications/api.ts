import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "../../lib/apiClient";
import { getToken } from "../auth/session";
import type { KindPreference, NotificationItem, PreferencesResponse, ReminderSettingsResponse } from "./types";

async function request(path: string, method = "GET", body?: unknown): Promise<Response> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (body !== undefined) headers.set("Content-Type", "application/json");
  // Read mutations and focus refreshes must see the latest notification state.
  const response = await cachedFetch(`${API_BASE_URL}${path}`, {
    method, headers, cache: "no-store",
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  return response;
}

export async function listNotifications(p: { unread?: boolean; kind?: string; limit?: number }): Promise<NotificationItem[]> {
  const query = new URLSearchParams();
  if (p.unread !== undefined) query.set("unread", String(p.unread));
  if (p.kind !== undefined) query.set("kind", p.kind);
  if (p.limit !== undefined) query.set("limit", String(p.limit));
  const suffix = query.size ? `?${query}` : "";
  return (await request(`/notifications${suffix}`)).json();
}
export async function getUnreadCount(): Promise<{ count: number }> {
  return (await request("/notifications/unread-count")).json();
}
export async function markRead(id: string): Promise<void> {
  await request(`/notifications/${encodeURIComponent(id)}/read`, "POST");
}
export async function markAllRead(): Promise<void> {
  await request("/notifications/read-all", "POST");
}
export async function getPreferences(): Promise<PreferencesResponse> {
  return (await request("/notifications/preferences")).json();
}
export async function putPreferences(body: Partial<PreferencesResponse> & { kinds?: KindPreference[] }): Promise<PreferencesResponse> {
  return (await request("/notifications/preferences", "PUT", body)).json();
}
export async function getReminderSettings(): Promise<ReminderSettingsResponse> {
  return (await request("/reminders/settings")).json();
}
export async function putReminderMember(id: string, body: { on: boolean }): Promise<void> {
  await request(`/reminders/members/${encodeURIComponent(id)}`, "PUT", body);
}
