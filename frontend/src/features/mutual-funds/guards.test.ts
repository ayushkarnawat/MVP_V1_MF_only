import { readdirSync, readFileSync } from "fs";
import { dirname, join, resolve } from "path";
import { describe, expect, it } from "vitest";

const ROOT = resolve("src/features/mutual-funds");
// Orchestrator-owned files are not scanned: the contract types, the fixtures and the test helpers.
const OWNED = new Set(["types.ts", "testing.tsx"]);

function sourceFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "fixtures" ? [] : sourceFiles(path);
    return /\.tsx?$/.test(entry.name) && !/\.test\.tsx?$/.test(entry.name) ? [path] : [];
  }).filter(file => !OWNED.has(file.slice(ROOT.length + 1).replaceAll("\\", "/")));
}

const FILES = sourceFiles(ROOT);
const read = (file: string) => readFileSync(file, "utf8");
const name = (file: string) => file.slice(ROOT.length + 1).replaceAll("\\", "/");

describe("Mutual Funds front-end guards", () => {
  it("scans the files the packets create (not vacuous)", () => {
    const names = FILES.map(name).sort();
    const expectedFiles = [
      "allocation/AllocationPage.tsx",
      "allocation/AssetClassCard.tsx",
      "allocation/CategoryAmcCard.tsx",
      "allocation/DebtCard.tsx",
      "allocation/DebtDrill.tsx",
      "allocation/DrillPanel.tsx",
      "allocation/FundManagerCard.tsx",
      "allocation/MarketCapCard.tsx",
      "allocation/allocationLogic.ts",
      "api.ts",
      "common/FundLink.tsx",
      "common/SectionAnchor.tsx",
      "common/SectionCard.tsx",
      "common/charts.tsx",
      "data/analyticsStore.ts",
      "data/useMfDashboard.ts",
      "frame/ComingSoonPages.tsx",
      "frame/DateStrip.tsx",
      "frame/MutualFundsFrame.tsx",
      "frame/SectionRail.tsx",
      "frame/TabDateStrip.tsx",
      "frame/stripEntries.ts",
      "frame/useRenderedSections.ts",
      "frame/useSectionJump.ts",
      "frame/useSectionSpy.ts",
      "holdings/AllStocksTable.tsx",
      "holdings/ByFundStrip.tsx",
      "holdings/ByFundTable.tsx",
      "holdings/HoldingsPage.tsx",
      "holdings/HoldingsViewSwitch.tsx",
      "holdings/TopHoldingsByFund.tsx",
      "holdings/holdingsLogic.ts",
      "holdings/holdingsViewCopy.ts",
      "holdings/holdingsViewLogic.ts",
      "holdings/stockSearch.ts",
      "mfCopy.ts",
      "other/CategoryRankingGroup.tsx",
      "other/CostValuationGroup.tsx",
      "other/FundScoresGroup.props.ts",
      "other/FundScoresGroup.tsx",
      "other/OtherAnalyticsPage.tsx",
      "other/PerformanceRankingGroup.tsx",
      "other/TerLadder.tsx",
      "other/ValuationByFund.tsx",
      "other/ValuationSpectrum.tsx",
      "other/otherLogic.ts",
      "other/otherSearch.ts",
      "overlap/CategoryTabs.tsx",
      "overlap/CommonHoldings.tsx",
      "overlap/Heatmap.tsx",
      "overlap/ImpactDonut.tsx",
      "overlap/OverlapPage.tsx",
      "overlap/PairDetail.tsx",
      "overlap/StatStrip.tsx",
      "overlap/TopPairs.tsx",
      "overlap/overlapLogic.ts",
      "overlap/overlapSearch.ts",
      "overview/ClosedHoldings.tsx",
      "overview/CoverageGapGate.tsx",
      "overview/HoldingsTable.tsx",
      "overview/NoStatementsPrompt.tsx",
      "overview/NotCountedBanner.tsx",
      "overview/OverviewCards.tsx",
      "overview/OverviewPage.tsx",
      "overview/SidePocketDrawer.tsx",
      "overview/SipTimeline.tsx",
      "overview/SmallFundsPanel.tsx",
      "overview/SummaryStrip.tsx",
      "overview/SynopsisBand.tsx",
      "overview/WeightLadder.tsx",
      "overview/legacyLogic.ts",
      "overview/overviewSearch.ts",
      "overview/synopsisCopy.ts",
      "overview/synopsisLogic.ts",
      "performance/BenchmarkBlock.tsx",
      "performance/PerformancePage.tsx",
      "performance/benchmarkLogic.ts",
      "performance/performanceSearch.ts",
      "tax-gains/EstimateCard.tsx",
      "tax-gains/GainsByFundHouse.tsx",
      "tax-gains/LotsTable.tsx",
      "tax-gains/NoSalesCard.tsx",
      "tax-gains/NotIncludedCard.tsx",
      "tax-gains/TaxBanners.tsx",
      "tax-gains/TaxGainsPage.tsx",
      "tax-gains/TaxGainsHost.tsx",
      "tax-gains/TaxTiles.tsx",
      "tax-gains/TaxYearBar.tsx",
      "tax-gains/taxGainsApi.ts",
      "tax-gains/taxGainsCopy.ts",
      "tax-gains/taxGainsFormat.ts",
      "tax-gains/taxGainsTypes.ts",
      "transactions/CashFlowBars.tsx",
      "transactions/CashFlowStrip.tsx",
      "transactions/Ledger.tsx",
      "transactions/PeriodDrill.tsx",
      "transactions/SipBanner.tsx",
      "transactions/SwitchesControl.tsx",
      "transactions/TransactionsPage.tsx",
      "transactions/ledgerSearch.ts",
      "transactions/transactionsLogic.ts",
      "vault/ActivityCard.tsx",
      "vault/ByFolioTable.tsx",
      "vault/DeleteDialog.tsx",
      "vault/DocumentViewer.tsx",
      "vault/DocumentsTable.tsx",
      "vault/ForwardingSettingsDrawer.tsx",
      "vault/ForwardingSetupDrawer.tsx",
      "vault/GetStatementsDialog.tsx",
      "vault/HowStatementsReachYou.tsx",
      "vault/MakeAutomaticDialog.tsx",
      "vault/OverdueChecklist.tsx",
      "vault/PasswordDialog.tsx",
      "vault/RejectedWhyDialog.tsx",
      "vault/RequestPlanDrawer.tsx",
      "vault/RequestStatusBanner.tsx",
      "vault/SetupCard.tsx",
      "vault/SourceCards.tsx",
      "vault/StorageCard.tsx",
      "vault/UploadDrawer.tsx",
      "vault/VaultPage.tsx",
      "vault/VaultScreen.tsx",
      "vault/VaultConsentContent.tsx",
      "vault/VaultTutorialDialog.tsx",
      "vault/WhoseIsThisDialog.tsx",
      "vault/vaultApi.ts",
      "vault/vaultApiTypes.ts",
      "vault/vaultAdapters.ts",
      "vault/vaultCopy.ts",
      "vault/vaultLogic.ts",
      "vault/vaultTypes.ts",
      "vault/vaultTutorials.ts",
      "whatif/AssumptionsStep.tsx",
      "whatif/BlockedUnits.tsx",
      "whatif/CompareStep.tsx",
      "whatif/CostsStep.tsx",
      "whatif/ExitLoadPrompt.tsx",
      "whatif/FundSearchBox.tsx",
      "whatif/LotsTable.tsx",
      "whatif/MemberChip.tsx",
      "whatif/PickMember.tsx",
      "whatif/ReplaceStep.tsx",
      "whatif/ResultTable.tsx",
      "whatif/SellStep.tsx",
      "whatif/SensitivityGrid.tsx",
      "whatif/StepBar.tsx",
      "whatif/WhatIfPage.tsx",
      "whatif/WhatIfHost.tsx",
      "whatif/YearBars.tsx",
      "whatif/useWhatIf.ts",
      "whatif/whatIfApi.ts",
      "whatif/whatIfCopy.ts",
      "whatif/whatIfLogic.ts",
      "whatif/whatIfTypes.ts",
      "xray/XrayBars.tsx",
      "xray/XrayChangeTable.tsx",
      "xray/XrayExposureTable.tsx",
      "xray/XrayFundCards.tsx",
      "xray/XrayFundPanel.tsx",
      "xray/XrayHero.tsx",
      "xray/XraySectorHeat.tsx",
      "xray/XrayStates.tsx",
      "xray/XrayView.tsx",
      "xray/useFundXray.ts",
      "xray/xrayCopy.ts",
      "xray/xrayLogic.ts",
      "xray/xrayTypes.ts",
    ];
    expect(names).toEqual([...expectedFiles].sort());
    expect(names).toHaveLength(expectedFiles.length);
  });

  it("never turns a money or percentage string into a float, comments included", () => {
    expect(FILES.filter(file => /parseFloat|toFixed|Intl\./.test(read(file))).map(name)).toEqual([]);
  });

  it("uses colour variables only, no hard-coded colours", () => {
    expect(FILES.filter(file => /#[0-9A-Fa-f]{3,8}\b|rgba?\(|hsla?\(/.test(read(file))).map(name)).toEqual([]);
  });

  it("has no console calls and no any type", () => {
    expect(FILES.filter(file => /console\./.test(read(file))).map(name)).toEqual([]);
    expect(FILES.filter(file => /:\s*any\b|\bas any\b|<any>|\bany\[\]/.test(read(file))).map(name)).toEqual([]);
  });

  it("does not import another feature (only lib, components, shell and the auth session)", () => {
    const features = resolve("src/features").replaceAll("\\", "/");
    const offenders: string[] = [];
    for (const file of FILES) {
      for (const match of read(file).matchAll(/(?:from\s+|import\(\s*)["'](\.[^"']*)["']/g)) {
        const target = resolve(dirname(file), match[1]).replaceAll("\\", "/");
        const inFeatures = target.startsWith(`${features}/`);
        const allowed = !inFeatures || target.startsWith(ROOT.replaceAll("\\", "/")) || /features\/auth\/session$/.test(target);
        if (!allowed) offenders.push(`${name(file)} -> ${match[1]}`);
      }
    }
    expect(offenders).toEqual([]);
  });

  it("does not import another feature through the @/ alias either", () => {
    const allowedExternal = new Set([
      "explore/components/ScoreChip",
      "explore/exploreCopy",
      "fund-scores/api",
      "fund-scores/fundScoresLogic",
      "fund-scores/types",
    ]);
    const offenders: string[] = [];
    for (const file of FILES) {
      for (const match of read(file).matchAll(/from\s+["']@\/features\/([^"']+)["']/g)) {
        const allowed =
          match[1] === "mutual-funds" ||
          match[1].startsWith("mutual-funds/") ||
          match[1] === "auth/session" ||
          allowedExternal.has(match[1]);
        if (!allowed) offenders.push(`${name(file)} -> @/features/${match[1]}`);
      }
    }
    expect(offenders).toEqual([]);
  });

  it("does not import the shell's test helpers, the test setup or the orchestrator's helper file", () => {
    expect(FILES.filter(file => /shell\/testing|setupTests|\/testing["']|\.\/fixtures/.test(read(file))).map(name)).toEqual([]);
  });

  it("mounts the legacy parts that keep their own markup inside a data-legacy wrapper", () => {
    const users = FILES.filter(file => /components\/mf\/(CoverageGapBanner|OpeningBalanceModal|SoldFundsSection|PostImportNotice)["']/.test(read(file)));
    expect(users.map(name).sort()).toEqual(["overview/CoverageGapGate.tsx", "overview/OverviewPage.tsx"]);
    expect(users.filter(file => !read(file).includes("data-legacy")).map(name)).toEqual([]);
  });

  it("has no text the owner removed", () => {
    expect(FILES.filter(file => /Sync Investments|Download PDF/i.test(read(file))).map(name)).toEqual([]);
  });

  it("has at least one data-clickable marker for every button element in a file", () => {
    const offenders: string[] = [];
    for (const file of FILES.filter(f => f.endsWith(".tsx"))) {
      const text = read(file);
      const buttons = (text.match(/<button\b/g) ?? []).length;
      const marked = (text.match(/data-clickable/g) ?? []).length;
      if (marked < buttons) offenders.push(`${name(file)}: ${buttons} buttons, ${marked} markers`);
    }
    expect(offenders).toEqual([]);
  });
});

it.each(["transactions/Ledger.tsx", "overlap/TopPairs.tsx", "xray/XrayChangeTable.tsx"])("Journal host %s uses the shared entry button", file => {
  const source = read(join(ROOT, file));
  expect(source).toMatch(/from\s+["'][^"']*components\/journal\/NoteThisButton["']/);
  expect(source).not.toMatch(/from\s+["'][^"']*features\/journal\//);
});
