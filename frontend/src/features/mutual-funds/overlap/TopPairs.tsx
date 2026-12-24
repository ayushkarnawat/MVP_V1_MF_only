import { useState } from "react";
import { Link } from "react-router";
import { NoteThisButton } from "../../../components/journal/NoteThisButton";
import { SchemeLogo } from "../../../components/SchemeLogo";
import { formatPercent } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import { DIRECT_PLAN_NOTE, shortFundName } from "../../../print/shortFundName";
import { paths } from "../../../shell/nav/paths";
import type { AnalyticsCardProps } from "../allocation/allocationLogic";
import { SectionCard } from "../common/SectionCard";
import type { OverlapSummary } from "../types";
import {
  bandOf,
  buildOverlapInsights,
  inclusivePairs,
  PAIR_LIMIT,
  pairKeyOf,
} from "./overlapLogic";
import { filterOverlapPairs } from "./overlapSearch";

export interface TopPairsProps extends AnalyticsCardProps<OverlapSummary> {
  selectedKey: string | null;
  onSelect: (key: string) => void;
  anchor?: string;
  query?: string;
}

export function TopPairs({
  state,
  data,
  onRetry,
  selectedKey,
  onSelect,
  anchor,
  query,
}: TopPairsProps) {
  const [showAll, setShowAll] = useState(false);
  const printMode = usePrintMode();

  const allPairs = data ? inclusivePairs(data) : [];
  const pairs = query && !printMode ? filterOverlapPairs(allPairs, query) : allPairs;
  const displayed = showAll ? pairs : pairs.slice(0, PAIR_LIMIT);
  const insights = data ? buildOverlapInsights(data) : [];

  if (printMode) {
    const shownPairs = pairs.slice(0, 15);
    const shortened = shownPairs.some(pair => shortFundName(pair.fund_a.scheme_name) !== pair.fund_a.scheme_name || shortFundName(pair.fund_b.scheme_name) !== pair.fund_b.scheme_name);
    return <SectionCard title="3. Top Overlapping Fund Pairs" anchor={anchor} state={state}>
      {data && <div className="space-y-4">
        {pairs.length === 0 ? <p data-testid="pairs-empty" className="text-sm text-[var(--ui-text-muted)]">No pairs above this threshold.</p>
          : <>
            <table aria-label="Top overlapping fund pairs" className="w-full table-fixed text-left text-xs">
              <thead><tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
                <th scope="col" className="w-8 py-2 font-medium">#</th><th scope="col" className="py-2 font-medium">Fund 1</th><th scope="col" className="py-2 font-medium">Fund 2</th><th scope="col" className="py-2 font-medium">Overlap</th><th scope="col" className="py-2 font-medium">Shared Stocks</th>
              </tr></thead>
              <tbody>{shownPairs.map((pair, index) => <tr key={pairKeyOf(pair)} data-testid={`pair-row-${pairKeyOf(pair)}`} className="border-b border-[var(--ui-divider)]">
                <td className="py-2 align-top text-[var(--ui-text-muted)]">{index + 1}</td>
                <td className="py-2 align-top text-[var(--ui-text)]">{shortFundName(pair.fund_a.scheme_name)}</td><td className="py-2 align-top text-[var(--ui-text)]">{shortFundName(pair.fund_b.scheme_name)}</td>
                <td className="py-2 align-top font-semibold text-[var(--ui-text)]">{formatPercent(pair.overlap_pct, { digits: 0 })}</td>
                <td className="py-2 align-top text-[var(--ui-text-muted)]">{pair.common_total}</td>
              </tr>)}</tbody>
            </table>
            {shortened && <p className="text-xs text-[var(--ui-text-muted)]">{DIRECT_PLAN_NOTE}</p>}
            {pairs.length > 15 && <p className="text-xs text-[var(--ui-text-muted)]">Showing 15 of {pairs.length} fund pairs.</p>}
            {insights.length > 0 && <aside data-testid="key-insights" aria-label="Key insights" className="rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-card)] p-4 space-y-2">
              <h4 className="text-xs font-semibold text-[var(--ui-text)]">Key insights:</h4>
              <ul className="space-y-1.5 text-xs text-[var(--ui-text-muted)]">{insights.map((sentence, index) => <li key={index}>{sentence}</li>)}</ul>
            </aside>}
          </>}
      </div>}
    </SectionCard>;
  }

  return (
    <SectionCard
      title="3. Top Overlapping Fund Pairs"
      info="The pairs of your funds that share the most stock holdings, largest first. Click a pair to see its shared stocks beside the heatmap."
      anchor={anchor}
      state={state}
      onRetry={onRetry}
    >
      {data && (
        <div className="space-y-4">
          {pairs.length === 0 ? (
            <p data-testid="pairs-empty" className="text-sm text-[var(--ui-text-muted)]">
              No pairs above this threshold.
            </p>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table aria-label="Top overlapping fund pairs" className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[var(--ui-divider)] text-xs text-[var(--ui-text-muted)]">
                      <th scope="col" className="py-2.5 pl-2 pr-3 font-medium">
                        #
                      </th>
                      <th scope="col" className="py-2.5 px-3 font-medium">
                        Fund 1
                      </th>
                      <th scope="col" className="py-2.5 px-3 font-medium">
                        Fund 2
                      </th>
                      <th scope="col" className="py-2.5 px-3 font-medium">
                        Overlap
                      </th>
                      <th scope="col" className="py-2.5 px-3 font-medium">
                        Shared Stocks
                      </th>
                      <th scope="col" className="py-2.5 pl-3 pr-2 font-medium">
                        Overlap comparison
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {displayed.map((pair, index) => {
                      const key = pairKeyOf(pair);
                      const isSelected = selectedKey === key;
                      const band = bandOf(pair.overlap_pct, data.bands);
                      const barColor =
                        band === "low"
                          ? "var(--pos)"
                          : band === "moderate"
                            ? "var(--warn-text)"
                            : "var(--neg)";

                      return (
                        <tr
                          key={key}
                          data-testid={`pair-row-${key}`}
                          data-selected={isSelected}
                          className={`border-b border-[var(--ui-divider)] transition-colors hover:bg-[var(--ui-row-hover)] ${
                            isSelected ? "bg-[var(--ui-card)] font-medium" : ""
                          }`}
                        >
                          <td className="py-3 pl-2 pr-3 text-xs text-[var(--ui-text-muted)]">
                            {index + 1}
                          </td>
                          <td className="py-3 px-3">
                            <button
                              type="button"
                              aria-pressed={isSelected}
                              aria-label={`${pair.fund_a.scheme_name} × ${pair.fund_b.scheme_name}`}
                              data-testid={`pair-button-${key}`}
                              data-clickable=""
                              data-effect="select"
                              onClick={() => onSelect(key)}
                              className="inline-flex items-center gap-2 text-left text-[var(--ui-text)] hover:underline"
                            >
                              <SchemeLogo schemeName={pair.fund_a.scheme_name} size="sm" />
                              <span className="truncate max-w-[200px]">{pair.fund_a.scheme_name}</span>
                            </button>
                          </td>
                          <td className="py-3 px-3">
                            <div className="inline-flex items-center gap-2 text-[var(--ui-text)]">
                              <SchemeLogo schemeName={pair.fund_b.scheme_name} size="sm" />
                              <span className="truncate max-w-[200px]">{pair.fund_b.scheme_name}</span>
                            </div>
                          </td>
                          <td className="py-3 px-3">
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 w-20 rounded-full bg-[var(--ui-divider)] overflow-hidden">
                                <span
                                  data-testid={`pair-bar-${key}`}
                                  data-band={band}
                                  style={{
                                    width: `${Math.min(100, Number(pair.overlap_pct))}%`,
                                    backgroundColor: barColor,
                                  }}
                                  className="block h-full"
                                />
                              </div>
                              <span data-testid={`pair-overlap-${key}`} className="text-xs font-semibold text-[var(--ui-text)]">
                                {formatPercent(pair.overlap_pct, { digits: 0 })}
                              </span>
                            </div>
                          </td>
                          <td data-testid={`pair-shared-${key}`} className="py-3 px-3 text-xs text-[var(--ui-text-muted)]">
                            {pair.common_total}
                          </td>
                          <td className="py-3 pl-3 pr-2 text-xs">
                            <div className="flex items-center gap-3">
                              <Link
                                to={paths.mutualFunds.compare(pair.fund_a.scheme_id, pair.fund_b.scheme_id)}
                                aria-label={`View more: ${pair.fund_a.scheme_name} and ${pair.fund_b.scheme_name}`}
                                className="font-semibold text-[var(--pos-text)] hover:underline"
                              >
                                View more <span aria-hidden="true">→</span>
                              </Link>
                              <NoteThisButton
                                prefill={{
                                  source: "overlap",
                                  links: [pair.fund_a, pair.fund_b].map(fund => ({
                                    kind: "scheme",
                                    targetId: fund.scheme_id,
                                    label: fund.scheme_name,
                                  })),
                                }}
                              />
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {pairs.length > PAIR_LIMIT && (
                <div className="pt-1">
                  <button
                    type="button"
                    aria-expanded={showAll}
                    data-clickable=""
                    data-effect="expand"
                    onClick={() => setShowAll(!showAll)}
                    className="text-xs font-semibold text-[var(--pos-text)] hover:underline inline-flex items-center gap-1"
                  >
                    {showAll ? "Show fewer" : "View all fund overlaps →"}
                  </button>
                </div>
              )}

              {insights.length > 0 && (
                <aside
                  data-testid="key-insights"
                  aria-label="Key insights"
                  className="rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-card)] p-4 space-y-2 mt-4"
                >
                  <h4 className="text-xs font-semibold text-[var(--ui-text)]">Key insights:</h4>
                  <ul className="space-y-1.5 text-xs text-[var(--ui-text-muted)]">
                    {insights.map((sentence, idx) => {
                      // Funds the sentence names, in the order it names them. A fund whose whole name is part of another
                      // matched fund's name is that other fund's text, not a second mention, so it gets no logo.
                      const matched = data.matrix_funds.filter(f => f.scheme_name && sentence.includes(f.scheme_name));
                      const namedFunds = matched
                        .filter(f => !matched.some(g => g !== f && g.scheme_name.length > f.scheme_name.length && g.scheme_name.includes(f.scheme_name)))
                        .filter((f, i, all) => all.findIndex(g => g.scheme_name === f.scheme_name) === i)
                        .sort((a, b) => sentence.indexOf(a.scheme_name) - sentence.indexOf(b.scheme_name));
                      return (
                        <li key={idx} className="flex items-center gap-1.5">
                          {namedFunds.map(f => (
                            <SchemeLogo key={f.scheme_id} schemeName={f.scheme_name} size="sm" />
                          ))}
                          <span>{sentence}</span>
                        </li>
                      );
                    })}
                  </ul>
                </aside>
              )}
            </>
          )}
        </div>
      )}
    </SectionCard>
  );
}
