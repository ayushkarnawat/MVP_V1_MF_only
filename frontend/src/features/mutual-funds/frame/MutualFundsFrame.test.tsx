import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ShellRoutes } from "../../../shell/ShellRoot";
import { buildRegistry, withAssetFlags } from "../../../shell/registry/buildRegistry";
import { RegistryContext } from "../../../shell/registry/RegistryContext";
import { renderInShell } from "../../../shell/testing";
import { useLocation } from "react-router";
import { useScope } from "../../../shell/scope/ScopeContext";
import { SectionCard } from "../common/SectionCard";
import { MutualFundsFrame, TAB_DEFS, useMfFrame } from "./MutualFundsFrame";
import { MiraProvider } from "../../../shell";
import { ApiError } from "../../../lib/apiClient";

vi.mock("@/features/mira/miraApi", () => ({
  getMiraStatus: () => Promise.reject(new ApiError(404, { code: "not_enabled" })),
  getBriefing: () => Promise.resolve(null),
  askMira: vi.fn(),
  getReceipt: vi.fn(),
  saveReceiptPdf: vi.fn(),
  sendTurnFeedback: vi.fn(),
}));

import { useFreshness } from "@/lib/freshness/useFreshness";
import { fxAllCurrent, fxAshaFiftySeven } from "@/lib/freshness/fixtures";
vi.mock("@/lib/freshness/useFreshness");
beforeEach(() => {
  localStorage.clear();
  vi.mocked(useFreshness).mockReturnValue({ data: fxAllCurrent, status: "ready", reload: vi.fn() });
});
const members = [{ id: "a", name: "Alice" }, { id: "b", name: "Bob" }];
const LABELS = ["Overview", "Performance", "Allocation", "Holdings", "Transactions", "Overlap", "Tax & Gains", "What-If", "Journal", "Vault", "Other Analytics"];

function Probe() {
  const { viewMode, memberId } = useScope();
  const { pathname } = useLocation();
  return <output data-testid="probe">{`${pathname}|${viewMode}|${memberId}`}</output>;
}

describe("TAB_DEFS", () => {
  it("lists the eleven tabs in contract order with exact labels and the shell paths", () => {
    expect(TAB_DEFS.map(tab => tab.id)).toEqual(["overview", "performance", "allocation", "holdings", "transactions", "overlap", "tax-and-gains", "what-if", "journal", "vault", "analytics"]);
    expect(TAB_DEFS.map(tab => tab.label)).toEqual(LABELS);
    expect(TAB_DEFS.map(tab => tab.to())).toEqual([
      "/portfolio/mutual-funds", "/portfolio/mutual-funds/performance", "/portfolio/mutual-funds/allocation", "/portfolio/mutual-funds/holdings",
      "/portfolio/mutual-funds/transactions", "/portfolio/mutual-funds/overlap", "/portfolio/mutual-funds/tax-and-gains", "/portfolio/mutual-funds/what-if", "/portfolio/mutual-funds/journal", "/portfolio/mutual-funds/vault", "/portfolio/mutual-funds/analytics",
    ]);
  });
  it("gives each tab the page title and subtitle its mockup draws", () => {
    expect(TAB_DEFS[0]).toMatchObject({ title: "All Investments", subtitle: "Your family's mutual fund portfolio — holdings, allocation, and performance in one place." });
    expect(TAB_DEFS[1]).toMatchObject({ title: "Performance", subtitle: "Returns, portfolio value over time, and how you stack up against the market." });
    expect(TAB_DEFS[2].subtitle).toBe("How your money is spread — by asset class, market cap, category, fund house, and manager.");
    expect(TAB_DEFS[3].subtitle).toBe("The stocks behind your funds: by fund, across your portfolio, and what changed.");
    expect(TAB_DEFS[4].subtitle).toBe("Every rupee in and out of your mutual funds, by period and by fund.");
    expect(TAB_DEFS[5].subtitle).toBe("How much your equity funds duplicate each other's stock picks.");
    expect(TAB_DEFS[9]).toMatchObject({ id: "vault", title: "Vault", subtitle: "Your mutual fund documents: official statements, your uploads, and documents we create." });
    expect(TAB_DEFS[10].subtitle).toBe("Cost, quality, and ranking views that go deeper than the headline dashboard.");
  });
});

describe("MutualFundsFrame", () => {
  const mount = (tab: Parameters<typeof MutualFundsFrame>[0]["tab"], children: React.ReactNode = <p>body</p>, opts: Parameters<typeof renderInShell>[1] = {}) =>
    renderInShell(<MiraProvider><MutualFundsFrame tab={tab}>{children}</MutualFundsFrame></MiraProvider>, { path: "/portfolio/mutual-funds", scope: { members }, ...opts });

  it("renders the Overview header and Add Investment menu opens the import flow for the family", () => {
    const openImport = vi.fn();
    mount("overview", undefined, { openImport });
    expect(screen.getByRole("heading", { level: 1, name: "All Investments" })).toBeInTheDocument();
    expect(screen.getByText("Your family's mutual fund portfolio — holdings, allocation, and performance in one place.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /\+ Add Investment/ }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Mutual fund (CAS upload)" }));
    expect(openImport).toHaveBeenCalledWith(undefined);
  });
  it("opens the import flow for the selected member", () => {
    const openImport = vi.fn();
    mount("overview", undefined, { openImport, scope: { members, viewMode: "member", memberId: "b" } });
    fireEvent.click(screen.getByRole("button", { name: /\+ Add Investment/ }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Mutual fund (CAS upload)" }));
    expect(openImport).toHaveBeenCalledWith("b");
  });
  it("opens the import flow for the family even if a stale member id is still held in the family view", () => {
    const openImport = vi.fn();
    mount("overview", undefined, { openImport, scope: { members, viewMode: "aggregate", memberId: "b" } });
    fireEvent.click(screen.getByRole("button", { name: /\+ Add Investment/ }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Mutual fund (CAS upload)" }));
    expect(openImport).toHaveBeenCalledWith(undefined);
  });
  it("add_investment_menu_lists_mutual_fund_gold_real_estate", () => {
    renderInShell(
      <RegistryContext.Provider value={withAssetFlags(buildRegistry(), { gold: true, real_estate: true })}>
        <MutualFundsFrame tab="overview"><p>body</p></MutualFundsFrame>
      </RegistryContext.Provider>,
      { path: "/portfolio/mutual-funds", scope: { members } },
    );
    fireEvent.click(screen.getByRole("button", { name: /\+ Add Investment/ }));
    const menu = screen.getByRole("menu");
    expect(within(menu).getByRole("menuitem", { name: "Mutual fund (CAS upload)" })).toBeInTheDocument();
    expect(within(menu).getByRole("menuitem", { name: "Gold" })).toBeInTheDocument();
    expect(within(menu).getByRole("menuitem", { name: "Real estate" })).toBeInTheDocument();
  });
  it("gold_and_real_estate_hidden_when_flags_off", () => {
    renderInShell(
      <RegistryContext.Provider value={withAssetFlags(buildRegistry(), { gold: false, real_estate: false })}>
        <MutualFundsFrame tab="overview"><p>body</p></MutualFundsFrame>
      </RegistryContext.Provider>,
      { path: "/portfolio/mutual-funds", scope: { members } },
    );
    fireEvent.click(screen.getByRole("button", { name: /\+ Add Investment/ }));
    const menu = screen.getByRole("menu");
    expect(within(menu).getByRole("menuitem", { name: "Mutual fund (CAS upload)" })).toBeInTheDocument();
    expect(within(menu).queryByRole("menuitem", { name: "Gold" })).not.toBeInTheDocument();
    expect(within(menu).queryByRole("menuitem", { name: "Real estate" })).not.toBeInTheDocument();
  });
  it("has no Sync Investments, no Download PDF and no second Ask Mira button", () => {
    mount("overview");
    expect(screen.queryByText(/Sync Investments/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Download PDF/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Ask Mira" })).not.toBeInTheDocument();
  });
  it("uses the page's own title and has no Add Investment button on the other tabs", () => {
    mount("performance");
    expect(screen.getByRole("heading", { level: 1, name: "Performance" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add Investment" })).not.toBeInTheDocument();
  });
  it("shows the eleven tabs in order with exact labels and no permanent New badges", () => {
    mount("overview");
    const nav = screen.getByRole("navigation", { name: "Mutual Funds sections" });
    const items = [...nav.querySelectorAll("[data-tab]")];
    expect(items.map(item => item.textContent)).toEqual(LABELS);
    expect(items.map(item => item.getAttribute("data-tab"))).toEqual(TAB_DEFS.map(tab => tab.id));
  });
  it("marks only the active tab with the selected pill and aria-current", () => {
    mount("performance", undefined, { path: "/portfolio/mutual-funds/performance" });
    const nav = screen.getByRole("navigation", { name: "Mutual Funds sections" });
    const active = nav.querySelector("[data-tab=performance]")!;
    expect(active).toHaveAttribute("data-active", "true");
    expect(active.querySelector("[aria-current=page]")).toHaveTextContent("Performance");
    expect(nav.querySelectorAll("[aria-current=page]")).toHaveLength(1);
    expect(nav.querySelector("[data-tab=overview]")).toHaveAttribute("data-active", "false");
  });
  it("links every tab that is live, so all ten other tabs are links from the Overview", () => {
    mount("overview");
    expect(screen.getByRole("link", { name: "Other Analytics" })).toHaveAttribute("href", "/portfolio/mutual-funds/analytics");
    for (const [name, href] of [["Performance", "performance"], ["Allocation", "allocation"], ["Holdings", "holdings"], ["Transactions", "transactions"], ["Overlap", "overlap"], ["Vault", "vault"], ["Journal", "journal"]]) {
      expect(screen.getByRole("link", { name })).toHaveAttribute("href", `/portfolio/mutual-funds/${href}`);
    }
    expect(within(screen.getByRole("navigation", { name: "Mutual Funds sections" })).getAllByRole("link")).toHaveLength(10);
    expect(screen.getByRole("navigation", { name: "Mutual Funds sections" }).querySelector("[aria-disabled=true]")).toBeNull();
  });
  it("keeps the picked member when switching tabs", async () => {
    const routes = buildRegistry().map(route => route.id === "portfolio-mutual-funds-analytics"
      ? { ...route, page: async () => ({ default: () => <h1>Analytics stub</h1> }) }
      : route.id === "portfolio-mutual-funds"
        ? { ...route, page: async () => ({ default: () => <MutualFundsFrame tab="overview"><p>overview body</p></MutualFundsFrame> }) }
        : route);
    renderInShell(<><ShellRoutes /><Probe /></>, { path: "/portfolio/mutual-funds", routes, scope: { members, viewMode: "member", memberId: "b" } });
    await screen.findByText("overview body");
    expect(screen.getByTestId("probe")).toHaveTextContent("/portfolio/mutual-funds|member|b");
    fireEvent.click(screen.getByRole("link", { name: "Other Analytics" }));
    await screen.findByRole("heading", { name: "Analytics stub" });
    expect(screen.getByTestId("probe")).toHaveTextContent("/portfolio/mutual-funds/analytics|member|b");
  });
  it("opens the Mira coming-soon dialog from any child through useMfFrame", async () => {
    function Child() { const { openMira } = useMfFrame(); return <button onClick={openMira}>Analyse with Mira</button>; }
    mount("overview", <Child />);
    expect(screen.queryByText(/Mira is coming soon/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Analyse with Mira" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Mira is coming soon. Your portfolio assistant will be here to help.");
  });
  it("keeps the tab strip when a section inside has failed", () => {
    mount("overview", <SectionCard title="Returns" state="failed" onRetry={() => {}}>x</SectionCard>);
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Mutual Funds sections" })).toBeInTheDocument();
  });
  it("renders a utility slot beside the tabs", () => {
    renderInShell(<MutualFundsFrame tab="overview" utility={<input aria-label="Search investments" />}><p>body</p></MutualFundsFrame>, { path: "/portfolio/mutual-funds", scope: { members } });
    expect(screen.getByRole("textbox", { name: "Search investments" })).toBeInTheDocument();
  });
  it("throws a clear error when useMfFrame is used outside the frame", () => {
    function Child() { useMfFrame(); return null; }
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    expect(() => renderInShell(<Child />, { path: "/portfolio/mutual-funds", scope: { members } })).toThrow("useMfFrame must be used within MutualFundsFrame");
    spy.mockRestore();
  });
});

it.each(["overview", "performance", "allocation", "holdings", "transactions", "overlap", "analytics"] as const)(
  "shows the Data as on row, outdated pill and bar on %s", (tab) => {
    vi.mocked(useFreshness).mockReturnValue({ data: fxAshaFiftySeven, status: "ready", reload: vi.fn() });
    renderInShell(<MutualFundsFrame tab={tab}><p>Existing figures</p></MutualFundsFrame>, {
      path: TAB_DEFS.find(item => item.id === tab)!.to(),
      scope: { members: fxAllCurrent.rows.map(row => ({ id: row.member_id, name: row.name })) },
    });
    expect(screen.getByTestId("mf-fr-asof-bar")).toHaveTextContent("Data as on");
    expect(screen.getByTestId("mf-fr-pill")).toHaveTextContent("Asha · 57 days old");
    expect(screen.getByTestId("mf-fr-bar")).toBeInTheDocument();
    expect(screen.getByText("Existing figures")).toBeInTheDocument();
  },
);
it.each([
  ["aggregate", null, false], ["member", "rahul", false], ["member", "priya", false], ["member", "asha", true],
] as const)("only warns for outdated data in %s/%s scope", (viewMode, memberId, warning) => {
  vi.mocked(useFreshness).mockReturnValue({ data: viewMode === "aggregate" ? fxAllCurrent : fxAshaFiftySeven, status: "ready", reload: vi.fn() });
  renderInShell(<MutualFundsFrame tab="performance"><p>Existing figures</p></MutualFundsFrame>, {
    path: "/portfolio/mutual-funds/performance",
    scope: { members: fxAllCurrent.rows.map(row => ({ id: row.member_id, name: row.name })), viewMode, memberId },
  });
  expect(screen.getByTestId("mf-fr-asof-bar")).toHaveTextContent("Data as on");
  expect(screen.queryByTestId("mf-fr-pill") !== null).toBe(warning);
  expect(screen.queryByTestId("mf-fr-bar") !== null).toBe(warning);
  expect(screen.getByText("Existing figures")).toBeInTheDocument();
});

it.each(["overview", "performance", "allocation", "holdings", "transactions", "overlap", "analytics"] as const)(
  "keeps the Data as on row on %s without warnings when everyone is current", tab => {
    renderInShell(<MutualFundsFrame tab={tab}><p>Existing figures</p></MutualFundsFrame>, {
      path: TAB_DEFS.find(item => item.id === tab)!.to(),
      scope: { members: fxAllCurrent.rows.map(row => ({ id: row.member_id, name: row.name })) },
    });
    expect(screen.getByTestId("mf-fr-asof-bar")).toHaveTextContent("Data as on");
    expect(screen.queryByTestId("mf-fr-pill")).not.toBeInTheDocument();
    expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
  },
);

it("Journal wiring: Journal links before Other Analytics", () => {
  renderInShell(<MutualFundsFrame tab="overview"><p>body</p></MutualFundsFrame>);
  const journal = screen.getByRole("link", { name: "Journal" });
  expect(journal).toHaveAttribute("href", "/portfolio/mutual-funds/journal");
  expect(within(journal).queryByText("New")).not.toBeInTheDocument();
  expect(journal.compareDocumentPosition(screen.getByRole("link", { name: "Other Analytics" })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
it("Journal wiring: registry exposes a live lazy Journal page", async () => {
  const route = buildRegistry().find(route => route.id === "portfolio-mutual-funds-journal");
  expect(route).toMatchObject({ path: "/portfolio/mutual-funds/journal", status: "live" });
  expect(route?.page).toBeTypeOf("function");
  const page = await route!.page!();
  expect(page.default).toBeTypeOf("function");
});
