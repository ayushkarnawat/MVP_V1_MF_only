import { expect, it } from "vitest";
import type { MfTabId } from "../../lib/pageSections";
import * as sections from "./exportSections";

it("old choice still valid: preserves existing ids and their order", () => {
  expect(sections.orderSelectedSectionIds(new Set(["overlap-heatmap", "overview-sips"])))
    .toEqual(["overview-sips", "overlap-heatmap"]);
});

it("This tab on tax-and-gains selects only its summary", () => {
  // The production union is extended by Task 6; this packet changes tests only.
  expect(sections.getPresetSectionIds("tab", "tax-and-gains" as MfTabId))
    .toEqual(["tax-and-gains-summary"]);
});

it("tab order places Tax & Gains between Overlap and Other Analytics", () => {
  expect(sections.getExportTabGroups().map(group => group.label)).toEqual([
    "Overview", "Performance", "Allocation", "Holdings", "Transactions", "Overlap", "Tax & Gains", "Other Analytics",
  ]);
});

it("RX1 group badges identify the export content without permanent New badges", () => {
  expect(sections).toHaveProperty("GROUP_BADGES", {
    overview: "+ Synopsis band", holdings: "+ X-Ray",
  });
});
