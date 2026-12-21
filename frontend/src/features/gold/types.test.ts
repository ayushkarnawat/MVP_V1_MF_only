import { expect, it } from "vitest";
import type { GoldDashboard, GoldErrorResponse, GoldHoldingDetail, GoldPastResponse, GoldRemindersResponse, SgbSeriesResponse } from "./types";
import fixture0 from "./fixtures/gold_dashboard_family.json";
import fixture1 from "./fixtures/gold_dashboard_member.json";
import fixture2 from "./fixtures/gold_empty.json";
import fixture3 from "./fixtures/gold_error.json";
import fixture4 from "./fixtures/gold_holding_fund_link.json";
import fixture5 from "./fixtures/gold_holding_physical.json";
import fixture6 from "./fixtures/gold_holding_sgb.json";
import fixture7 from "./fixtures/gold_past.json";
import fixture8 from "./fixtures/gold_reminders.json";
import fixture9 from "./fixtures/gold_stale.json";
import fixture10 from "./fixtures/sgb_series_search.json";

// JSON imports widen string literals; retain every field and decimal-string check.
type JsonPayload<T> = T extends string ? string : T extends readonly (infer U)[] ? JsonPayload<U>[] : T extends object ? { [K in keyof T]: JsonPayload<T[K]> } : T;

it("types accept every golden payload", () => {
  const payload0: JsonPayload<GoldDashboard> = fixture0;
  expect(Object.keys(payload0).sort()).toEqual(["as_of","excluded_count","excluded_value","footnote","holdings","price","scope","status","tiles","type_split"]);
  const payload1: JsonPayload<GoldDashboard> = fixture1;
  expect(Object.keys(payload1).sort()).toEqual(["as_of","excluded_count","excluded_value","footnote","holdings","price","scope","status","tiles","type_split"]);
  const payload2: JsonPayload<GoldDashboard> = fixture2;
  expect(Object.keys(payload2).sort()).toEqual(["as_of","excluded_count","excluded_value","footnote","holdings","price","scope","status","tiles","type_split"]);
  const payload3: JsonPayload<GoldErrorResponse> = fixture3;
  expect(Object.keys(payload3).sort()).toEqual(["detail"]);
  const payload4: JsonPayload<GoldHoldingDetail> = fixture4;
  expect(Object.keys(payload4).sort()).toEqual(["early_exit_date","gross_weight_g","holding","honest_number","maturity_date","pledged","purity_code","purity_factor","schedule"]);
  const payload5: JsonPayload<GoldHoldingDetail> = fixture5;
  expect(Object.keys(payload5).sort()).toEqual(["early_exit_date","gross_weight_g","holding","honest_number","maturity_date","pledged","purity_code","purity_factor","schedule"]);
  const payload6: JsonPayload<GoldHoldingDetail> = fixture6;
  expect(Object.keys(payload6).sort()).toEqual(["early_exit_date","gross_weight_g","holding","honest_number","maturity_date","pledged","purity_code","purity_factor","schedule"]);
  const payload7: JsonPayload<GoldPastResponse> = fixture7;
  expect(Object.keys(payload7).sort()).toEqual(["as_of","holdings","scope"]);
  const payload8: JsonPayload<GoldRemindersResponse> = fixture8;
  expect(Object.keys(payload8).sort()).toEqual(["holding_id","reminders"]);
  const payload9: JsonPayload<GoldDashboard> = fixture9;
  expect(Object.keys(payload9).sort()).toEqual(["as_of","excluded_count","excluded_value","footnote","holdings","price","scope","status","tiles","type_split"]);
  const payload10: JsonPayload<SgbSeriesResponse> = fixture10;
  expect(Object.keys(payload10).sort()).toEqual(["series"]);
});
