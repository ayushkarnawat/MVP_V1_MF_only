export type VaultKind = "soa" | "gains" | "confirmation" | "form" | "kyc_ack" | "nomination_ack" | "other" | "report";
export type VaultView = "all" | "by-folio" | "uploaded" | "created";
export type VaultRegistrar = "CAMS" | "KFintech";
export interface VaultFilters { member: string; type: string; fund: string; year: string; q: string }
export interface VaultDocument {
  id: string; kind: VaultKind; title: string; folio_masked: string | null; member_id: string | null;
  member_label: string; issuer: string; period_label: string; how_it_came: "Forwarded" | "Upload" | "Request" | "Created";
  added_on: string; report_kind: "tax" | "journal" | "what_if" | "mira_receipt" | null; status: "filed" | "needs_password" | "needs_owner";
}
export interface VaultFolio {
  latest_document_id?: string | null;
  id: string; member_id: string; fund: string; folio_masked: string; registrar: string; member_label?: string;
  latest_soa: string | null; status: "have" | "requested" | "missing"; status_label: string;
}
export interface VaultBucket { id: "statements" | "uploads" | "reports"; bytes: number; files: number; label: string }
export interface VaultStorage {
  used_bytes: number; limit_bytes: number; pct: number; label: string; buckets: VaultBucket[];
  free_tiles: { id: string; title: string; detail: string }[];
}
export interface VaultActivity {
  id: string; when: string; sender: string; detail: string;
  outcome: "filed" | "needs_password" | "needs_owner" | "cas_not_kept" | "rejected" | "storage_full" | "gmail_code";
  label: string;
}
export interface VaultRequest {
  id: string; state: "waiting" | "overdue" | "arrived"; registrar: VaultRegistrar; count: number; ago: string;
  title: string; detail: string;
}
export interface VaultSetup {
  done: boolean; steps: { title: string; detail: string; state: "done" | "current" | "todo" }[];
}
export interface VaultCas { id: string; registrar: string; member: string; detail: string }
export interface VaultPageData {
  state: "ready" | "loading" | "error" | "empty"; view: VaultView; as_of: string; family: string;
  members: { id: string; name: string }[]; forwarding_enabled: boolean; first_visit: boolean; cas_help: boolean;
  documents: VaultDocument[]; folios: VaultFolio[]; counts: { have: number; requested: number; missing: number };
  filters: VaultFilters; activity: VaultActivity[]; setup: VaultSetup | null; storage: VaultStorage | null;
  request: VaultRequest | null; cas: VaultCas | null;
}
// Screen data is adapted from the server contracts in vaultApiTypes.ts.
export interface VaultPageProps {
  data: VaultPageData;
  onStorageReview?: (id?: string) => void;
  onViewChange?: (view: VaultView) => void; onRequestFolio?: (id: string) => void;
  onViewDocument?: (id: string) => void; onDownload?: (id: string) => void; onMove?: (id: string) => void;
  onForwarding?: () => void; onWays?: () => void;
  onActivity?: (id: string) => void; onImport?: () => void; onCasImport?: () => void;
  onRequestDetails?: () => void; onDelete?: (ids: string[]) => void;
  onRequest?: () => void; onWatchTutorial?: () => void;
  renderReportActions?: (document: VaultDocument) => import("react").ReactNode;
  forwardingAccepting?: boolean; forwardingAddress?: string | null;
  onUpload?: () => void; onGetStatements?: () => void; onRetry?: () => void;
}
export interface SourceCardsProps { data: VaultPageData; accepting?: boolean; forwardingAddress?: string | null; onForwarding?: () => void; onRequests?: () => void }
export interface DocumentsTableProps { documents: VaultDocument[]; filters: VaultFilters; onFiltersChange: (filters: VaultFilters) => void; onView?: (id: string) => void; onDownload?: (id: string) => void; onMove?: (id: string) => void; onDelete?: (ids: string[]) => void; renderReportActions?: (document: VaultDocument) => import("react").ReactNode }
export interface ByFolioTableProps { folios: VaultFolio[]; counts: VaultPageData["counts"]; onRequest: (folioId: string) => void; onDownload?: (documentId: string) => void; onMove?: (documentId: string) => void; onDelete?: (ids: string[]) => void }
export interface SetupCardProps { setup: VaultSetup | null; onStep?: (index: number) => void }
export interface StorageCardProps { storage: VaultStorage; onReview?: (id?: string) => void }
export interface ActivityCardProps { items: VaultActivity[]; onAction?: (id: string) => void }
export interface RequestStatusBannerProps {
  onCasImport?: () => void; onRequestDetails?: () => void;
  request?: VaultRequest; cas?: VaultCas; getHeldFile?: (id: string) => Promise<File>;
  setPendingImportFile?: (file: File) => void; navigateToImport?: () => void;
}

export type VaultUploadError = "wrong_password" | "too_large" | "storage_full" | "duplicate" | "upload_failed";
export interface VaultUploadFile {
  id: string; name: string; result: "read" | "locked" | "unreadable" | "cas";
  kind: VaultKind; member_id: string | null; folio_id: string | null; fund: string; period: string; issuer: string;
}
export interface VaultUploadData {
  files: VaultUploadFile[]; consent_required: boolean; error: VaultUploadError | null;
  filed: string[]; gaps: { folio_id: string; label: string }[];
}
export interface VaultUploadSubmission { file: File; kind: VaultKind; member_id: string; folio_id: string | null; title: string; period_from: string | null; period_to: string | null; password?: string; remember: boolean }
export interface VaultChoiceData {
  forwarding_enabled: boolean; folio: { id: string; fund: string; last4: string; member: string; registrar: VaultRegistrar } | null;
}
export interface VaultRequestGroup { registrar: string; slug?: string | null; url?: string | null; limitation?: string | null; folios: { id: string; number: string; label: string; selected: boolean }[] }
export interface VaultRequestPlan {
  member_id: string; member_name: string; period_from: string | null; period_to: string | null;
  forwarding_enabled: boolean; groups: VaultRequestGroup[]; error: "request_failed" | null;
}
export interface VaultRequestSubmission { member_id: string; registrar: "cams" | "kfintech"; folio_ids: string[]; period_from: string | null; period_to: string | null }
export interface GetStatementsDialogProps { onClose?: () => void; data: VaultChoiceData; onChoose: (route: "R1" | "R2" | "R3", folioId?: string) => void }
export interface UploadDrawerProps {
  onClose?: () => void; consentContent?: string;
  data: VaultUploadData; members: { id: string; name: string }[];
  onRead: (file: File, password?: string) => Promise<VaultUploadFile>; onSave: (documents: VaultUploadSubmission[]) => Promise<void>;
  onConsent: (type: "vault_storing") => Promise<void>; onRequestMissing: (folioIds: string[]) => void;
  setPendingImportFile: (file: File) => void; navigateToImport: () => void;
}
export interface RequestPlanDrawerProps { onClose?: () => void; onWatchTutorial?: () => void;
  data: VaultRequestPlan; members?: { id: string; name: string }[]; onMemberChange?: (memberId: string) => void;
  copyText: (text: string) => Promise<void>; openRegistrar: (registrar: "cams" | "kfintech") => void;
  createRequest: (request: VaultRequestSubmission) => Promise<void>; onMakeAutomatic: () => void;
}
export interface MakeAutomaticDialogProps { forwarding_enabled: boolean; onSetUp: () => void; onClose: () => void }
export interface VaultOwnerData {
  moving?: boolean;
  document_id: string; filename: string; members: { id: string; name: string }[];
  folio_last4: string;
  suggested_name: string | null; selected_member_id: string | null;
}
export interface WhoseIsThisDialogProps { onClose?: () => void; onError?: () => void;
  data: VaultOwnerData;
  // Adapters: POST /household-members, then POST /vault/documents/{id}/assign.
  createMember: (member: { name: string; relationship: string }) => Promise<{ id: string }>;
  assign: (documentId: string, memberId: string) => Promise<void>; onDelete: (documentId: string) => Promise<void>;
}

export interface VaultViewerData {
  document: VaultDocument; member: string; period: string; date: string; filename: string;
  mime: "application/pdf" | "image/jpeg" | "image/png"; page: number; pages: number; size_label: string;
}
export interface DocumentViewerProps {
  data: VaultViewerData; open: boolean; getFile: (id: string) => Promise<Blob>;
  onDownload: (id: string) => void; onMove: (id: string) => void; onDelete: (id: string) => void; onClose: () => void;
}
export interface VaultDeleteData { documents: { id: string; label: string; registrar: string }[] }
export interface DeleteDialogProps { data: VaultDeleteData; onDelete: (ids: string[]) => Promise<void>; onClose: () => void }
export interface VaultPasswordData { generic?: boolean; id: string; member: string; registrar: string; fund: string; folio_last4: string; arrived_time: string }
export interface PasswordDialogProps {
  data: VaultPasswordData; error?: "wrong_password";
  onUnlock: (id: string, values: { password: string; remember: boolean }) => Promise<void>; onSkip: () => void;
}
export interface VaultRejectedData { date: string; sender: string; subject: string; attachment: string; checks: boolean[] }
export interface RejectedWhyDialogProps { data: VaultRejectedData; onClose: () => void }
export interface VaultWaysData { forwarding_enabled: boolean; open_requests: number; registrar: VaultRegistrar }
export interface HowStatementsReachYouProps { onClose?: () => void; data: VaultWaysData; onRequest: () => void; onManageForwarding: () => void }
export interface VaultOverdueData { email_detail?: string; forwarding_hint?: string; closes_in_days?: number; registrar: VaultRegistrar; ago: string; folios: string; forwarding_enabled: boolean }
export interface OverdueChecklistProps { data: VaultOverdueData; onCancel: () => void; onUpload: () => void; onRequestAgain: () => void }

// Card D contracts. Setup polls only while open; callers must supply tutorial metadata.
export interface VaultInbox {
  address: string; accepting: boolean; notify_attention: boolean; gmail_code: string | null; last_received: string | null;
}
export type ForwardingProvider = "gmail" | "outlook" | "other";
export interface VaultForwardingData { inbox: VaultInbox; step: 1 | 2 | 3 | 4; provider: ForwardingProvider }
export interface ForwardingSetupDrawerProps {
  data: VaultForwardingData; open: boolean; getInbox: () => Promise<VaultInbox>;
  onClose: () => void; onGetStatements: () => void; onWatchTutorial: () => void;
}
export interface ForwardingSettingsDrawerProps {
  data: VaultInbox; onUpdate: (patch: Partial<Pick<VaultInbox, "accepting" | "notify_attention">>) => Promise<VaultInbox>;
  onRotate: () => Promise<VaultInbox>; onClose: () => void;
}
export interface VaultTutorialChapter { id: string; label: string; seconds: number; text: string }
export interface VaultWrittenInstructionsData {
  registrar: "KFintech"; title: string; steps: readonly string[]; request_url: string; request_label: string;
}
export interface VaultTutorialData {
  kind: "cams-soa" | "gmail-forwarding"; title: string; video: string; poster: string;
  duration: number; current_time: number; chapters: VaultTutorialChapter[]; request_url: string | null; request_label: string | null;
  forwarding_enabled: boolean; ended: boolean;
}
export interface VaultTutorialDialogProps { data: VaultTutorialData; reducedMotion?: boolean; onClose: () => void }
