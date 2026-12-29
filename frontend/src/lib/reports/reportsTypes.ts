export type ReportKind = "tax" | "journal" | "what_if" | "mira_receipt";
export type ReportStage = "choose" | "creating" | "saved" | "failed";

export interface ReportJob {
  job_id: string;
  status: "preparing" | "ready" | "failed" | "cancelled";
  kind?: ReportKind;
  parts_done?: number;
  parts_total?: number;
  part_name?: string | null;
  pages?: number | null;
  file_name?: string;
  chips?: string[];
  saved_document_id?: string | null;
  vault_full?: boolean;
  error_code?: string | null;
}

export interface ReportProgress {
  line: string;
  percent: number;
  partsDone: number;
  partsTotal: number;
  partName: string | null;
}

export interface SavedReport { fileName: string; chips: string[]; vaultFull: boolean }
export interface ReportFile { blob: Blob; fileName: string }
export interface RenamedReport { id: string; title: string }
