import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { AddGoldFlowProps } from "./AddGoldFlow";
import * as api from "./api";
import holding from "./fixtures/gold_holding_sgb.json";
import series from "./fixtures/sgb_series_search.json";
import error from "./fixtures/gold_error.json";
import consentNotice from "../assets-shared/consent_state.json";
import * as consentApi from "../assets-shared/api";
import AddGoldRoute, { toGoldHoldingInput } from "./AddGoldRoute";

const state = vi.hoisted(() => ({ accepted: true, status: "ready", flags: { gold: true }, props: null as AddGoldFlowProps | null }));
vi.mock("../../shell/scope/ScopeContext", () => ({ useScope: () => ({ members: [{ id: "member-a", name: "Asha" }], memberId: "member-a", flags: state.flags }) }));
vi.mock("../assets-shared/hooks", () => ({ useAssetConsent: () => ({ status: state.status, data: { ...consentNotice, accepted: state.accepted }, retry: vi.fn() }) }));
vi.mock("./hooks", () => ({ useSgbSeriesSearch: () => ({ status: "ready", data: series }) }));
vi.mock("./api", () => ({ addGoldHolding: vi.fn() }));
vi.mock("../assets-shared/api", () => ({ postAssetConsent: vi.fn(), onAssetConsentRequired: () => () => {} }));
vi.mock("./AddGoldFlow", () => ({ AddGoldFlow: (props: AddGoldFlowProps) => {
  state.props = props;
  return <><button onClick={() => props.onSave({ gold_type: "etf", member_id: "member-a", scheme_id: "scheme-a", scheme: { scheme_id: "scheme-a", name: "Example gold ETF", gram_factor: "0.01", nav: "100", nav_date: "2026-12-10" }, purchases: [{ date: "2026-12-01", units: "2.125", price: "100", amount: "212.50" }] })}>Save test</button><button onClick={props.onCancel}>Cancel test</button></>;
} }));
function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
const mount = () => render(<MemoryRouter initialEntries={["/portfolio/gold/add"]}><AddGoldRoute /><Location /></MemoryRouter>);
beforeEach(() => { state.accepted = true; state.status = "ready"; state.flags = { gold: true }; state.props = null; vi.mocked(api.addGoldHolding).mockResolvedValue({ ...holding, early_exit_date: null, holding: { ...holding.holding, gold_type: "sgb", status: "current" } }); });
afterEach(() => { cleanup(); vi.resetAllMocks(); });
it("uses household members, posts exact strings and returns to gold", async () => {
  mount();
  expect(state.props?.members).toEqual([{ id: "member-a", name: "Asha" }]);
  fireEvent.click(screen.getByText("Save test"));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio\/gold$/));
  expect(api.addGoldHolding).toHaveBeenCalledWith(expect.objectContaining({ gold_type: "etf", held_in: "demat", quantity: "2.125", amount_paid: "212.50", acquired_on: "2026-12-01" }));
});
it("shows save failures without navigating", async () => {
  vi.mocked(api.addGoldHolding).mockRejectedValue(new Error(error.detail));
  mount(); fireEvent.click(screen.getByText("Save test"));
  // The error now travels to the flow (which renders it) instead of a separate alert in the route.
  await waitFor(() => expect(state.props?.error).toBe(error.detail));
  expect(screen.getByTestId("location")).toHaveTextContent("/portfolio/gold/add");
});
it("gates the flow on consent and posts agreement", async () => {
  state.accepted = false; mount();
  expect(screen.queryByText("Save test")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("checkbox")); fireEvent.click(screen.getByRole("button", { name: "Agree and continue" }));
  await waitFor(() => expect(consentApi.postAssetConsent).toHaveBeenCalled());
});
it("does not expose the flow during consent loading or with gold disabled", () => {
  state.status = "loading"; const view = mount(); expect(screen.queryByText("Save test")).not.toBeInTheDocument();
  view.unmount(); state.flags.gold = false; mount(); expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio$/);
});
it("wires cancel and the hook-backed series search", async () => {
  mount();
  let result: ReturnType<NonNullable<AddGoldFlowProps["onSearchSgb"]>> | undefined;
  act(() => { result = state.props?.onSearchSgb?.("SGB"); });
  await expect(result).resolves.toEqual(series);
  fireEvent.click(screen.getByText("Cancel test")); expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio\/gold$/);
});
it("does not collapse multiple purchases or invent a total for per-gram SGB prices", () => {
  expect(toGoldHoldingInput({ gold_type: "sgb", grams: "20", purchase_price: "4639", purchase_date: "2020-04-28" }, null)).toBeNull();
  expect(toGoldHoldingInput({ gold_type: "etf", purchases: [{ date: "2026-01-01", units: "1", price: "1", amount: "1" }, { date: "2026-02-01", units: "1", price: "2", amount: "2" }] }, null)).toBeNull();
});
it("maps physical gold without replacing unknown cost with zero", () => {
  expect(toGoldHoldingInput({ gold_type: "physical" }, { member_id: "member-a", name: "Coin", gross_weight_g: "8.125", purity_code: "24k", form: "coin", acquired_on: "2026-01-01", acquired_on_precision: "day", cost_basis_kind: "unknown", amount: null })).toMatchObject({ quantity: "8.125", amount_paid: null, cost_basis_kind: "unknown" });
});

it.each(["etf", "fund"])("maps %s to its required holding location", gold_type => {
  expect(toGoldHoldingInput({ gold_type, member_id: "member-a", held_in: "locker_home", scheme_id: "scheme-a", purchases: [{ date: "2026-01-01", units: "1.125", price: "100", amount: "112.50" }] }, null)).toMatchObject({ gold_type, held_in: gold_type === "etf" ? "demat" : "mf_folio", amount_paid: "112.50" });
});
it("maps an SGB total supplied as a decimal string without using its unit price", () => {
  expect(toGoldHoldingInput({ gold_type: "sgb", member_id: "member-a", sgb_series_id: "series-a", grams: "20", purchase_price: "4639", purchase_date: "2020-04-28", totals: { units: "20", average_price: "4639", amount: "92780" } }, null)).toMatchObject({ quantity: "20", amount_paid: "92780.00", sgb_series_id: "series-a" });
});
