import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { exploreVariantCopy as vcopy } from "../exploreCopy";
import fixture from "../fixtures/category_funds_variants.json";
import flagsOn from "../fixtures/category_funds_variants_flags_on.json";
import type { ListFundRow } from "../types";
import type { RankedFundTableProps } from "./RankedFundTable.props";
import { RankedFundTable } from "./RankedFundTable";
afterEach(cleanup);
function mount(extra: Partial<RankedFundTableProps> = {}) {
  const rows = (extra.rows ?? (fixture.rows as ListFundRow[]));
  const props: RankedFundTableProps = { rows, total: rows.length, sort: { key: "ret_3y", dir: "desc" }, onSort: vi.fn(),
    rankVisible: false, scoreVisible: false, idPrefix: "ex-cat", ...extra };
  render(<MemoryRouter><RankedFundTable {...props} /></MemoryRouter>);
}
it("expands a row with siblings into one row per other variant and collapses again", () => {
  mount();
  const listed = screen.getAllByTestId("ex-cat-row");
  expect(listed).toHaveLength(3);
  expect(screen.queryAllByTestId("ex-variant-row")).toHaveLength(0);
  const toggle = within(listed[0]).getByTestId("ex-variant-toggle");
  expect(toggle).toHaveTextContent(vcopy.count.replace("{count}", "4"));
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  fireEvent.click(toggle);
  expect(toggle).toHaveAttribute("aria-expanded", "true");
  const variantRows = screen.getAllByTestId("ex-variant-row");
  expect(variantRows).toHaveLength(3);
  // The variant rows sit right after their listed row, before the next listed row.
  const bodyRows = Array.from(listed[0].parentElement!.children);
  expect(bodyRows.indexOf(variantRows[0])).toBe(bodyRows.indexOf(listed[0]) + 1);
  for (const id of toggle.getAttribute("aria-controls")!.split(" ")) expect(document.getElementById(id)).not.toBeNull();
  // Every variant row has as many cells as the header.
  const headers = screen.getAllByRole("columnheader").length;
  for (const row of variantRows) expect(within(row).getAllByRole("cell")).toHaveLength(headers);
  fireEvent.click(toggle);
  expect(screen.queryAllByTestId("ex-variant-row")).toHaveLength(0);
});
it("shows no toggle on a row with a single variant", () => {
  mount();
  expect(within(screen.getAllByTestId("ex-cat-row")[1]).queryByTestId("ex-variant-toggle")).toBeNull();
  expect(within(screen.getAllByTestId("ex-cat-row")[1]).queryByTestId("ex-variant-held")).toBeNull();
});
it("tags the listed row with the held other plan, and not when the listed fund itself is held", () => {
  mount();
  expect(within(screen.getAllByTestId("ex-cat-row")[0]).getByTestId("ex-variant-held"))
    .toHaveTextContent(vcopy.held.replace("{plan}", vcopy.regular));
  cleanup();
  mount({ rows: (fixture.rows as ListFundRow[]).map(row => ({ ...row, held: true })) });
  expect(screen.queryByTestId("ex-variant-held")).toBeNull();
});
it("keeps variant rank cells and of-plan text out of the DOM when ranks are hidden", () => {
  mount();
  fireEvent.click(within(screen.getAllByTestId("ex-cat-row")[0]).getByTestId("ex-variant-toggle"));
  expect(screen.queryAllByTestId("ex-variant-rank")).toHaveLength(0);
  expect(document.body.textContent).not.toContain(vcopy.ofPlan.replace("{plan}", vcopy.regular));
});
it("shows the variant rank cells when ranks are visible", () => {
  mount({ rows: flagsOn.rows as ListFundRow[], rankVisible: true });
  fireEvent.click(within(screen.getAllByTestId("ex-cat-row")[0]).getByTestId("ex-variant-toggle"));
  const ranks = screen.getAllByTestId("ex-variant-rank");
  expect(ranks).toHaveLength(3);
  expect(ranks[0]).toHaveTextContent(vcopy.ofPlan.replace("{plan}", vcopy.regular));
  expect(ranks[1]).toHaveTextContent(vcopy.unranked);
});
