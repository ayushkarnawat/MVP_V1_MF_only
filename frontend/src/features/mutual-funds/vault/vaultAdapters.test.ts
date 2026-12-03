import { expect, it } from "vitest";
import { documentForScreen, uploadForScreen, planForScreen, storageForScreen } from "./vaultAdapters";

it("maps nullable document metadata and raw source values without inventing members", () => {
  expect(documentForScreen({ id: "d", kind: "soa", report_kind: null, title: "SOA", folio_masked: null, member_id: "m", issuer: null, period_label: null, how_it_came: "forward", added_on: "2026-12-03T00:00:00Z", status: "filed" }, [{ id: "m", name: "Rahul" }])).toMatchObject({ member_label: "Rahul", how_it_came: "Forwarded", issuer: "", period_label: "" });
});
it("maps upload reading into a local file card and preserves CAS refusal", () => {
  const reading = { doc_class: "cas", locked: false, member_id: null, via: "none", folio_id: null, folio_masked: null, scheme_name: null, period_label: null, issuer: null };
  expect(uploadForScreen(reading, new File(["cas"], "cas.pdf"))).toMatchObject({ result: "cas", name: "cas.pdf", member_id: null });
  expect(uploadForScreen({ ...reading, doc_class: "other", locked: true }, new File([], "locked.pdf"))).toMatchObject({ result: "locked" });
});
it("uses the server request-plan identifiers, selections and registrar URLs", () => {
  expect(planForScreen({ member_id: "m", groups: [{ registrar: "cams", label: "CAMS", url: "https://example.test", limitation: null, folios: [{ folio_id: "f", folio_number: "2210", folio_masked: "••••2210", scheme_name: "Alpha", preselected: true }] }] }, "Rahul", false)).toMatchObject({ member_name: "Rahul", groups: [{ registrar: "CAMS", url: "https://example.test", folios: [{ id: "f", number: "2210", selected: true }] }] });
});
it("builds storage segments from the named server buckets and decimal percentage", () => {
  const bucket = { bytes: 1048576, files: 2 };
  const result = storageForScreen({ used_bytes: 3 * 1048576, limit_bytes: 500 * 1048576, pct: "0", statements: bucket, uploads: bucket, reports: bucket, large_photos: { bytes: 0, files: 0 }, old_reports: { bytes: 0, files: 0 }, sold_funds: { bytes: 0, files: 0 } });
  expect(result.label).toBe("3 MB of 500 MB");
  expect(result.buckets.map(b => b.bytes)).toEqual([1048576, 1048576, 1048576]);
  expect(result.free_tiles).toEqual([]);
});
