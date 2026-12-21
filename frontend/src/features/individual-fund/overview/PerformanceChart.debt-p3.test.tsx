import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { corporatePerformance, giltPerformance, liquidPerformance } from "../fixtures/debtP3";
import { PerformanceChart } from "./PerformanceChart";

interface ChartSeries { key: string; values: number[]; visible?: boolean }
const chart = vi.hoisted(() => ({ series: [] as ChartSeries[] }));
vi.mock("@/components/ui/charts", () => ({
  LineAreaChart: ({ series }: { series: ChartSeries[] }) => {
    chart.series = series;
    return <div data-testid="debt-chart" />;
  },
}));
const api = vi.hoisted(() => ({ performance: vi.fn(), categorySeries: vi.fn(), returns: vi.fn(), categoryReturns: vi.fn() }));
vi.mock("../api", () => ({ fundPageApi: api }));
afterEach(cleanup);
beforeEach(() => {
  vi.clearAllMocks();
  chart.series = [];
  api.performance.mockResolvedValue(structuredClone(corporatePerformance));
  api.categorySeries.mockResolvedValue({ status: "unavailable", reason: "peers_unavailable" });
  api.returns.mockResolvedValue({ status: "unavailable", reason: "no_history" });
  api.categoryReturns.mockResolvedValue({ status: "unavailable", reason: "peers_unavailable" });
});

function show(schemeId = corporatePerformance.scheme_id) {
  return render(<PerformanceChart schemeId={schemeId} fundName="Invented Corporate Bond Fund" />);
}

describe("PerformanceChart debt", () => {
  it("draws the peer line and legend with count and 'not an index' chip", async () => {
    show();
    const legend = await screen.findByTestId("debt-peer-legend");
    expect(legend).toHaveTextContent(corporatePerformance.peer_median!.label);
    expect(within(legend).getByText("not an index")).toBeVisible();
    expect(chart.series.some(series => series.key === "peer_median" && series.visible !== false)).toBe(true);
    expect(chart.series.find(series => series.key === "peer_median")?.values).toEqual(
      corporatePerformance.peer_median!.points.map(point => Number(point.pct)),
    );
  });

  it("shows the small-group chip for 6 to 9", async () => {
    api.performance.mockResolvedValue(structuredClone(liquidPerformance));
    show(liquidPerformance.scheme_id);
    expect(await screen.findByTestId("debt-peer-small-chip")).toHaveTextContent("Small peer group");
    expect(screen.getByTestId("debt-peer-legend")).toHaveTextContent(liquidPerformance.peer_median!.label);
    expect(chart.series.some(series => series.key === "peer_median")).toBe(true);
  });

  it("shows the printed returns table", async () => {
    show();
    // FP:2 fixes the table layout; the committed samples contain no printed-return values.
    const table = await screen.findByTestId("debt-printed-returns");
    for (const name of ["1Y", "3Y", "5Y"]) {
      expect(within(table).getByRole("columnheader", { name })).toBeVisible();
    }
    expect(within(table).getByRole("rowheader", { name: "This fund" })).toBeVisible();
    expect(within(table).getByRole("rowheader", { name: "Peer median" })).toBeVisible();
  });

  it("hides the line below the minimum", async () => {
    const view = show();
    await screen.findByTestId("debt-peer-legend");
    expect(chart.series.some(series => series.key === "peer_median")).toBe(true);
    api.performance.mockResolvedValue(structuredClone(giltPerformance));
    view.rerender(<PerformanceChart schemeId={giltPerformance.scheme_id} fundName="Invented Gilt Fund" />);
    await screen.findByText("Invented Gilt Fund");
    await screen.findByTestId("debt-chart");
    await waitFor(() => expect(screen.queryByTestId("debt-peer-legend")).not.toBeInTheDocument());
    expect(screen.queryByTestId("debt-peer-small-chip")).not.toBeInTheDocument();
    expect(chart.series.some(series => series.key === "peer_median")).toBe(false);
  });
});
