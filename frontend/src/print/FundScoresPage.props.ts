import type { FundScoresGroupProps } from "@/features/mutual-funds/other/FundScoresGroup.props";

export interface FundScoresPageProps {
  data: FundScoresGroupProps["data"] | null | undefined;
}

/**
 * SF-5: named region "Fund scores", heading, count and SF-3 semantic table.
 * Test IDs: print-fund-scores, print-fund-scores-count, print-fund-scores-table;
 * print-fund-scores-{row,name,member,band,score,rank,change,flags,growth}-<scheme_id>.
 * Null, undefined and unavailable render nothing. Same immutable order, decimal
 * strings, dashes, flags, approved reasons and IDCW note as SF-3; no totals.
 * Band is the same flat pill (data-testid="score-band-pill"), print palette, no animation.
 * Tokens: --print-ink, --print-ink-2, --print-ink-3, --print-green-ink,
 * --print-hairline, --print-chip-bg, --print-white. No literal colours.
 * Table thead repeats (table-header-group); tr break-inside:avoid. No buttons.
 * Contents registration contract: optional fund_scores with this data type adds
 * exactly one final entry titled Fund scores when ready, after Notes. Hidden,
 * null or omitted payload leaves existing entries identical. Pages stay intact.
 */
