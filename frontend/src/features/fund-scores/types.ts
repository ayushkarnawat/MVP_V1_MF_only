export interface FundScoreRow {
  scheme_id: string;
  fund_name: string;
  member: string;
  state: "ready" | "held" | "provisional" | "data_incomplete" | "small_peer_group" | "not_scored";
  band: string | null;
  score: string | null;
  rank: number | null;
  peer_count: number | null;
  change: string | null;
  flags: string[];
  text_key: string | null;
  idcw_growth_twin: boolean;
  not_ranked_reason?: "provisional" | "small_group" | "data_gap" | string | null;
}

export interface FundScoresCounts { scored: number; total: number; not_scored: number }
export interface FundScoresPayload { status: "ready"; counts: FundScoresCounts; rows: FundScoreRow[] }
export interface FundScoresUnavailable { status: "unavailable"; reason: "score_off" }
