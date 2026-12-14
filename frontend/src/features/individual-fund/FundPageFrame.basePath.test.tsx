import { screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { buildRegistry } from "@/shell/registry/buildRegistry";
import { renderInShell } from "@/shell/testing";
import { FundPageFrame } from "./FundPageFrame";
import { fixture, IDS } from "./fixtures";
import type { FundPageMode, SummaryResponse } from "./types";

const routes = buildRegistry().map(route =>
  route.id === "explore" || route.id === "explore-fund"
    ? { ...route, status: "live" as const }
    : route,
);

const api = vi.hoisted(() => ({ summary: vi.fn() }));
vi.mock("./api", () => ({ fundPageApi: api }));

beforeEach(() => {
  vi.clearAllMocks();
  api.summary.mockResolvedValue(fixture<SummaryResponse>("summary_family"));
});

it.each<FundPageMode>(["portfolio", "explore"])("%s uses basePath for every fund section", async mode => {
  const basePath = `/frame/funds/${IDS.scheme}`;
  renderInShell(
    <FundPageFrame schemeId={IDS.scheme} mode={mode} basePath={basePath} tab="insights">
      {() => <p>page body</p>}
    </FundPageFrame>,
    { routes, path: `${basePath}/insights` },
  );
  const tabs = within(await screen.findByRole("navigation", { name: "Fund sections" }));
  expect(tabs.getAllByRole("link")).toHaveLength(3);
  expect(tabs.getByRole("link", { name: "Overview" })).toHaveAttribute("href", basePath);
  expect(tabs.getByRole("link", { name: "Overlap" })).toHaveAttribute("href", `${basePath}/overlap`);
  expect(tabs.getByRole("link", { name: "Insights" })).toHaveAttribute("href", `${basePath}/insights`);
  const crumb = within(screen.getByRole("navigation", { name: "Breadcrumb" }));
  expect(crumb.getByRole("link", { name: "Alpha Flexi Cap Fund - Direct Plan" })).toHaveAttribute("href", basePath);
});

it("explore_defaults_to_its_fund_path", async () => {
  renderInShell(
    <FundPageFrame schemeId={IDS.scheme} mode="explore" tab="overview">
      {() => <p>page body</p>}
    </FundPageFrame>,
    { routes },
  );
  const tabs = within(await screen.findByRole("navigation", { name: "Fund sections" }));
  expect(tabs.getByRole("link", { name: "Overview" })).toHaveAttribute("href", `/explore/funds/${IDS.scheme}`);
});

it("explore_unknown_fund_returns_to_explore", async () => {
  api.summary.mockRejectedValue(new ApiError(404, "Scheme not found."));
  renderInShell(
    <FundPageFrame schemeId={IDS.scheme} mode="explore" tab="overview">
      {() => <p>page body</p>}
    </FundPageFrame>,
    { routes },
  );
  await screen.findByRole("heading", { name: "Fund not found" });
  expect(screen.getByRole("link", { name: "Back to Explore" })).toHaveAttribute("href", "/explore");
  expect(screen.queryByText(/in your portfolio/)).toBeNull();
});
