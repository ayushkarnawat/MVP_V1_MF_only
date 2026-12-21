import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import { initialsOf } from "@/features/individual-fund/fundFormat";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import * as api from "../api";
import golden from "../fixtures/manager.json";
import { managerSchema } from "../types";
import { exploreCopy, exploreManagerCopy as copy } from "../exploreCopy";
import { monthLabel } from "./MonthPicker";
import { ManagerCard } from "./ManagerCard";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function ready() {
  const value = checked(managerSchema, structuredClone(golden));
  if (value.status !== "ready") throw new Error("Expected ready manager golden");
  return value;
}
const ID = golden.scheme_id;
const AMC = "Meridian Mutual Fund";
afterEach(() => vi.restoreAllMocks());
async function mount(value: unknown = structuredClone(golden), amcName: string | null = AMC) {
  const data = checked(managerSchema, value);
  const spy = vi.spyOn(api, "getFundManager").mockResolvedValue(data);
  const view = renderInShell(<ManagerCard schemeId={ID} amcName={amcName} />);
  if (data.status === "ready") await screen.findAllByTestId("ex-mgr-person");
  else await screen.findByTestId("ex-mgr-unavailable");
  await screen.findByTestId("ex-mgr-card");
  return { ...view, spy };
}
it("G1 requests the fund manager with an abort signal", async () => {
  const { spy } = await mount(); expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
});
it("G2 keeps the two managers in API order with headings, initials, source month and optional AMC", async () => {
  const view = await mount();
  const people = screen.getAllByTestId("ex-mgr-person"); expect(people).toHaveLength(2);
  for (const [index, manager] of ready().managers.entries()) {
    const person = within(people[index]);
    expect(person.getByTestId("ex-mgr-name").textContent).toBe(manager.name);
    expect(person.getByRole("heading", { name: (n: string) => n === manager.name })).toBeInTheDocument();
    expect(person.getByTestId("ex-mgr-initials").textContent).toBe(initialsOf(manager.name));
    expect(person.getByTestId("ex-mgr-source").textContent).toBe(fill(copy.source, { month: monthLabel(golden.reference_period) }));
    expect(person.getByTestId("ex-mgr-role").textContent).toBe(fill(copy.roleLine, { role: manager.role!, amc: AMC }));
  }
  view.unmount(); await mount(structuredClone(golden), null);
  expect(within(screen.getAllByTestId("ex-mgr-person")[0]).getByTestId("ex-mgr-role").textContent).toBe(golden.managers[0].role);
});
it("G3 shows ordered tenure, other fund count, unavailable experience and dated qualifications", async () => {
  await mount();
  const rows = within(screen.getAllByTestId("ex-mgr-person")[0]).getAllByTestId("ex-mgr-fact");
  expect(rows.map(row => row.dataset.key)).toEqual(["since", "others", "experience", "education"]);
  for (const [index, label] of Object.values(copy.facts).entries()) expect(within(rows[index]).getByText(label)).toBeInTheDocument();
  const manager = golden.managers[0];
  expect(rows.map(row => within(row).getByTestId("ex-mgr-fact-value").textContent)).toEqual([
    fill(copy.sinceValue, { month: monthLabel(manager.managing_since), years: manager.tenure_years }),
    String(manager.other_funds_count), copy.dataUnavailable, manager.qualifications,
  ]);
  expect(within(rows[3]).getByTestId("ex-mgr-fact-note").textContent).toBe(fill(copy.qualificationsAsOf, { date: formatDate(manager.qualifications_as_of) }));
});
it("G4 explains both missing qualifications reasons without a date note", async () => {
  for (const reason of ["not_in_factsheet", "no_source"] as const) {
    const value = ready(); value.managers[1].qualifications_reason = reason;
    const view = await mount(value);
    const row = within(screen.getAllByTestId("ex-mgr-person")[1]).getAllByTestId("ex-mgr-fact").find(row => row.dataset.key === "education")!;
    expect(within(row).getByTestId("ex-mgr-fact-value").textContent).toBe(copy.dataUnavailable);
    expect(within(row).queryByTestId("ex-mgr-fact-note")).not.toBeInTheDocument(); view.unmount();
  }
});
it("G5 shows unknown tenure as a dash", async () => {
  const value = ready(); Object.assign(value.managers[0], { managing_since: null, tenure_years: null }); await mount(value);
  const row = within(screen.getAllByTestId("ex-mgr-person")[0]).getAllByTestId("ex-mgr-fact")[0];
  expect(within(row).getByTestId("ex-mgr-fact-value").textContent).toBe("—");
});
it("G6 shows no photo, biography, social promise or links", async () => {
  await mount(); const card = screen.getByTestId("ex-mgr-card");
  expect(card.querySelector("img")).toBeNull(); expect(within(card).queryByRole("link")).not.toBeInTheDocument();
  expect(card).not.toHaveTextContent(/linkedin|photo|bio/i);
});
it("G7 states that manager details are missing", async () => {
  const value: Record<string, unknown> = structuredClone(golden);
  for (const key of Object.keys(value)) delete value[key];
  Object.assign(value, { status: "unavailable", reason: "no_manager_data" }); await mount(value);
  expect(screen.getByTestId("ex-mgr-unavailable").textContent).toBe(exploreCopy.states.managerMissing);
  expect(screen.queryByTestId("ex-mgr-person")).not.toBeInTheDocument();
});
it("G8 isolates pending and failed requests, retries, refetches and hides scores", async () => {
  const spy = vi.spyOn(api, "getFundManager").mockImplementation(() => new Promise(() => {}));
  const view = renderInShell(<><ManagerCard schemeId={ID} amcName={AMC} /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-mgr-loading")).toBeInTheDocument(); expect(screen.getByTestId("sibling")).toBeInTheDocument();
  expect(view.container.querySelector("figure")).toBeNull(); expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]); view.unmount();
  spy.mockRejectedValue(new ApiError(500, "x"));
  const failed = renderInShell(<><ManagerCard schemeId={ID} amcName={AMC} /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-mgr-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(failed.container.querySelector("figure")).toBeNull();
  const calls = spy.mock.calls.length; spy.mockResolvedValue(checked(managerSchema, structuredClone(golden)));
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await waitFor(() => expect(spy).toHaveBeenCalledTimes(calls + 1)); await screen.findAllByTestId("ex-mgr-person");
  const nextId = golden.managers[0].track_record[1].scheme_id;
  failed.rerender(<ManagerCard schemeId={nextId} amcName={AMC} />);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith(nextId, expect.any(AbortSignal)));
  await screen.findAllByTestId("ex-mgr-person");
  const card = await screen.findByTestId("ex-mgr-card"); expect(card).not.toHaveTextContent(/\b(score|rank)\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const element of card.querySelectorAll("[data-tone]")) expect(element.textContent).toMatch(/[+\-▲▼=≠]/);
});
