// Transport contracts from api/vault.py and services/vault/{schemas,requests,passwords}.py.
export interface VaultDocumentOut {
  id: string; kind: string; report_kind: string | null; title: string;
  folio_masked: string | null; member_id: string | null; issuer: string | null;
  period_label: string | null; how_it_came: string; added_on: string; status: string;
}
export interface UploadReadingOut {
  doc_class: string; locked: boolean; member_id: string | null; via: string;
  folio_id: string | null; folio_masked: string | null; scheme_name: string | null;
  period_label: string | null; issuer: string | null;
}
export interface VaultUploadIn {
  file: File; kind: string; member_id: string; title: string; folio_id?: string | null;
  period_from?: string | null; period_to?: string | null; password?: string; remember?: boolean;
}
export interface VaultBucketOut { bytes: number; files: number }
export interface VaultStorageOut {
  used_bytes: number; limit_bytes: number; pct: string;
  statements: VaultBucketOut; uploads: VaultBucketOut; reports: VaultBucketOut;
  large_photos: VaultBucketOut; old_reports: VaultBucketOut; sold_funds: VaultBucketOut;
}
export interface VaultFolioOut {
  folio_id: string; member_id: string; folio_masked: string; scheme_name: string;
  status: "have" | "requested" | "missing"; documents: number;
  registrar: string | null; latest_soa: string | null; latest_document_id: string | null;
}
export interface VaultByFolioOut { rows: VaultFolioOut[]; counts: Record<string, number> }
export interface VaultRequestPlanOut {
  member_id: string; groups: {
    registrar: string | null; label: string; url: string | null; limitation: string | null;
    folios: { folio_id: string; folio_number: string; folio_masked: string; scheme_name: string; preselected: boolean }[];
  }[];
}
export interface VaultRequestOut {
  id: string; member_id: string; registrar: "cams" | "kfintech"; folio_ids: string[];
  period_from: string | null; period_to: string | null; status: string;
  requested_at: string; closed_at: string | null;
}
export interface VaultInboxItemOut {
  id: string; received_at: string; sender_domain: string; sender_masked: string; subject: string;
  attachment_name: string | null; outcome: string; document_id: string | null;
  held_until: string | null; dismissed_at: string | null;
}
export interface VaultInboxOut {
  id: string; address: string; accepting: boolean; notify_attention: boolean;
  gmail_code: string | null; items: VaultInboxItemOut[];
}
export interface VaultInboxWhyOut { outcome: string; reasons: string[] }
export interface VaultPasswordOut {
  id: string; member_id: string; registrar: string; sender_domain: string;
  created_at: string; last_used_at: string | null;
}
