import type { BandDropCardOut, WeakFundCardOut, WorthResponse } from "./types";

export interface WorthScoreCardsProps {
  status: "loading" | "data" | "error";
  data: WorthResponse | null;
}

/**
 * SF-2 extends sections/WorthALook, not a second list component.
 * Existing card frame: data-testid="worth-card-<kind>" (weak_fund/band_drop).
 * h3: weakHeadline(name) / bandDropHeadline(name), owner-approved 9 Dec 2026.
 * Weak body: payload reason_line in data-testid="worth-card-reason".
 * Drop body: payload drop_line in data-testid="worth-card-drop-line";
 * previous_band/current band in worth-card-band-from / worth-card-band-to.
 * Fund AppLink: worth-card-open-fund, existing "Open fund" wording, href from
 * paths.mutualFunds.fund(card.scheme_id). Retain null-name fallback "This fund".
 * Chip: scoreChip reads evidence.band, never computes it from a score;
 * pair its text with Explore ScoreChip({score: evidence.score, visible:true}).
 * Only new words: the TODO-marked headlines and "Band change" chip;
 * other text comes from payload, existing "Open fund", Performance, Score:.
 * Preserve API order and maximum three cards. Do not reorder by score/kind;
 * unavailable / nothing_flagged produce no cards (existing empty text stays).
 * Existing non-score cards/states unchanged; use host tokens in both themes.
 */
export type WorthScoreCard = WeakFundCardOut | BandDropCardOut;
