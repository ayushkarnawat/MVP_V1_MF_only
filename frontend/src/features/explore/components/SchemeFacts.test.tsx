import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatRupees } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import * as api from "../api";
import golden from "../fixtures/scheme_details.json";
import { schemeDetailsSchema } from "../types";
import { exploreSchemeFactsCopy as copy } from "../exploreCopy";
import { SchemeFacts } from "./SchemeFacts";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function ready() {
  const value = checked(schemeDetailsSchema, structuredClone(golden));
  if (value.facts.status !== "ready") throw new Error("Expected ready facts golden");
  return { ...value, facts: value.facts };
}
const ID = golden.scheme_id;
afterEach(() => vi.restoreAllMocks());
async function mount(value: unknown = structuredClone(golden)) {
  const data = checked(schemeDetailsSchema, value);
  const spy = vi.spyOn(api, "getSchemeDetails").mockResolvedValue(data);
  const view = renderInShell(<SchemeFacts schemeId={ID} />);
  if (data.facts.status === "ready") await screen.findAllByTestId("ex-facts-row");
  else await screen.findByTestId("ex-facts-unavailable");
  await screen.findByTestId("ex-facts-card");
  return { ...view, spy };
}
it("D1 requests scheme details with an abort signal", async () => {
  const { spy } = await mount(); expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
});
it("D2 shows the title, source and date with six ordered fact rows", async () => {
  await mount(); const card = screen.getByTestId("ex-facts-card");
  expect(within(card).getByText(copy.title)).toBeInTheDocument();
  expect(screen.getByTestId("ex-facts-source").textContent).toBe(copy.sourceKinds.sid);
  expect(screen.getByTestId("ex-facts-asof").textContent).toBe(fill(copy.asOf, { date: formatDate(golden.facts.facts_as_of) }));
  const rows = screen.getAllByTestId("ex-facts-row"); expect(rows.map(row => row.dataset.key)).toEqual(["launch", "benchmark", "minimum", "lock_in", "redemption", "objective"]);
  for (const [index, label] of Object.values(copy.rows).entries()) expect(within(rows[index]).getByText(label)).toBeInTheDocument();
});
it("D3 formats the facts and preserves unknown lock-in as a dash", async () => {
  await mount(); expect(screen.getAllByTestId("ex-facts-row").map(row => within(row).getByTestId("ex-facts-value").textContent)).toEqual([
    formatDate(golden.facts.launch_date.value), golden.facts.benchmark_name.value,
    fill(copy.minimumValue, { lumpsum: formatRupees(golden.facts.min_lumpsum.value), sip: formatRupees(golden.facts.min_sip.value) }),
    "—", fill(copy.redemptionDays, { n: golden.facts.redemption_days.value }), golden.facts.objective.value,
  ]);
});
it("D4 distinguishes no lock-in from a known number of months", async () => {
  for (const n of [0, 36]) {
    const value = ready(); value.facts.lock_in_months = { state: "known", value: n }; const view = await mount(value);
    const row = screen.getAllByTestId("ex-facts-row").find(row => row.dataset.key === "lock_in")!;
    expect(within(row).getByTestId("ex-facts-value").textContent).toBe(n === 0 ? copy.lockInNone : fill(copy.lockInMonths, { n })); view.unmount();
  }
});
it("D5 shows every unknown fact as a dash rather than zero", async () => {
  const value = ready();
  for (const key of ["launch_date", "benchmark_name", "min_lumpsum", "min_sip", "lock_in_months", "redemption_days", "objective", "exit_load", "riskometer"] as const) value.facts[key] = { state: "unknown", value: null };
  await mount(value);
  for (const row of screen.getAllByTestId("ex-facts-row")) expect(within(row).getByTestId("ex-facts-value").textContent).toBe("—");
});
it("D6 names KIM and factsheet sources and omits an absent source", async () => {
  for (const kind of ["kim", "factsheet", null] as const) {
    const value = ready(); value.facts.latest_source = kind ? { kind, month: golden.facts.latest_source.month } : null;
    const view = await mount(value);
    if (kind) expect(screen.getByTestId("ex-facts-source").textContent).toBe(copy.sourceKinds[kind]);
    else expect(screen.queryByTestId("ex-facts-source")).not.toBeInTheDocument(); view.unmount();
  }
});
it("D7 omits document links and the riskometer row", async () => {
  await mount(); const card = screen.getByTestId("ex-facts-card");
  expect(card).not.toHaveTextContent("Documents"); expect(card).not.toHaveTextContent("SID · KIM · Factsheet");
  expect(card.querySelector('[data-key="riskometer"]')).toBeNull(); expect(card).not.toHaveTextContent(/riskometer/i);
  expect(within(card).queryByRole("link")).not.toBeInTheDocument();
});
it("D8 explains both missing disclosure reasons while retaining taxation", async () => {
  for (const reason of ["no_source", "nothing_extracted"] as const) {
    const value = checked(schemeDetailsSchema, structuredClone(golden)); value.facts = { status: "unavailable", reason };
    const view = await mount(value); expect(screen.getByTestId("ex-facts-unavailable").textContent).toBe(copy.factsReasons[reason]);
    expect(screen.queryByTestId("ex-facts-exit")).not.toBeInTheDocument(); expect(screen.getByTestId("ex-facts-tax")).toBeInTheDocument(); view.unmount();
  }
});
it("D9 isolates loading and failure, retries, refetches and hides scores", async () => {
  const spy = vi.spyOn(api, "getSchemeDetails").mockImplementation(() => new Promise(() => {}));
  const view = renderInShell(<><SchemeFacts schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-facts-loading")).toBeInTheDocument(); expect(screen.getByTestId("sibling")).toBeInTheDocument();
  expect(view.container.querySelector("figure")).toBeNull(); expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]); view.unmount();
  spy.mockRejectedValue(new ApiError(500, "x"));
  const failed = renderInShell(<><SchemeFacts schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-facts-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(failed.container.querySelector("figure")).toBeNull();
  const calls = spy.mock.calls.length; spy.mockResolvedValue(checked(schemeDetailsSchema, structuredClone(golden)));
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await waitFor(() => expect(spy).toHaveBeenCalledTimes(calls + 1)); await screen.findAllByTestId("ex-facts-row");
  const nextId = "00000000-0000-0000-0000-0000000004a2"; failed.rerender(<SchemeFacts schemeId={nextId} />);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith(nextId, expect.any(AbortSignal)));
  await screen.findAllByTestId("ex-facts-row");
  const card = await screen.findByTestId("ex-facts-card"); expect(card).not.toHaveTextContent(/\b(score|rank)\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const element of card.querySelectorAll("[data-tone]")) expect(element.textContent).toMatch(/[+\-▲▼=≠]/);
});
