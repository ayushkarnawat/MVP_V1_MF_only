const portfolio = "/portfolio";
const mutualFunds = `${portfolio}/mutual-funds`;
const fund = (schemeId: string) => `${mutualFunds}/funds/${encodeURIComponent(schemeId)}`;

export const paths = {
  root: () => "/",
  home: () => "/home",
  notifications: () => "/notifications",
  portfolio: () => portfolio,
  equity: {
    root: () => "/portfolio/equity",
    directStocks: () => "/portfolio/equity/direct-stocks",
    usStocks: () => "/portfolio/equity/us-stocks",
    fdsBonds: () => "/portfolio/equity/fds-bonds",
  },
  mutualFunds: {
    root: () => mutualFunds,
    performance: () => `${mutualFunds}/performance`,
    allocation: () => `${mutualFunds}/allocation`,
    holdings: () => `${mutualFunds}/holdings`,
    holdingsXray: () => `${mutualFunds}/holdings/x-ray`,
    transactions: () => `${mutualFunds}/transactions`,
    overlap: () => `${mutualFunds}/overlap`,
    taxAndGains: () => `${mutualFunds}/tax-and-gains`,
    whatIf: (opts?: { sell?: string }) => `${mutualFunds}/what-if${opts?.sell ? `?sell=${encodeURIComponent(opts.sell)}` : ""}`,
    compare: (fundA: string, fundB: string) => `${mutualFunds}/overlap/compare/${encodeURIComponent(fundA)}/${encodeURIComponent(fundB)}`,
    vault: () => `${mutualFunds}/vault`,
    vaultByFolio: () => `${mutualFunds}/vault/by-folio`,
    vaultPromises: () => `${mutualFunds}/vault/promises`,
    journal: () => `${mutualFunds}/journal`,
    analytics: () => `${mutualFunds}/analytics`,
    history: () => `${mutualFunds}/history`,
    fund,
    fundOverlap: (schemeId: string) => `${fund(schemeId)}/overlap`,
    fundInsights: (schemeId: string) => `${fund(schemeId)}/insights`,
  },
  debt: () => "/portfolio/debt",
  // GRE W2-A
  goldHolding: (id: string) => `${portfolio}/gold/holdings/${encodeURIComponent(id)}`,
  goldPast: () => `${portfolio}/gold/past`,
  // GRE W2-B
  goldAdd: () => `${portfolio}/gold/add`,
  gold: () => `${portfolio}/gold`,
  realEstate: () => `${portfolio}/real-estate`,
  // GRE W2-C
  property: (id: string) => `${portfolio}/real-estate/properties/${encodeURIComponent(id)}`,
  // GRE W2-D
  realEstateAdd: () => `${portfolio}/real-estate/add`,
  others: () => "/portfolio/others",
  explore: {
    root: () => "/explore",
    search: () => "/explore/search",
    category: (categoryKey: string) => `/explore/categories/${encodeURIComponent(categoryKey)}`,
    amc: (amcKey: string) => `/explore/amcs/${encodeURIComponent(amcKey)}`,
    watchlist: () => "/explore/watchlist",
    screener: () => "/explore/screener",
    compare: (ids?: readonly string[]) => !ids?.length ? "/explore/compare" : `/explore/compare?ids=${ids.map(encodeURIComponent).join(",")}`,
    stock: (isin: string) => `/explore/stocks/${encodeURIComponent(isin)}`,
    fund: (schemeId: string) => `/explore/funds/${encodeURIComponent(schemeId)}`,
    methodology: () => "/explore/methodology",
  },
  liabilities: () => "/liabilities",
  planning: () => "/planning",
  scenarios: () => "/planning",
  // GRE W2-E
  dataSources: () => "/profile/data-sources",
  profile: () => "/profile",
  profilePersonal: () => "/profile/personal",
  profileFamily: () => "/profile/family",
  profileDocuments: () => "/profile/documents",
  profileConnectedAccounts: () => "/profile/connected-accounts",
  profileSettings: () => "/profile/settings",
  profileNotifications: () => "/profile/settings/notifications",
  profileFolioHealth: () => "/profile/folio-health",
  profilePreferences: () => "/profile/settings/preferences",
  profileSecurity: () => "/profile/settings/security",
  profileImportHistory: () => "/profile/settings/import-history",
  profileSubscription: () => "/profile/subscription",
  profileTax: () => "/profile/tax",
  profileDataPrivacy: () => "/profile/data-privacy",
  importHealth: () => "/profile/import-health",
  contacts: (view?: string, amc?: string) => {
    const params = new URLSearchParams();
    if (view) params.set("view", view);
    if (amc) params.set("amc", amc);
    const qs = params.toString();
    return qs ? `/contacts?${qs}` : "/contacts";
  },
  help: () => "/help",
  import: (memberId?: string) => !memberId ? "/import" : `/import?member=${encodeURIComponent(memberId)}`,
};
