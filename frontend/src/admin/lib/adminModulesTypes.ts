import type { TodayTile } from "./adminTypes";

// Wire values stay strings for money, units, NAV and decimal rates.
export type DecimalString = string;
export type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue };
export type JsonObject = { [key: string]: JsonValue };
export interface CursorPage<T> { rows: T[]; next: string | null }
export type ModuleTile = TodayTile;

// AD2-2 to AD2-9 services are absent in this lane. Opaque records below need
// the owning backend's response schemas before they can become strict mirrors.

// Stored results (AD2-2).
export interface RebuildStarted { execution_id: number; dispatched: boolean }
export interface RebuildBody { scope: "all" | "family"; account_id: string | null; reason: string }
export type StuckClaim = JsonObject;
export type ResultsPage = JsonObject;

// Imports and source checks (AD2-3).
export type QualityTiles = JsonObject;
export interface SideText { label: string | null; text: string }
export type DifferenceAction = "add" | "link" | "discard" | "seen";
export interface QueueRow {
  id: string; kind: string; account_label: string; folio_label: string; what: string;
  side_a: SideText; side_b: SideText; action: string;
}
export interface ResolveBody { action: DifferenceAction; link_to?: string | null; reason: string }
export type SourceCheckRow = JsonObject;

// Pipelines (AD2-4). The registered intake owns the payloads within these records.
export type DueListRow = JsonObject;
export type IntakeFile = JsonObject;
export type IntakeDryRun = JsonObject;

// Rules, settings, tax adapter and flags (AD2-5).
export type SettingValue = JsonValue;
export type ExitLoadValue = { pct: DecimalString; days: number } | { none: true };
export type SettingRow = JsonObject;
export interface HistoryRow {
  value: SettingValue; from_: string | null; by: string; reason: string;
  state: "now" | "scheduled" | "past" | "seed";
}
export interface ScheduleSettingBody { value: SettingValue; effective_from: string; reason: string }
export interface FlagCell { on: boolean; editable: boolean }
export interface FlagRow {
  key: string; label: string; note: string;
  cells: { local: FlagCell; staging: FlagCell; production: FlagCell }; last_change: string;
}
export interface FlagChangeBody { on: boolean; reason: string; second_owner_code?: string }
export type TaxVersion = JsonObject;
export type TaxDiff = JsonObject;
export type TaxCaseSuite = JsonObject;
export interface MfcPage {
  used: number; limit: number; pct: DecimalString;
  by_day: JsonValue; by_member: JsonValue; policy: JsonValue;
}

// Reference adapters (AD2-6); tax values come from P2-a.
export type ReferenceTab = "escalation" | "exit_loads" | "tax_class_overrides" | "sebi_registers" | "arn_cache";
export type ReferenceRow = JsonObject;

// Users, search and break-glass (AD2-7). Account views carry no portfolio values.
export interface UserHit { account_id: string; email_masked: string | null; phone_last4: string; id_short: string }
export type MemberRoute = "CAS" | "MF Central" | "CAS and MF Central" | "None yet";
export type AccountMember = JsonObject;
export interface AdminNote { account_id: string; note: string; by_admin_id: string; at: string }
export type AccountView = JsonObject;
export interface BreakglassRequestBody { ticket: string; reason: string; minutes: 30 | 120 }
export interface Grant { expires_at: string }
export type BreakglassRequest = string;
export type BreakglassPortfolio = JsonObject;
export type SearchResults = UserHit[];

// Privacy (AD2-8). The export endpoint streams a ZIP, never a JSON file body.
export type PrivacyKind = "access" | "correction" | "erasure" | "consent_withdrawal" | "grievance";
export type PrivacyStatus = "open" | "export_ready" | "in_grace" | "done" | "rejected";
export interface PrivacyRequest {
  id: string; account_id: string; account_label: string; kind: PrivacyKind; detail: string;
  received_at: string; due_at: string; status: PrivacyStatus; closed_at: string | null; record: JsonObject;
  download_approved?: boolean; download_status?: string | null; logged_by?: string | null; approved_by?: string | null;
}
export interface LogPrivacyBody {
  account_id: string; kind: PrivacyKind; detail: string; received_at: string; reason: string;
}
export interface EraseBody { confirm: string; reason: string }
export type ConsentTrailRow = JsonObject;

// Email, versioned content and public banner (AD2-9).
export type EmailTiles = JsonObject & { bounced_pct: DecimalString };
export interface EmailLogRow { at: string; to_masked: string; email_label: string; came_back: string }
export type ContentKind = "consent" | "tutorial" | "email_template" | "registrar_steps" | "mira_explainer";
export type ContentStatus = "draft" | "approved" | "published" | "retired";
export interface ContentVersion {
  id: string; kind: ContentKind; key: string; version: number; body: JsonValue;
  status: ContentStatus; needs_legal_ok: boolean; effective_from: string | null;
  created_by: string; approved_by: string | null; published_at: string | null;
}
export interface SiteBanner { text: string; tone: "info" | "warn" }
export type SiteBannerResponse = SiteBanner | null;
export interface BannerRecord extends SiteBanner {
  id: string; starts_at: string; ends_at: string; created_by: string; ended_at: string | null;
}
export interface SetBannerBody extends SiteBanner { starts_at: string; ends_at: string; reason: string }

// System (AD2-2): secret names and presence only.
export interface SystemSnapshot {
  backup: JsonObject & { alert: boolean };
  disk: JsonValue; memory: JsonValue; version: JsonValue;
  secrets: { set_count: number; total: number; missing: string[] };
  cron: JsonValue;
}
