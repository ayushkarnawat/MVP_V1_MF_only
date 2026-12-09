import { expect, it } from "vitest";
import { heldMockup } from "./fixtures";
import { bandWordFor, bodyFor, selectionState } from "./scorerReviewLogic";

const rows = heldMockup.rows;
const ids = rows.map(row => row.scheme_id);

it("selects all by default and toggles without mutating the selection", () => {
  expect(selectionState(rows)).toEqual({ selected: ids, allSelected: true, disabled: false });
  const partial = selectionState(rows, ids, ids[1]);
  expect(partial).toEqual({ selected: [ids[0], ids[2]], allSelected: false, disabled: false });
  expect(selectionState(rows, partial.selected, ids[1]).selected).toEqual(ids);
  expect(ids).toEqual(rows.map(row => row.scheme_id));
});

it("disables both actions when no current row is selected", () => {
  expect(selectionState(rows, [])).toEqual({ selected: [], allSelected: false, disabled: true });
  expect(selectionState([])).toEqual({ selected: [], allSelected: false, disabled: true });
  expect(selectionState(rows, ["stale-id"])).toEqual({ selected: [], allSelected: false, disabled: true });
  expect(selectionState(rows, [ids[0]], ids[0]).disabled).toBe(true);
});

it.each(["publish", "keep"] as const)("builds a %s body with only selected current ids, never null", action => {
  expect(bodyFor(action, rows, [ids[2], "stale-id", ids[0], ids[0]], heldMockup.as_of, "  Checked synthetic rows  ")).toEqual({
    as_of: "2026-11-30", scheme_ids: [ids[0], ids[2]], reason: "Checked synthetic rows",
  });
  expect(bodyFor(action, rows, ids, heldMockup.as_of, "Checked").scheme_ids).toEqual(ids);
  expect(bodyFor(action, rows, [], null, "Checked")).toEqual({ as_of: null, scheme_ids: [], reason: "Checked" });
});

it("uses the server's new band word rather than computing a score or band", () => {
  expect(rows.map(bandWordFor)).toEqual(["Average", "Below Average", "Good"]);
  expect(bandWordFor({ ...rows[0], old_score: null, old_band: null, new_score: "99.9", new_band: "Weak" })).toBe("Weak");
});
