import { readdirSync, readFileSync } from "node:fs";
import { relative, resolve } from "node:path";
import { expect, it } from "vitest";

const root = resolve("src");
function files(folder: string): string[] {
  return readdirSync(folder, { withFileTypes: true }).flatMap(entry =>
    entry.isDirectory() ? files(resolve(folder, entry.name)) : [resolve(folder, entry.name)]);
}

it("contains no legacy scorer symbols", () => {
  const offenders: string[] = [];
  for (const file of files(root).filter(path => /\.[cm]?[jt]sx?$/.test(path) && !/\.(test|spec)\.[jt]sx?$/.test(path))) {
    let source = readFileSync(file, "utf8");
    const path = relative(root, file).replaceAll("\\", "/");
    // V2 independently owns this row type. Do not rename or retire its consumers.
    if (path.startsWith("features/fund-scores/") || /import type \{ FundScoreRow \} from ["']@\/features\/fund-scores\/types["']/.test(source)) {
      source = source.replace(/\bFundScoreRow\b/g, "");
    }
    if (/\b(?:SHOW_FUND_QUALITY_SCORES|FundScoreRow|PortfolioScoreSummary|AggregatePortfolioScoreResponse|ScorerGroup|ScorerSection|FundScoreCard|FundRanking(?:Neighbor|Component|Components|Row|Summary)?|AggregateFundRankingResponse|ScoreResponse)\b/.test(source)) offenders.push(path);
  }
  expect(offenders).toEqual([]);
});
