import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { paths } from "../../shell/nav/paths";
import * as api from "./api";
import * as shared from "../assets-shared/api";
import consentFixture from "../assets-shared/consent_state.json";
import propertyFixture from "./fixtures/re_property_valuation.json";
import type { PropertyResponse } from "./types";
import { usePinInfo, useRealEstateEstimate, useStampDuty } from "./hooks";
import type { AddPropertyFlowProps, PropertyFormState } from "./AddPropertyFlow.props";
import AddPropertyRoute from "./AddPropertyRoute";
import { realEstateAddCopy } from "./realEstateAddCopy";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";

const result: PropertyResponse = { ...propertyFixture, property: { ...propertyFixture.property, value_mode: "fixed" }, ready_reckoner: { ...propertyFixture.ready_reckoner, rr_source: "placeholder" } };
const state = vi.hoisted(() => ({ accepted: true, flag: true, consentStatus: "ready", values: {} as PropertyFormState, memberId: "member-2" as string | null, props: null as AddPropertyFlowProps | null }));
vi.mock("../../shell/scope/ScopeContext", () => ({ useScope: () => ({ memberId: state.memberId, members: [{ id: "member-1", name: "Mira" }, { id: "member-2", name: "Dev" }], flags: { real_estate: state.flag } }) }));
vi.mock("../assets-shared/hooks", () => ({ useAssetConsent: () => ({ status: state.consentStatus, data: { ...consentFixture, accepted: state.accepted }, retry: vi.fn() }) }));
vi.mock("./AddPropertyFlow", () => ({ AddPropertyFlow: (props: AddPropertyFlowProps) => { state.props = props; return <><span>{props.member.name}</span><button onClick={() => props.onChange?.(state.values)}>change</button><button onClick={() => { props.onSave(state.values); props.onSave(state.values); }}>submit</button><button onClick={props.onCancel}>cancel</button><button onClick={() => props.onUseExisting("existing")}>existing</button></>; } }));
vi.mock("./hooks", () => ({ usePinInfo: vi.fn(() => ({ data: null })), useRealEstateEstimate: vi.fn(() => ({ data: null })), useStampDuty: vi.fn(() => ({ data: null })) }));
vi.mock("./api", () => ({ getPropertyDuplicates: vi.fn(), addProperty: vi.fn(), postPropertyValuation: vi.fn(), postPropertyLoan: vi.fn(), postPropertyRent: vi.fn() }));
vi.mock("../assets-shared/api", () => ({ postAssetConsent: vi.fn() }));
function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
function show() { render(<MemoryRouter initialEntries={["/portfolio/real-estate/add"]}><AddPropertyRoute /><Location /></MemoryRouter>); }
beforeEach(() => {
  state.accepted = true; state.flag = true; state.consentStatus = "ready"; state.memberId = "member-2"; state.props = null;
  state.values = { type: "flat", pin: "411045", purchase_price: "7500000.25", purchase_month: "2021-06" };
  vi.mocked(api.getPropertyDuplicates).mockResolvedValue({ properties: [] });
  vi.mocked(usePinInfo).mockReturnValue({ data: null } as unknown as ReturnType<typeof usePinInfo>);
  vi.mocked(useRealEstateEstimate).mockReturnValue({ data: null } as unknown as ReturnType<typeof useRealEstateEstimate>);
  vi.mocked(useStampDuty).mockReturnValue({ data: null } as unknown as ReturnType<typeof useStampDuty>);
  vi.mocked(api.addProperty).mockResolvedValue(result);
  vi.mocked(api.postPropertyValuation).mockResolvedValue(result);
  vi.mocked(api.postPropertyLoan).mockResolvedValue({} as Awaited<ReturnType<typeof api.postPropertyLoan>>);
  vi.mocked(api.postPropertyRent).mockResolvedValue({} as Awaited<ReturnType<typeof api.postPropertyRent>>);
});
afterEach(() => { cleanup(); vi.clearAllMocks(); });
it("saves once with the selected owner and exact decimal strings, then opens the new property", async () => {
  show(); fireEvent.click(screen.getByText("submit"));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(paths.property(propertyFixture.property.id)));
  expect(api.addProperty).toHaveBeenCalledTimes(1);
  expect(api.addProperty).toHaveBeenCalledWith({ type: "flat", pin: "411045", purchase_price: "7500000.25", purchase_month: "2021-06", member_id: "member-2" });
  expect(api.postPropertyValuation).not.toHaveBeenCalled(); expect(api.postPropertyLoan).not.toHaveBeenCalled(); expect(api.postPropertyRent).not.toHaveBeenCalled();
});
it("posts valuation, loan and recurring items with their own dates and string amounts", async () => {
  state.values = { ...state.values, purchase_date: "2021-06-15", occupancy: "rented", valuation: { value: "13500000.01", as_of: "2026-09-30", source: "broker" }, loan_original_amount: "6000000.25", loan_rate: "7.5", loan_tenure_years: "20", loan_start_date: "2021-07-15", loan_provider: "Example bank", monthly_rent: "45000.50", rented_since: "2022-01-01", security_deposit: "90000.25", maintenance_amount: "3000.20", maintenance_frequency: "monthly", property_tax: "12000.75" };
  show(); fireEvent.click(screen.getByText("submit"));
  await waitFor(() => expect(api.postPropertyRent).toHaveBeenCalledTimes(3));
  expect(api.addProperty).toHaveBeenCalledWith(expect.objectContaining({ purchase_month: "2021-06-15" }));
  expect(api.postPropertyValuation).toHaveBeenCalledWith(propertyFixture.property.id, state.values.valuation);
  expect(api.postPropertyLoan).toHaveBeenCalledWith(propertyFixture.property.id, { amount: "6000000.25", rate: "7.5", months: 240, first_emi_date: "2021-07-15", lender: "Example bank" });
  expect(api.postPropertyRent).toHaveBeenCalledWith(propertyFixture.property.id, { kind: "rent", amount: "45000.50", from_date: "2022-01-01", frequency: "monthly", deposit: "90000.25" });
  expect(api.postPropertyRent).toHaveBeenCalledWith(propertyFixture.property.id, { kind: "maintenance", amount: "3000.20", from_date: "2021-06-15", frequency: "monthly" });
  expect(api.postPropertyRent).toHaveBeenCalledWith(propertyFixture.property.id, { kind: "property_tax", amount: "12000.75", from_date: "2021-06-15", frequency: "annual" });
});
it("retries only the failed follow-up without creating another property or repeating completed writes", async () => {
  state.values = { ...state.values, occupancy: "rented", rented_since: "2022-01-01", monthly_rent: "45000", valuation: { value: "13500000", as_of: "2026-09-30", source: "self" } };
  vi.mocked(api.postPropertyRent).mockRejectedValueOnce(new Error("offline"));
  show(); fireEvent.click(screen.getByText("submit"));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  fireEvent.click(screen.getByText(copy.retry));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(paths.property(propertyFixture.property.id)));
  expect(api.addProperty).toHaveBeenCalledTimes(1); expect(api.getPropertyDuplicates).toHaveBeenCalledTimes(1); expect(api.postPropertyValuation).toHaveBeenCalledTimes(1); expect(api.postPropertyRent).toHaveBeenCalledTimes(2);
});
it("blocks invalid basics before writing and uses existing error copy", async () => {
  state.values = { ...state.values, pin: "x" }; show(); fireEvent.click(screen.getByText("submit"));
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.errorText); expect(api.addProperty).not.toHaveBeenCalled();
});
it("does not render the form during consent loading or failure", () => {
  state.consentStatus = "loading"; show(); expect(screen.queryByText("submit")).not.toBeInTheDocument();
  cleanup(); state.consentStatus = "error"; show(); expect(screen.queryByText("submit")).not.toBeInTheDocument(); expect(screen.getByRole("alert")).toBeInTheDocument();
});
it("requires consent and handles agreement rejection", async () => {
  state.accepted = false; vi.mocked(shared.postAssetConsent).mockRejectedValueOnce(new Error("offline")); show();
  expect(screen.queryByText("submit")).not.toBeInTheDocument(); fireEvent.click(screen.getByRole("checkbox")); fireEvent.click(screen.getByRole("button", { name: "Agree and continue" }));
  expect(await screen.findByRole("alert")).toBeInTheDocument(); expect(api.addProperty).not.toHaveBeenCalled();
});
it("redirects when the feature flag is disabled", async () => {
  state.flag = false; show(); await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio$/)); expect(screen.queryByText("submit")).not.toBeInTheDocument();
});
it("returns to the dashboard on cancel and opens an existing property", async () => {
  show(); fireEvent.click(screen.getByText("cancel")); await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/portfolio\/real-estate$/));
  cleanup(); show(); fireEvent.click(screen.getByText("existing")); await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(paths.property("existing")));
});
it("uses the first household member in aggregate scope", () => { state.memberId = null; show(); expect(screen.getByText("Mira")).toBeInTheDocument(); });

it("rejects an incomplete loan before creating a property", async () => {
  state.values = { ...state.values, loan_original_amount: "6000000", loan_rate: "7.5", loan_start_date: "2021-07-15" };
  show(); fireEvent.click(screen.getByText("submit")); expect(await screen.findByRole("alert")).toBeInTheDocument(); expect(api.addProperty).not.toHaveBeenCalled(); expect(api.postPropertyLoan).not.toHaveBeenCalled();
});
it("queries live PIN, index and stamp duty before saving", () => {
  const pin = { offices: [], district: "Pune", state_code: "MH", index_geo_code: null, sources: [] };
  const estimate = { estimate: { value: "9500000.25", source_label: "Index estimate", as_of: "2026-12-11" } };
  vi.mocked(usePinInfo).mockReturnValue({ data: pin } as unknown as ReturnType<typeof usePinInfo>);
  vi.mocked(useRealEstateEstimate).mockReturnValue({ data: estimate } as unknown as ReturnType<typeof useRealEstateEstimate>);
  vi.mocked(useStampDuty).mockReturnValue({ data: { total: "525000.75" } } as unknown as ReturnType<typeof useStampDuty>);
  state.values = { ...state.values, buyer_kind: "female", area_kind: "rural" };
  show(); expect(usePinInfo).toHaveBeenLastCalledWith(null); expect(useStampDuty).toHaveBeenLastCalledWith(null);
  fireEvent.click(screen.getByText("change"));
  expect(usePinInfo).toHaveBeenLastCalledWith("411045");
  expect(useRealEstateEstimate).toHaveBeenLastCalledWith({ pin: "411045", type: "flat", anchor_value: "7500000.25", anchor_date: "2021-06-01" });
  expect(useStampDuty).toHaveBeenLastCalledWith({ state_code: "MH", property_kind: "residential", buyer_kind: "female", area_kind: "rural", price: "7500000.25", on: "2021-06-01" });
  expect(state.props?.pinLookup).toEqual(pin); expect(state.props?.estimatePreview).toEqual(estimate); expect(state.props?.stampDutyEstimate).toBe("525000.75");
  expect(api.addProperty).not.toHaveBeenCalled();
});
it("clears live previews for invalid basics and does not guess buyer or area kind", () => {
  show(); fireEvent.click(screen.getByText("change")); expect(useStampDuty).toHaveBeenLastCalledWith(null);
  state.values = { ...state.values, pin: "x", purchase_price: "" }; fireEvent.click(screen.getByText("change"));
  expect(usePinInfo).toHaveBeenLastCalledWith(null); expect(useRealEstateEstimate).toHaveBeenLastCalledWith(null); expect(useStampDuty).toHaveBeenLastCalledWith(null);
});
it("retries a failed property create and can return to the preserved form", async () => {
  vi.mocked(api.addProperty).mockRejectedValueOnce(new Error("offline")); show(); fireEvent.click(screen.getByText("submit"));
  expect(await screen.findByRole("alert")).toBeInTheDocument(); fireEvent.click(screen.getByText("Back"));
  expect(state.props?.initialValues).toEqual(state.values); fireEvent.click(screen.getByText("submit"));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(paths.property(propertyFixture.property.id))); expect(api.addProperty).toHaveBeenCalledTimes(2);
});

it("checks duplicates before creating and lets the member choose an existing property", async () => {
  vi.mocked(api.getPropertyDuplicates).mockResolvedValueOnce({ properties: [{ id: "existing", name: "Mira", type: "flat", pin: "411045", invested: "7500000.25" }] });
  show(); fireEvent.click(screen.getByText("submit"));
  fireEvent.click(await screen.findByText(realEstateAddCopy.duplicate.sameAction));
  expect(api.getPropertyDuplicates).toHaveBeenCalledWith({ pin: "411045", type: "flat", price: "7500000.25", member_ids: "member-2" });
  expect(api.addProperty).not.toHaveBeenCalled();
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(paths.property("existing")));
});
it("creates only after the duplicate is explicitly dismissed", async () => {
  vi.mocked(api.getPropertyDuplicates).mockResolvedValueOnce({ properties: [{ id: "existing", name: "Mira", type: "flat", pin: "411045", invested: "7500000.25" }] });
  show(); fireEvent.click(screen.getByText("submit"));
  const another = await screen.findByText(realEstateAddCopy.duplicate.addAnotherAction); expect(api.addProperty).not.toHaveBeenCalled();
  fireEvent.click(another);
  await waitFor(() => expect(api.addProperty).toHaveBeenCalledTimes(1)); expect(api.getPropertyDuplicates).toHaveBeenCalledTimes(1);
});
it("does not create when the duplicate check fails", async () => {
  vi.mocked(api.getPropertyDuplicates).mockRejectedValueOnce(new Error("offline"));
  show(); fireEvent.click(screen.getByText("submit")); expect(await screen.findByRole("alert")).toHaveTextContent(copy.errorText); expect(api.addProperty).not.toHaveBeenCalled();
});
it.each([
  ["sq_ft", "1.25", "1.25"], ["sq_m", "100.25", "1079.091"], ["sq_yd", "1.25", "11.25"], ["acre", "1.25", "54450"], ["guntha", "1.25", "1361.25"],
] as const)("saves costs and converts %s to exact sqft", async (area_unit, area, area_sqft) => {
  state.values = { ...state.values, area_unit, area, stamp_duty: "525000.75", capital_items: [{ kind: "renovation", amount: "200000.05", flow_date: "2022-02-15" }] };
  show(); fireEvent.click(screen.getByText("submit"));
  await waitFor(() => expect(api.addProperty).toHaveBeenCalledWith(expect.objectContaining({ area_sqft, stamp_duty: "525000.75", capital_items: [{ amount: "200000.05", flow_date: "2022-02-15" }] })));
});
it.each(["0", "101", "1.5", "-1"])("rejects invalid loan tenure %s before any create", async loan_tenure_years => {
  state.values = { ...state.values, loan_original_amount: "6000000", loan_rate: "7.5", loan_start_date: "2021-07-15", loan_tenure_years };
  show(); fireEvent.click(screen.getByText("submit")); expect(await screen.findByRole("alert")).toBeInTheDocument(); expect(api.addProperty).not.toHaveBeenCalled(); expect(api.getPropertyDuplicates).not.toHaveBeenCalled();
});

it("uses the PIN state and commercial kind for an office preview", () => {
  vi.mocked(usePinInfo).mockReturnValue({ data: { offices: [], district: "Delhi", state_code: "DL", index_geo_code: null, sources: [] } } as unknown as ReturnType<typeof usePinInfo>);
  state.values = { ...state.values, type: "office", buyer_kind: "joint", area_kind: "metro_cess" };
  show(); fireEvent.click(screen.getByText("change"));
  expect(useStampDuty).toHaveBeenLastCalledWith({ state_code: "DL", property_kind: "commercial", buyer_kind: "joint", area_kind: "metro_cess", price: "7500000.25", on: "2021-06-01" });
});
