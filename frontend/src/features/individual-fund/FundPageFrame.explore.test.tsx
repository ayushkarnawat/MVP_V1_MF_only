import { screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { buildRegistry } from "@/shell/registry/buildRegistry";
import { renderInShell } from "@/shell/testing";
import { FundPageFrame } from "./FundPageFrame";
import { fixture, IDS } from "./fixtures";
import type { SummaryResponse } from "./types";

const routes = buildRegistry().map(route =>
  route.id === "explore" || route.id === "explore-fund"
    ? { ...route, status: "live" as const }
    : route,
);

const api = vi.hoisted(() => ({ summary: vi.fn() }));
vi.mock("./api", () => ({ fundPageApi: api }));
beforeEach(() => api.summary.mockResolvedValue(fixture<SummaryResponse>("summary_not_held")));
const basePath = `/explore/funds/${IDS.scheme}`;
function mount(tab: "overview" | "overlap" = "overview") {
  return renderInShell(<FundPageFrame schemeId={IDS.scheme} mode="explore" basePath={basePath} tab={tab}>
    {ctx => <p data-testid="body">{ctx.summary.held ? "held" : "not held"}</p>}
  </FundPageFrame>, { routes, path: tab === "overview" ? basePath : `${basePath}/${tab}` });
}
it("explore_mode_breadcrumb_starts_at_explore", async () => {
  mount();
  await screen.findByTestId("fund-page");
  const nav = screen.getByRole("navigation", { name: "Breadcrumb" });
  expect(within(nav).getAllByRole("link")[0]).toHaveTextContent("Explore");
  expect(within(nav).getByRole("link", { name: "Explore" })).toHaveAttribute("href", "/explore");
  expect(within(nav).queryByText("Investments")).toBeNull();
  expect(within(nav).queryByText("Mutual Funds")).toBeNull();
});
it("not_held_renders_page_not_404", async () => {
  mount();
  expect(await screen.findByTestId("body")).toHaveTextContent("not held");
  expect(screen.queryByRole("heading", { name: "Fund not found" })).toBeNull();
});
it("explore_tabs_and_fund_crumb_use_base_path", async () => {
  mount("overlap");
  await screen.findByTestId("fund-page");
  const tabs = within(screen.getByRole("navigation", { name: "Fund sections" }));
  expect(tabs.getByRole("link", { name: "Overview" })).toHaveAttribute("href", basePath);
  expect(tabs.getByRole("link", { name: "Overlap" })).toHaveAttribute("href", `${basePath}/overlap`);
  expect(tabs.getByRole("link", { name: "Insights" })).toHaveAttribute("href", `${basePath}/insights`);
  const crumb = within(screen.getByRole("navigation", { name: "Breadcrumb" }));
  expect(crumb.getByRole("link", { name: "Unheld Fund" })).toHaveAttribute("href", basePath);
});
it("explore_loading_breadcrumb_starts_at_explore", async () => {
  mount();
  expect(screen.getByRole("status", { name: "Loading fund" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Explore" })).toHaveAttribute("href", "/explore");
  await screen.findByTestId("fund-page");
});

it("explore_hides_add_investment", async () => {
  mount();
  await screen.findByTestId("fund-page");
  expect(screen.queryByRole("button", { name: "Add Investment" })).toBeNull();
});

it("explore_hides_sell_action", async () => {
  mount();
  await screen.findByTestId("fund-page");
  expect(screen.queryByRole("button", { name: "More" })).toBeNull();
  expect(screen.queryByText("What if I sell some?")).toBeNull();
});
