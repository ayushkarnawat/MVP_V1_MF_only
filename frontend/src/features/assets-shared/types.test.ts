import { expect, it } from "vitest";
import type { AssetConsent, DataSource } from "./types";
import fixture0 from "./consent_state.json";
import fixture1 from "./data_sources.json";

// JSON imports widen string literals; retain every field and decimal-string check.
type JsonPayload<T> = T extends string ? string : T extends readonly (infer U)[] ? JsonPayload<U>[] : T extends object ? { [K in keyof T]: JsonPayload<T[K]> } : T;

it("types accept every golden payload", () => {
  const payload0: JsonPayload<AssetConsent> = fixture0;
  expect(Object.keys(payload0).sort()).toEqual(["accepted","content","document_type","document_version"]);
  const payload1: JsonPayload<DataSource[]> = fixture1;
  expect(Object.keys(payload1[0]).sort()).toEqual(["attribution","key","name","update_cadence","used_for"]);
});
