import { adminFetch } from "../../lib/adminApi";

export interface MiraAdminSwitch {
  key: string;
  label: string;
  on: boolean;
}

export interface MiraAdminTile {
  label: string;
  value: string | number;
}

export interface MiraAdminTopic {
  label: string;
  count: number | string;
  helpful: number | null;
  note: string;
}

export interface MiraAdminNeed {
  title: string;
  detail: string;
  href: string;
}

export interface MiraAdminHealth {
  label: string;
  value: string;
  ok: boolean;
}

export interface MiraAdminLimits {
  questions_a_day: number;
  characters: number;
}

export interface MiraAdminTester {
  id: string;
  label: string;
  on: boolean;
}

export interface MiraAdminOverview {
  switches: MiraAdminSwitch[];
  tiles: MiraAdminTile[];
  topics: MiraAdminTopic[];
  needs: MiraAdminNeed[];
  health: MiraAdminHealth[];
  limits: MiraAdminLimits;
  testers: MiraAdminTester[];
}

export interface MiraSuggestionMonth {
  month: string;
  shown: number;
  makes_sense: number;
  does_not: number;
  ahead: number;
  behind: number;
  waiting: number;
}

export function fetchMiraAdmin(signal?: AbortSignal, q?: string): Promise<MiraAdminOverview> {
  const query = q ? `?q=${encodeURIComponent(q)}` : "";
  return adminFetch<MiraAdminOverview>(`/mira${query}`, signal ? { signal } : undefined);
}

export function fetchMiraSuggestions(signal?: AbortSignal): Promise<MiraSuggestionMonth[]> {
  return adminFetch<MiraSuggestionMonth[]>("/mira/suggestions", signal ? { signal } : undefined);
}

export function putMiraSwitch(key: string, on: boolean, reason?: string): Promise<MiraAdminOverview> {
  return adminFetch<MiraAdminOverview>("/mira/switch", {
    method: "PUT",
    body: JSON.stringify({ key, on, ...(reason ? { reason } : {}) }),
  });
}

export function putMiraLimits(limits: MiraAdminLimits): Promise<MiraAdminOverview> {
  return adminFetch<MiraAdminOverview>("/mira/limits", {
    method: "PUT",
    body: JSON.stringify(limits),
  });
}

export function putMiraTesters(account_ids: string[]): Promise<MiraAdminOverview> {
  return adminFetch<MiraAdminOverview>("/mira/testers", {
    method: "PUT",
    body: JSON.stringify({ account_ids }),
  });
}
