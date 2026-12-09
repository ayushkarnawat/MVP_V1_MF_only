export interface FundScoreSectionProps {
  schemeId: string;
}

/**
 * SF-1: StatBand mounts this in portfolio mode only, in the V1 card's place.
 * Its schemeId is summary.scheme.id (SummaryResponse), not a route lookup.
 * Use useFundSection<FundScore>((signal) => getFundScore(schemeId, signal),
 * [schemeId]); both imports already exist in individual-fund/useFundSection
 * and explore/api. Render nothing unless ready, including unavailable/error.
 * Root data-testid="fund-score-section" contains Explore ScoreCard({schemeId})
 * unchanged, followed by RiskDiagnostics({displayOnly: data.display_only}).
 * One extra GET for diagnostics is accepted: Explore ScoreCard fetches itself.
 * Reset on schemeId changes; forward AbortSignal; never show stale diagnostics.
 * No V1 ring, new copy, spinner or portfolio score. Keep host geometry/tokens.
 */
