import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import type { ComponentProps } from "react";
import type { GoldDashboardPage } from "./GoldDashboardPage";
import GoldDashboardRoute from "./GoldDashboardRoute";
import family from "./fixtures/gold_dashboard_family.json";
import staleDash from "./fixtures/gold_stale.json";
import bench from "./fixtures/gold_benchmark.json";

const state = vi.hoisted(() => ({ dash: null as unknown, benchmark: null as unknown }));
vi.mock("../assets-shared/hooks", () => ({ useAssetConsent: () => ({ status: "ready", data: { accepted: true } }) }));
vi.mock("./hooks", () => ({ useGoldDashboard: () => state.dash, useGoldBenchmark: () => state.benchmark }));
vi.mock("./GoldDashboardPage", () => ({
  GoldDashboardPage: (props: ComponentProps<typeof GoldDashboardPage>) => (
    <div>
      <div data-testid="slot">{props.benchmarkSlot}</div>
      <output data-testid="stale">{props.stale ? JSON.stringify(props.stale) : "none"}</output>
    </div>
  ),
}));
afterEach(cleanup);
const ui = <MemoryRouter><GoldDashboardRoute /></MemoryRouter>;
const ready = (data: unknown) => ({ status: "ready", data, retry: vi.fn() });

it("renders the benchmark card in the slot when holdings and returns exist", () => {
  state.dash = ready(family);
  state.benchmark = ready(bench);
  render(ui);
  expect(screen.getByTestId("slot")).toHaveTextContent("Gold itself");
  expect(screen.getByTestId("stale")).toHaveTextContent("none");
});

it.each([
  ["loading", { status: "loading", data: null, retry: vi.fn() }],
  ["error", { status: "error", data: null, retry: vi.fn() }],
])("leaves the slot empty while the benchmark is %s", (_n, b) => {
  state.dash = ready(family);
  state.benchmark = b;
  render(ui);
  expect(screen.getByTestId("slot")).toBeEmptyDOMElement();
});

it("leaves the slot empty with no holdings", () => {
  state.dash = ready({ ...family, holdings: [] });
  state.benchmark = ready(bench);
  render(ui);
  expect(screen.getByTestId("slot")).toBeEmptyDOMElement();
});

it("maps a stale payload into the stale prop", () => {
  state.dash = ready(staleDash);
  state.benchmark = ready(bench);
  render(ui);
  expect(screen.getByTestId("stale")).toHaveTextContent('"businessDays":4');
  expect(screen.getByTestId("stale")).toHaveTextContent('"asOf":"2026-09-30"');
});
