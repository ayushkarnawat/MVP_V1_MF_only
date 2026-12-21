import { expect, it } from "vitest";
import type { PropertyView, RealEstateDashboard, EstimateResponse, GrowthResponse, LoanView, RealEstatePastResponse, PinInfo, PropertyResponse, PropertyReminderReference, RentResponse, ReferenceCard, PropertyValueIn } from "./types";
import fixture0 from "./fixtures/re_card_variants.json";
import fixture1 from "./fixtures/re_dashboard_family.json";
import fixture2 from "./fixtures/re_empty.json";
import fixture3 from "./fixtures/re_estimate_preview.json";
import fixture4 from "./fixtures/re_growth.json";
import fixture5 from "./fixtures/re_index_check.json";
import fixture6 from "./fixtures/re_index_revised.json";
import fixture7 from "./fixtures/re_loan.json";
import fixture8 from "./fixtures/re_past.json";
import fixture9 from "./fixtures/re_pin_lookup.json";
import fixture10 from "./fixtures/re_property_valuation.json";
import fixture11 from "./fixtures/re_reminders.json";
import fixture12 from "./fixtures/re_rent.json";
import fixture13 from "./fixtures/re_rent_check.json";
import fixture14 from "./fixtures/re_rr_delhi.json";
import fixture15 from "./fixtures/re_update_value_sheet.json";

// JSON imports widen string literals; retain every field and decimal-string check.
type JsonPayload<T> = T extends string ? string : T extends readonly (infer U)[] ? JsonPayload<U>[] : T extends object ? { [K in keyof T]: JsonPayload<T[K]> } : T;

it("types accept every golden payload", () => {
  const payload0: JsonPayload<PropertyView[]> = fixture0;
  expect(Object.keys(payload0[0]).sort()).toEqual(["annual_rent","appreciation_pct","as_of","current_value","group","id","invested","loans","locality","lower_confidence","name","needs_worth_about_today","net_value","occupancy","performance_eligible","pin","possession_status","revised","share_pct","source_label","type","value_mode"]);
  const payload1: JsonPayload<RealEstateDashboard> = fixture1;
  expect(Object.keys(payload1).sort()).toEqual(["as_of","properties","scope","tiles"]);
  const payload2: JsonPayload<RealEstateDashboard> = fixture2;
  expect(Object.keys(payload2).sort()).toEqual(["as_of","properties","scope","tiles"]);
  const payload3: JsonPayload<EstimateResponse> = fixture3;
  expect(Object.keys(payload3).sort()).toEqual(["estimate"]);
  const payload4: JsonPayload<GrowthResponse> = fixture4;
  expect(Object.keys(payload4).sort()).toEqual(["points","property_id"]);
  const payload5: JsonPayload<EstimateResponse> = fixture5;
  expect(Object.keys(payload5).sort()).toEqual(["estimate"]);
  const payload6: JsonPayload<EstimateResponse> = fixture6;
  expect(Object.keys(payload6).sort()).toEqual(["estimate"]);
  // The golden loan payload predates the required live response id.
  const payload7: JsonPayload<Omit<LoanView, "id">> = fixture7;
  expect(Object.keys(payload7).sort()).toEqual(["amount","as_on","borrower_share_pct","emi","first_emi_date","ltv","months","outstanding","rate","source","source_label"]);
  const payload8: JsonPayload<RealEstatePastResponse> = fixture8;
  expect(Object.keys(payload8).sort()).toEqual(["as_of","properties","scope"]);
  const payload9: JsonPayload<PinInfo> = fixture9;
  expect(Object.keys(payload9).sort()).toEqual(["district","index_geo_code","offices","sources","state_code"]);
  const payload10: JsonPayload<PropertyResponse> = fixture10;
  expect(Object.keys(payload10).sort()).toEqual(["estimate_preview","possible_duplicate_of","property","ready_reckoner","valuations"]);
  const payload11: JsonPayload<PropertyReminderReference> = fixture11;
  expect(Object.keys(payload11).sort()).toEqual(["early_redemption_enabled","family_limit","loan_balance","message","net_value","privacy_note","property_name","property_value","sgb_maturity","source_label","typed_value","value_used"]);
  const payload12: JsonPayload<RentResponse> = fixture12;
  expect(Object.keys(payload12).sort()).toEqual(["annual_net_rent","annual_rent","as_of","gross_yield","items","net_yield","total_return_with_rent_pct","yield_on_cost"]);
  const payload13: JsonPayload<RentResponse> = fixture13;
  expect(Object.keys(payload13).sort()).toEqual(["annual_net_rent","annual_rent","as_of","gross_yield","items","net_yield","total_return_with_rent_pct","yield_on_cost"]);
  const payload14: JsonPayload<ReferenceCard> = fixture14;
  expect(Object.keys(payload14).sort()).toEqual(["area_basis","categories","difference_pct","disclaimer","label","rate","reference_value","source_note","source_url","unit","zone_ref"]);
  const payload15: JsonPayload<PropertyValueIn> = fixture15;
  expect(Object.keys(payload15).sort()).toEqual(["as_of","note","source","value"]);
});
