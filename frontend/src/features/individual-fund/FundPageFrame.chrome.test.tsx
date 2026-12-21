import { screen } from "@testing-library/react";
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
function mount(chrome?: "full" | "none") {
  return renderInShell(
    <FundPageFrame schemeId={IDS.scheme} mode="explore" basePath={basePath} tab="overview" chrome={chrome}
      aboveTabs={() => <p data-testid="above">above</p>}>
      {() => <p data-testid="body">body</p>}
    </FundPageFrame>,
    { routes, path: basePath },
  );
}
it("chrome_none_hides_frame_header_and_tabs_but_keeps_breadcrumb_and_children", async () => {
  mount("none");
  await screen.findByTestId("body");
  expect(screen.queryByTestId("fund-header")).toBeNull();
  expect(screen.queryByRole("heading", { level: 1 })).toBeNull();
  expect(screen.queryByRole("navigation", { name: "Fund sections" })).toBeNull();
  expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toBeInTheDocument();
  expect(screen.getByTestId("above")).toBeInTheDocument();
});
it("default_chrome_still_renders_header_and_tabs", async () => {
  mount();
  await screen.findByTestId("body");
  expect(screen.getByTestId("fund-header")).toBeInTheDocument();
  expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Fund sections" })).toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toBeInTheDocument();
});
