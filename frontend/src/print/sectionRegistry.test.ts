import { createElement } from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { PrintModeProvider } from "../lib/printMode";
import { fxEquityDefault } from "../features/mutual-funds/xray/fixtures/xrayFixtures";
import { SECTION_LISTS } from "../lib/pageSections";
import { PRINT_SECTIONS } from "./sectionRegistry";
import { allocationPrintSections } from "./groups/allocationPrint";
import { analyticsPrintSections } from "./groups/analyticsPrint";
import { holdingsPrintSections } from "./groups/holdingsPrint";
import { overlapPrintSections } from "./groups/overlapPrint";
import { overviewPrintSections } from "./groups/overviewPrint";
import { performancePrintSections } from "./groups/performancePrint";
import { transactionsPrintSections } from "./groups/transactionsPrint";

vi.mock("../features/mutual-funds/xray/useFundXray", () => ({
  useFundXray: () => ({ status: "data", data: fxEquityDefault, retry: vi.fn() }),
}));

it("every Task 6 id prints, including Tax & Gains and Holdings X-Ray", () => {
  for (const id of [...Object.values(SECTION_LISTS).flat().map(section => section.id), "tax-and-gains-summary", "holdings-xray"]) {
    expect(PRINT_SECTIONS[id], id).toBeDefined();
  }
  expect(PRINT_SECTIONS["tax-and-gains-summary"]).toMatchObject({ tab: "tax-and-gains", title: "Tax & Gains summary, current tax year" });
  expect(PRINT_SECTIONS["holdings-xray"]).toMatchObject({ tab: "holdings", title: "X-Ray" });
});

it("X-Ray registry entry prints all three funds in order without interactive controls", () => {
  const entry = PRINT_SECTIONS["holdings-xray"];
  expect(entry).toBeDefined();
  const { container } = render(createElement(PrintModeProvider, {
    // eslint-disable-next-line react/no-children-prop -- This .ts test uses createElement; the provider requires children in its props.
    value: { folios: "masked", dataDates: true }, children: entry.render(),
  }));
  for (const [index, fund] of fxEquityDefault.funds.entries()) {
    expect(screen.getByTestId(`mf-xr-print-fund-${index + 1}`)).toHaveTextContent(fund.name);
  }
  expect([...container.querySelectorAll("[data-print-block]")].map(block => block.getAttribute("data-testid"))).toEqual([
    "mf-xr-print-fund-1", "mf-xr-print-fund-2", "mf-xr-print-fund-3",
  ]);
  expect(screen.queryAllByRole("button")).toHaveLength(0);
});

it("every id in SECTION_LISTS has a print entry and no extra ids exist", () => {
  expect(Object.keys(PRINT_SECTIONS).sort()).toEqual(Object.values(SECTION_LISTS).flat().map(section => section.id).sort());
});

it("titles equal the section list titles", () => {
  for (const [tab, sections] of Object.entries(SECTION_LISTS)) {
    for (const section of sections) expect(PRINT_SECTIONS[section.id]).toMatchObject({ tab, title: section.title });
  }
});


describe("print groups", () => {
  it("every id a group names is a real section id, and no id is in two groups", () => {
    const groups = [overviewPrintSections, performancePrintSections, allocationPrintSections, holdingsPrintSections,
      transactionsPrintSections, overlapPrintSections, analyticsPrintSections];
    const seen = new Set<string>();
    for (const group of groups) {
      for (const id of Object.keys(group)) {
        expect(PRINT_SECTIONS[id], id).toBeDefined();
        expect(seen.has(id), `${id} is in two groups`).toBe(false);
        seen.add(id);
      }
    }
  });
});
