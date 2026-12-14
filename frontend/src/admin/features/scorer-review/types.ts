export interface HeldRow {
  scheme_id: string;
  fund_name: string;
  plan: "Direct" | "Regular";
  old_score: string | null;
  old_band: string | null;
  new_score: string;
  new_band: string;
  move: string;
  held_reason: string;
  why: string;
}

export interface HeldPayload {
  as_of: string | null;
  rows: HeldRow[];
}

export interface ChangedResponse {
  changed: number;
}

export type ReviewAction = "publish" | "keep";

export interface ReviewBody {
  as_of: string | null;
  scheme_ids: string[];
  reason: string;
}
