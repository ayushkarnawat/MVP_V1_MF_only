import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { ReactNode } from "react";
import type { AddGoldFlowProps } from "./AddGoldFlow";
import type { LockerListProps } from "./LockerList";
import type { PhysicalGoldStepProps } from "./PhysicalGoldStep";
import type { QuickCaptureProps } from "./QuickCapture";
import { roundToPaise } from "../../lib/decimal";
import { ApiError } from "../../lib/apiClient";
import * as api from "./api";
import holding from "./fixtures/gold_holding_physical.json";
import series from "./fixtures/sgb_series_search.json";
import prompt from "./fixtures/gold_rough_prompt.json";
import locker from "./fixtures/gold_locker_rows.json";
import AddGoldRoute, { multiplyGoldDecimals, toGoldHoldingInput } from "./AddGoldRoute";

const state = vi.hoisted(() => ({ flow: null as AddGoldFlowProps | null, physical: null as PhysicalGoldStepProps | null, locker: null as LockerListProps | null, capture: null as QuickCaptureProps | null }));
vi.mock("../../shell/scope/ScopeContext", () => ({ useScope: () => ({ members: [{ id: "member-a", name: "Asha" }, { id: "member-b", name: "Dev" }], memberId: "member-a", flags: { gold: true } }) }));
vi.mock("../assets-shared/ConsentGate", () => ({ ConsentGate: ({ children }: { children: ReactNode }) => children }));
vi.mock("./hooks", () => ({ useSgbSeriesSearch: () => ({ status: "ready", data: series }) }));
vi.mock("./api", () => ({ addGoldHolding: vi.fn(), searchGoldSchemes: vi.fn(), quickCaptureGold: vi.fn(), getGoldRoughPrompts: vi.fn(), refineGoldRoughEntry: vi.fn(), saveGoldLocker: vi.fn() }));
vi.mock("./AddGoldFlow", () => ({ AddGoldFlow: (props: AddGoldFlowProps) => { state.flow = props; return <>{props.error && <p role="alert">{props.error}</p>}{props.physicalStep}</>; } }));
vi.mock("./PhysicalGoldStep", () => ({ PhysicalGoldStep: (props: PhysicalGoldStepProps) => { state.physical = props; return null; } }));
vi.mock("./LockerList", () => ({ LockerList: (props: LockerListProps) => { state.locker = props; return null; } }));
vi.mock("./QuickCapture", () => ({ QuickCapture: (props: QuickCaptureProps) => { state.capture = props; return null; } }));
function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
const mount = () => render(<MemoryRouter initialEntries={["/portfolio/gold/add"]}><AddGoldRoute /><Location /></MemoryRouter>);
const physical = { member_id: "member-a", name: "Coin", gross_weight_g: "8.125", purity_code: "24k", form: "coin", acquired_on: "2026-01-01", acquired_on_precision: "day", cost_basis_kind: "purchase", amount: "100000.25" };
beforeEach(() => {
  state.flow = null; state.physical = null; state.locker = null; state.capture = null;
  vi.mocked(api.addGoldHolding).mockResolvedValue({ ...holding, early_exit_date: null, holding: { ...holding.holding, gold_type: "physical", status: "current" } });
  vi.mocked(api.quickCaptureGold).mockResolvedValue({ ...holding, early_exit_date: null, holding: { ...holding.holding, gold_type: "physical", status: "current" } });
  vi.mocked(api.getGoldRoughPrompts).mockResolvedValue({ prompts: [] });
  vi.mocked(api.refineGoldRoughEntry).mockResolvedValue({ prompts: [] });
  vi.mocked(api.saveGoldLocker).mockResolvedValue({ holdings: [] });
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });
it("multiplies SGB decimals exactly and rejects invalid input", () => {
  expect(multiplyGoldDecimals("9007199254740993.01", "1.125")).toBe("10133099161583617.13625");
  expect(multiplyGoldDecimals("0.10", "0.20")).toBe("0.02");
  for (const value of ["", "NaN", "1e3", "-1", "Infinity"]) expect(multiplyGoldDecimals(value, "2")).toBeNull();
});
it.each([false, true])("computes issue and online totals without requiring a totals prop (%s)", online => {
  const row = { ...series.series[0], online_price: "4589" };
  expect(toGoldHoldingInput({ gold_type: "sgb", member_id: "member-a", sgb_series_id: row.id, series: row, grams: "1.125", bought_online_discount: online, purchase_date: row.issue_date }, null)?.amount_paid).toBe(roundToPaise(multiplyGoldDecimals(online ? row.online_price! : row.issue_price, "1.125")!));
});
it("uses the typed per-gram exchange price and carries held_in", () => {
  expect(toGoldHoldingInput({ gold_type: "sgb", member_id: "member-a", held_in: "bank", sgb_series_id: "series-a", grams: "2.125", purchase_price: "4678.25", purchase_date: "2026-01-01" }, null)).toMatchObject({ amount_paid: "9941.28", held_in: "bank" });
});
it("posts all purchases once and passes saving and error props", async () => {
  let finish!: (value: Awaited<ReturnType<typeof api.addGoldHolding>>) => void;
  vi.mocked(api.addGoldHolding).mockReturnValue(new Promise(resolve => { finish = resolve; }));
  mount();
  const values = { gold_type: "etf", member_id: "member-a", scheme_id: "scheme-a", purchases: [{ date: "2026-01-01", units: "2.125", price: "100", amount: "212.50" }, { date: "2026-02-01", units: "1", price: "101", amount: "101" }] };
  act(() => { state.flow!.onChange!(values); state.flow!.onSave(values); state.flow!.onSave(values); });
  expect(api.addGoldHolding).toHaveBeenCalledTimes(1);
  expect(api.addGoldHolding).toHaveBeenCalledWith(expect.objectContaining({ purchases: values.purchases.map(({ date, units, amount }) => ({ date, units, amount })) }));
  expect(vi.mocked(api.addGoldHolding).mock.calls[0][0]).not.toHaveProperty("quantity");
  expect(state.flow!.saving).toBe(true);
  await act(async () => { finish({ ...holding, early_exit_date: null, holding: { ...holding.holding, gold_type: "physical", status: "current" } }); });
  expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio\/gold$/);
});
it("maps nullable scheme data without inventing zeroes and shows search errors", async () => {
  vi.mocked(api.searchGoldSchemes).mockResolvedValue({ schemes: [{ scheme_id: "scheme-a", name: "Example Gold Fund", gram_factor: null, nav: null, nav_date: null }] });
  mount();
  await expect(state.flow!.onSearchEtf!("gold & fund")).resolves.toEqual({ schemes: [{ scheme_id: "scheme-a", name: "Example Gold Fund", gram_factor: "", nav: "", nav_date: "" }] });
  expect(api.searchGoldSchemes).toHaveBeenCalledWith("gold & fund");
  vi.mocked(api.searchGoldSchemes).mockRejectedValue(new Error("Scheme search failed"));
  await act(async () => { await state.flow!.onSearchEtf!("gold"); });
  expect(state.flow!.error).toBe("Scheme search failed");
});
it("mounts quick capture in the add page and posts the selected member and band", async () => {
  mount(); fireEvent.click(screen.getByRole("button", { name: "Two quick questions for a full picture" }));
  act(() => { state.capture!.onSubmit({ member_id: "member-a", grams: "100 to 250 g" }); });
  await waitFor(() => expect(api.quickCaptureGold).toHaveBeenCalledWith({ member_id: "member-a", grams: "100 to 250 g" }));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio\/gold$/));
});
it("keeps quick capture open on failure and skips back to the flow", async () => {
  vi.mocked(api.quickCaptureGold).mockRejectedValue(new Error("Refine the existing rough entry first"));
  mount(); fireEvent.click(screen.getByRole("button", { name: "Two quick questions for a full picture" }));
  act(() => { state.capture!.onSubmit({ member_id: "member-a", grams: "20" }); });
  expect(await screen.findByRole("alert")).toHaveTextContent("Refine the existing rough entry first");
  act(() => state.capture!.onSkip());
  expect(state.flow).not.toBeNull();
  expect(screen.getByTestId("location")).toHaveTextContent("/portfolio/gold/add");
});
it("uses live physical fields, asks for refinement, and retries refinement without creating twice", async () => {
  vi.mocked(api.getGoldRoughPrompts).mockResolvedValue({ prompts: [prompt] });
  vi.mocked(api.refineGoldRoughEntry).mockRejectedValueOnce(new Error("Refinement failed"));
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange(physical); });
  await screen.findByText(prompt.text);
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Refinement failed");
  expect(api.addGoldHolding).toHaveBeenCalledWith(expect.objectContaining({ name: "Coin", quantity: "8.125", amount_paid: "100000.25" }));
  expect(api.refineGoldRoughEntry).toHaveBeenCalledWith({ member_id: "member-a", fine_grams: holding.holding.fine_grams, part_of_rough: false });
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio\/gold$/));
  expect(api.addGoldHolding).toHaveBeenCalledTimes(1);
});
it("preserves approximate dates and unknown costs through atomic locker save", async () => {
  vi.mocked(api.getGoldRoughPrompts).mockResolvedValue({ prompts: [prompt] });
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange({ ...physical, cost_basis_kind: "estimated_from_rate", acquired_on: "2015-01-01", acquired_on_precision: "year", amount: null }); });
  await screen.findByText(prompt.text);
  fireEvent.click(screen.getByRole("button", { name: "Add several pieces" }));
  act(() => state.locker!.onChange(locker.pieces));
  await waitFor(() => expect(api.getGoldRoughPrompts).toHaveBeenCalledWith(locker.pieces[0].member_id));
  await waitFor(() => expect(screen.getAllByText(prompt.text)).toHaveLength(2));
  act(() => state.locker!.onSave(locker.pieces));
  await waitFor(() => expect(api.saveGoldLocker).toHaveBeenCalledWith({ pieces: locker.pieces, refinement: { [locker.pieces[0].member_id]: false, [locker.pieces[2].member_id]: false } }));
  expect(api.addGoldHolding).not.toHaveBeenCalled();
  expect(api.refineGoldRoughEntry).not.toHaveBeenCalled();
});
it("does not save if rough prompt lookup fails", async () => {
  vi.mocked(api.getGoldRoughPrompts).mockRejectedValue(new Error("Prompt lookup failed"));
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange(physical); });
  expect(await screen.findByRole("alert")).toHaveTextContent("Prompt lookup failed");
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  expect(api.addGoldHolding).not.toHaveBeenCalled();
});

it("saves unknown physical gold with no invented date or cost", async () => {
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange({ ...physical, cost_basis_kind: "unknown", acquired_on: null, acquired_on_precision: "year", amount: null }); });
  await waitFor(() => expect(api.getGoldRoughPrompts).toHaveBeenCalledWith("member-a"));
  await act(async () => {});
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  await waitFor(() => expect(api.saveGoldLocker).toHaveBeenCalledWith({ pieces: [expect.objectContaining({ acquired_on: null, amount: null, cost_basis_kind: "unknown" })], refinement: {} }));
});
it("sends the extra-gold answer without reducing the rough holding", async () => {
  vi.mocked(api.getGoldRoughPrompts).mockResolvedValue({ prompts: [prompt] });
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange(physical); });
  await screen.findByText(prompt.text);
  fireEvent.click(screen.getByRole("button", { name: "No, this is extra" }));
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  await waitFor(() => expect(api.refineGoldRoughEntry).toHaveBeenCalledWith({ member_id: "member-a", fine_grams: holding.holding.fine_grams, part_of_rough: false }));
});
it("uses up rough grams only after an explicit Yes", async () => {
  vi.mocked(api.getGoldRoughPrompts).mockResolvedValue({ prompts: [prompt] });
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange(physical); });
  await screen.findByText(prompt.text);
  expect(screen.getByRole("button", { name: "No, this is extra" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "Yes, take it out of the rough entry" }));
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  await waitFor(() => expect(api.refineGoldRoughEntry).toHaveBeenCalledWith({ member_id: "member-a", fine_grams: holding.holding.fine_grams, part_of_rough: true }));
});
it("shows a refine 422 inline after the holding was created and does not leave the page", async () => {
  vi.mocked(api.getGoldRoughPrompts).mockResolvedValue({ prompts: [prompt] });
  vi.mocked(api.refineGoldRoughEntry).mockRejectedValueOnce(new ApiError(422, "Rough entry is already refined"));
  mount();
  act(() => { state.flow!.onChange!({ gold_type: "physical", member_id: "member-a" }); state.physical!.onChange(physical); });
  await screen.findByText(prompt.text);
  act(() => state.flow!.onSave({ gold_type: "physical", member_id: "member-a" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Rough entry is already refined");
  expect(screen.getByTestId("location")).not.toHaveTextContent(/^\/portfolio\/gold$/);
});
