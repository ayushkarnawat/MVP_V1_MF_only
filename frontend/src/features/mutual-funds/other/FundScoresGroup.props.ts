import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";

export interface FundScoresGroupProps {
  data: FundScoresPayload | FundScoresUnavailable;
  onOpenFund: (schemeId: string) => void;
}

/**
 * SF-3: named region "Fund scores", heading, semantic table with column headers
 * Fund / Member / Band / Score / Rank / Change / Flags. No total or portfolio score.
 * Sort descending by score, null scores last, ties by fund_name then scheme_id
 * (the backend ordering); never mutate data. Each row calls
 * onOpenFund(scheme_id) and has a keyboard-accessible fund-name button.
 * Test IDs: fund-scores-group, fund-scores-count, fund-scores-table;
 * fund-scores-{row,name,member,band,score,rank,change,flags,growth}-<scheme_id>.
 * Band cell is a small coloured pill holding the band word (data-testid="score-band-pill"), as in the mockup; NOT Explore's numeric ring;
 * unscored: reason in Band, dashes in Score/Rank/Change, no pill.
 * Hidden payload renders nothing. IDCW note and reasons use exploreScoreCardCopy.
 * Long names truncate with title=full name and min-width:0; desktop only (>=768px).
 * Tokens: --ui-surface, --ui-text, --ui-text-muted, --ui-border, --ui-row-hover,
 * --ui-focus, --pos-text, --neg-text, --warn-text, --warn-bg; --space-*,
 * --radius-*, --type-*, --font-display and --font-body. Both themes; visible
 * keyboard focus; prefers-reduced-motion. No literal colour or measurements.
 */
