import type { FundScoresGroupProps } from "@/features/mutual-funds/other/FundScoresGroup.props";

export type MobileFundScoresProps = FundScoresGroupProps;

/**
 * SF-4: named region and heading from fundScoresCopy.mobileHeading; semantic list.
 * Same immutable sort, shared logic, band pill (data-testid="score-band-pill", the word only, as in the mockup) and onOpenFund callback as
 * SF-3. Each list item has a fund-name button with visible keyboard focus.
 * Test IDs: mobile-fund-scores, mobile-fund-scores-count, mobile-fund-scores-list;
 * mobile-fund-scores-{row,name,band,score,rank,growth}-<scheme_id>.
 * mobileRankText reads "Rank {rank} of {peer_count}"; missing rank is a dash.
 * Unscored: approved reason, no chip; unavailable: no DOM.
 * Names truncate with title=full name; min-width:0, no overflow at 375px.
 * SF-3 tokens and accessibility rules apply, including dark and reduced motion.
 * No portfolio number or total. IDCW uses exploreScoreCardCopy.growthTwin.
 */
