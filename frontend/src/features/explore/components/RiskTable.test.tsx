import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import * as api from "../api";
import golden from "../fixtures/risk.json";
import { riskSchema, type Metric } from "../types";
import { exploreRiskCopy as copy, exploreTermTipCopy } from "../exploreCopy";
import { exploreTerms } from "../exploreTerms";
import { formatRatio } from "../exploreFormat";
import { RiskTable } from "./RiskTable";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function ready() {
  const value = checked(riskSchema, structuredClone(golden));
  if (value.status !== "ready") throw new Error("Expected ready risk golden");
  return value;
}
const ID = golden.scheme_id;
afterEach(() => vi.restoreAllMocks());
async function mount(value: unknown = structuredClone(golden), planLabel: string | null = "Direct") {
  const data = checked(riskSchema, value);
  const spy = vi.spyOn(api, "getFundRisk").mockResolvedValue(data);
  const view = renderInShell(<RiskTable schemeId={ID} planLabel={planLabel} />);
  if (data.status === "ready") await screen.findAllByTestId("ex-risk-metric");
  else await screen.findByTestId("ex-risk-unavailable");
  await screen.findByTestId("ex-risk-card");
  return { ...view, spy };
}
const metricValue = (metric: Pick<Metric, "key" | "unit" | "value">) => metric.unit === "ratio"
  ? formatRatio(metric.value)
  : formatPercent(metric.value, { digits: metric.key === "up_capture" || metric.key === "down_capture" ? 0 : 1 });

it("R1 requests this fund with an abort signal", async () => {
  const { spy } = await mount();
  expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
});
it("R2 keeps all ten API metrics, labels, hints and exact term tips in order", async () => {
  await mount();
  const rows = screen.getAllByTestId("ex-risk-metric");
  expect(rows).toHaveLength(10);
  expect(rows.map(row => row.dataset.key)).toEqual(ready().metrics.map(metric => metric.key));
  for (const [index, metric] of ready().metrics.entries()) {
    const row = within(rows[index]);
    const label = row.getByText(copy.metricLabels[metric.key]);
    expect(row.getByTestId("ex-risk-metric-hint").textContent).toBe(copy.metricHints[metric.key]);
    const tip = row.getByTestId("ex-risk-term");
    expect(tip).toHaveAttribute("data-term", metric.key);
    expect(label.compareDocumentPosition(tip) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    fireEvent.click(row.getByRole("button", { name: (n: string) => n === fill(exploreTermTipCopy.open, { label: copy.metricLabels[metric.key] }) }));
    expect(within(await screen.findByRole("dialog")).getAllByText(exploreTerms[metric.key])).toHaveLength(1);
    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  }
});
it("R3 formats percent and ratio values with their prescribed precision and signs", async () => {
  await mount();
  screen.getAllByTestId("ex-risk-metric").forEach((row, index) => {
    expect(within(row).getByTestId("ex-risk-metric-value").textContent).toBe(metricValue(ready().metrics[index]));
  });
});
it("R4 uses percentile placement for directional metrics and medians for neutral ones", async () => {
  await mount();
  screen.getAllByTestId("ex-risk-metric").forEach((row, index) => {
    const metric = ready().metrics[index];
    expect(within(row).getByTestId("ex-risk-metric-placement").textContent).toBe(metric.better === "none"
      ? fill(copy.placementMedian, { median: formatRatio(metric.category_median) })
      : fill(copy.placementBetter, { pct: formatPercent(metric.placement!.pct, { digits: 0 }) }));
    if (metric.better === "none") expect(row).not.toHaveTextContent("Better than");
  });
});
it("R5 states each missing placement reason", async () => {
  for (const reason of Object.keys(copy.placementReasons) as (keyof typeof copy.placementReasons)[]) {
    const value = ready();
    Object.assign(value.metrics[0], { placement: null, placement_reason: reason });
    const view = await mount(value);
    expect(within(screen.getAllByTestId("ex-risk-metric")[0]).getByTestId("ex-risk-metric-placement").textContent).toBe(copy.placementReasons[reason]);
    view.unmount();
  }
});
it("R6 shows a dash and each missing metric reason without a placement", async () => {
  for (const reason of Object.keys(copy.metricReasons) as (keyof typeof copy.metricReasons)[]) {
    const value = ready();
    Object.assign(value.metrics[0], { value: null, reason, placement: null });
    const view = await mount(value);
    const row = within(screen.getAllByTestId("ex-risk-metric")[0]);
    expect(row.getByTestId("ex-risk-metric-value").textContent).toBe("—");
    expect(row.getByTestId("ex-risk-metric-reason").textContent).toBe(copy.metricReasons[reason]);
    expect(row.queryByTestId("ex-risk-metric-placement")).not.toBeInTheDocument();
    view.unmount();
  }
});
it("R7 explains small and unranked peer groups and omits the normal flag", async () => {
  const view = await mount();
  expect(screen.getByTestId("ex-risk-small-group").textContent).toBe(fill(copy.smallPeerGroup, { n: ready().peers.ranked }));
  view.unmount();
  for (const flag of ["none", "not_ranked"] as const) {
    const value = ready(); value.peers.flag = flag;
    const next = await mount(value);
    if (flag === "none") expect(screen.queryByTestId("ex-risk-small-group")).not.toBeInTheDocument();
    else expect(screen.getByTestId("ex-risk-small-group").textContent).toBe(copy.notRanked);
    next.unmount();
  }
});
it("R8 labels provisional windows and omits the label for a ready window", async () => {
  const view = await mount();
  expect(screen.queryByTestId("ex-risk-provisional")).not.toBeInTheDocument(); view.unmount();
  const value = ready(); Object.assign(value.window, { months_used: 30, state: "provisional" });
  await mount(value);
  expect(screen.getByTestId("ex-risk-provisional").textContent).toBe(fill(copy.provisional, { used: 30, months: 36 }));
});
for (const [code, reason] of [["R9", "history_under_24_months"], ["R10", "metrics_not_ready"]] as const) {
  it(`${code} explains ${reason} without showing risk figures`, async () => {
    const value: Record<string, unknown> = structuredClone(golden);
    for (const key of Object.keys(value)) delete value[key];
    Object.assign(value, { status: "unavailable", reason });
    await mount(value);
    expect(screen.getByTestId("ex-risk-unavailable").textContent).toBe(copy.unavailable[reason]);
    for (const id of ["ex-risk-metric", "ex-risk-valuation", "ex-risk-peers"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
  });
}
it("R11 identifies a Growth twin only when the API says it is used", async () => {
  const view = await mount(); expect(screen.queryByTestId("ex-risk-twin")).not.toBeInTheDocument(); view.unmount();
  const value = ready(); value.idcw_growth_twin = true; await mount(value);
  expect(screen.getByTestId("ex-risk-twin").textContent).toBe(copy.growthTwin);
});
it("R12 shows this fund then five peers in API order, with nulls as dashes and optional plan", async () => {
  const view = await mount();
  expect(screen.getByText(copy.peersTitle)).toBeInTheDocument();
  expect(screen.getByText(fill(copy.peersSub, { plan: "Direct" }))).toBeInTheDocument();
  const table = screen.getByTestId("ex-risk-peers"); expect(table.tagName).toBe("TABLE");
  for (const name of Object.values(copy.peersColumns)) expect(within(table).getByRole("columnheader", { name: (n: string) => n === name })).toBeInTheDocument();
  const rows = within(table).getAllByTestId("ex-risk-peer-row");
  expect(rows).toHaveLength(6); expect(rows[0]).toHaveAttribute("data-self", "true");
  expect(rows[0]).toHaveTextContent(copy.thisFund);
  const keys = ["volatility_3y", "sharpe_3y", "max_drawdown_3y"] as const;
  const self = ready().metrics;
  expect(within(rows[0]).getAllByRole("cell").slice(-3).map(cell => cell.textContent)).toEqual(keys.map(key => metricValue(self.find(metric => metric.key === key)!)));
  ready().against_peers.forEach((peer, index) => {
    expect(rows[index + 1]).toHaveTextContent(peer.name);
    expect(within(rows[index + 1]).getAllByRole("cell").slice(-3).map(cell => cell.textContent)).toEqual([
      formatPercent(peer.volatility_3y, { digits: 1 }), formatRatio(peer.sharpe_3y), formatPercent(peer.max_drawdown_3y, { digits: 1 }),
    ]);
  });
  view.unmount(); await mount(structuredClone(golden), null);
  expect(screen.getByText(copy.peersSubNoPlan)).toBeInTheDocument();
});
it("R13 omits unsupported yield, peer links and rank columns", async () => {
  await mount();
  expect(screen.getByTestId("ex-risk-card")).not.toHaveTextContent("Dividend yield");
  const table = screen.getByTestId("ex-risk-peers");
  expect(within(table).queryByRole("link")).not.toBeInTheDocument();
  expect(within(table).getAllByRole("columnheader")).toHaveLength(4);
  expect(table).not.toHaveTextContent(/\brank\b/i);
});
it("R14 isolates loading and failure, retries, refetches a changed fund and hides scores", async () => {
  const spy = vi.spyOn(api, "getFundRisk").mockImplementation(() => new Promise(() => {}));
  const view = renderInShell(<><RiskTable schemeId={ID} planLabel="Direct" /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-risk-loading")).toBeInTheDocument();
  expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(view.container.querySelector("figure")).toBeNull();
  expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]); view.unmount();
  spy.mockRejectedValue(new ApiError(500, "x"));
  const failed = renderInShell(<><RiskTable schemeId={ID} planLabel="Direct" /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-risk-error");
  expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(failed.container.querySelector("figure")).toBeNull();
  const calls = spy.mock.calls.length; spy.mockResolvedValue(checked(riskSchema, structuredClone(golden)));
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await waitFor(() => expect(spy).toHaveBeenCalledTimes(calls + 1));
  await screen.findAllByTestId("ex-risk-metric-value");
  failed.rerender(<RiskTable schemeId={golden.against_peers[0].scheme_id} planLabel="Direct" />);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith(golden.against_peers[0].scheme_id, expect.any(AbortSignal)));
  await screen.findAllByTestId("ex-risk-metric");
  const card = await screen.findByTestId("ex-risk-card");
  expect(card).not.toHaveTextContent(/\b(score|rank)\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const element of card.querySelectorAll("[data-tone]")) expect(element.textContent).toMatch(/[+\-▲▼=≠]/);
});
