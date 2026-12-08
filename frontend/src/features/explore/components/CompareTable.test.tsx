import { cleanup, fireEvent, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatDate, formatPercent, formatRupees } from "@/lib/format";
import { exploreCopy, exploreCompareCopy as copy } from "../exploreCopy";
import { compareSchema, type CompareResult } from "../types";
import golden from "../fixtures/compare.json";
import two from "../fixtures/compare_two.json";
import one from "../fixtures/compare_one.json";
import overlap from "../fixtures/compare_overlap.json";
import categories from "../fixtures/categories.json";
import { CompareTable } from "./CompareTable";

const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);
const names = Object.fromEntries(categories.rows.map(row => [row.key, row.name]));
const cells = (suffix: string) => within(screen.getByTestId(`ex-compare-row-${suffix}`)).getAllByRole("cell");
function setup(data = golden as CompareResult, categoryNames = names) {
  expect(compareSchema.check(data, "data")).toEqual([]);
  const onRemove = vi.fn();
  return { ...renderInShell(<CompareTable data={data} categoryNames={categoryNames} onRemove={onRemove} />), onRemove };
}

it("renders three fund columns and the exact row order from the API", () => {
  setup();
  expect(screen.getByTestId("ex-compare-table")).toHaveRole("table");
  expect(screen.getAllByTestId("ex-compare-col").map(col => within(col).getByText(golden.rows.find(row => col.textContent?.includes(row.name))!.name).textContent)).toEqual(golden.rows.map(row => row.name));
  const labels = [copy.rowPlanCategory, copy.rowReturns, copy.rowReturn3y, copy.rowVolatility, copy.rowDrawdown, copy.rowCost, copy.rowSize, copy.rowTop10, copy.rowManager, copy.rowPairs, copy.rowPortfolio, copy.rowHeld];
  expect(within(screen.getByTestId("ex-compare-table")).getAllByRole("rowheader").map(header => header.textContent)).toEqual(labels);
  for (const col of screen.getAllByTestId("ex-compare-col")) expect(col).toHaveAttribute("scope", "col");
  for (const header of screen.getAllByRole("rowheader")) expect(header).toHaveAttribute("scope", "row");
});
it.each([golden, two, one, overlap])("omits every S23 region except the strip", fixture => {
  setup(fixture as CompareResult);
  for (const label of ["Download PDF report", "Month", "Ask about this fund", "Watchlist and report"]) expect(screen.queryByText(label)).toBeNull();
});
it("renders two funds with one pair", () => { setup(two as CompareResult); expect(screen.getAllByTestId("ex-compare-col")).toHaveLength(2); expect(screen.getAllByTestId("ex-compare-pair")).toHaveLength(1); });
it("renders one fund without a pair row", () => { setup(one as CompareResult); expect(screen.getAllByTestId("ex-compare-col")).toHaveLength(1); expect(screen.queryByTestId("ex-compare-row-pairs")).toBeNull(); expect(screen.queryByTestId("ex-compare-pair")).toBeNull(); });
it("formats the return triple with one trailing percent and the other numeric rows", () => {
  setup();
  golden.rows.forEach((fund, i) => {
    const expected = [fund.ret_1y, fund.ret_3y, fund.ret_5y].map((value, index) => { const text = formatPercent(value, { digits: 1 }); return index < 2 ? text.replace("%", "") : text; }).join(" / ");
    expect(cells("returns")[i]).toHaveTextContent(expected);
    expect(cells("volatility")[i]).toHaveTextContent(formatPercent(fund.volatility_3y, { digits: 1 }));
    expect(cells("drawdown")[i]).toHaveTextContent(formatPercent(fund.max_drawdown_3y, { digits: 1 }));
    expect(cells("cost")[i]).toHaveTextContent(formatPercent(fund.ter, { digits: 2 }));
    const [whole, fraction = ""] = fund.aum.split("."); const digits = whole.padStart(3, "0");
    expect(cells("size")[i]).toHaveTextContent(fill(copy.sizeCr, { amount: formatRupees(`${digits.slice(0, -2)}.${digits.slice(-2)}${fraction}`) }));
    expect(cells("plan")[i]).toHaveTextContent(`${exploreCopy.variant.direct}, ${names[fund.category_key]}`);
  });
});
it("uses dashes for missing numeric cells and missing return fragments", () => {
  const data = structuredClone(golden) as CompareResult;
  Object.assign(data.rows[0], { volatility_3y: null, max_drawdown_3y: null, ret_1y: null, ret_3y: null, ret_5y: null, ter: null, aum: null }); setup(data);
  for (const suffix of ["volatility", "drawdown", "cost", "size"]) expect(cells(suffix)[0].textContent).toBe("—");
  expect(cells("returns")[0].textContent).toBe("— / — / —");
  expect(within(cells("bar")[0]).queryByRole("img")).toBeNull();
});
it("scales the positive return bars through inline percentage widths", () => {
  const data = structuredClone(golden) as CompareResult;
  data.rows[0].ret_3y = "12"; data.rows[1].ret_3y = "10"; data.rows[2].ret_3y = null; setup(data);
  const bars = screen.getAllByTestId("ex-compare-bar"); expect(bars).toHaveLength(2);
  expect(bars[0]).toHaveRole("img"); expect(bars[0]).toHaveAccessibleName(`${data.rows[0].name}: ${formatPercent("12", { digits: 1 })}`);
  expect(bars[0].style.width).toBe("100%"); expect(Number.parseFloat(bars[1].style.width)).toBeCloseTo(83.3, 0);
  expect(within(cells("bar")[2]).queryByTestId("ex-compare-bar")).toBeNull();
});
it("draws no bar for negative or null returns", () => {
  const data = structuredClone(golden) as CompareResult; data.rows[0].ret_3y = "-2"; data.rows[1].ret_3y = null; setup(data);
  expect(within(cells("bar")[0]).queryByTestId("ex-compare-bar")).toBeNull(); expect(within(cells("bar")[1]).queryByTestId("ex-compare-bar")).toBeNull();
});
it.each(["no_disclosure", "no_stock_holdings"] as const)("keeps all pair entries when one pair has reason %s", reason => {
  const data = structuredClone(golden) as CompareResult; data.pair_overlaps[1].reason = reason; data.pair_overlaps[0].overlap_pct = "55.6"; setup(data);
  const pairs = screen.getAllByTestId("ex-compare-pair"); expect(pairs).toHaveLength(3);
  expect(pairs[0]).toHaveTextContent(fill(copy.pairLine, { a: data.rows[0].name, b: data.rows[1].name, pct: formatPercent("55.6", { digits: 0 }).replace("%", "") }));
  expect(pairs[1]).toHaveTextContent(fill(copy.pairUnavailable, { a: data.rows[0].name, b: data.rows[2].name, reason: reason === "no_disclosure" ? copy.reasonNoDisclosure : copy.reasonNoStockHoldings }));
  expect(pairs[2]).toHaveTextContent(fill(copy.pairUnavailable, { a: data.rows[1].name, b: data.rows[2].name, reason: copy.reasonNoDisclosure }));
});
it("shows whole portfolio overlap partial floors and consent wording", () => {
  setup(overlap as CompareResult);
  expect(cells("portfolio")[0]).toHaveTextContent(formatPercent("18.00", { digits: 0 }));
  expect(cells("portfolio")[1]).toHaveTextContent(`${exploreCopy.fitCard.chipAtLeast} ${formatPercent("41.00", { digits: 0 })}`);
  expect(cells("portfolio")[2]).toHaveTextContent(`— ${copy.portfolioNeedsConsent}`);
});
it.each([
  ["no_portfolio", copy.portfolioNeedsStatement], ["consent_required", copy.portfolioNeedsConsent],
  ["no_lookthrough", copy.portfolioNotAnalysed], ["no_disclosure", copy.portfolioNoDisclosure], ["unknown", ""],
])("maps unavailable portfolio reason %s without inventing a number", (reason, text) => {
  const data = structuredClone(one) as CompareResult; data.rows[0].portfolio_overlap.reason = reason; setup(data);
  expect(cells("portfolio")[0].textContent?.replace(/\s+/g, " ").trim()).toBe(text ? `— ${text}` : "—");
});
it("shows Yes only for held funds and No for the others", () => {
  const data = structuredClone(golden) as CompareResult; data.rows[0].held = true; setup(data);
  expect(cells("held").map(cell => cell.textContent)).toEqual([copy.yes, copy.no, copy.no]);
});
it.each(["same plan", "mixed plans", "no holdings dates"])("builds the footnote for %s with sorted distinct dates", mode => {
  const data = structuredClone(golden) as CompareResult;
  data.rows[0].holdings_as_of = "2026-10-31"; data.rows[1].holdings_as_of = "2026-09-30"; data.rows[2].holdings_as_of = "2026-10-31";
  if (mode === "mixed plans") data.rows[1].plan_type = "regular";
  if (mode === "no holdings dates") data.rows.forEach(row => { row.holdings_as_of = null; });
  setup(data);
  const start = mode === "mixed plans" ? fill(copy.footnoteDate, { date: formatDate(data.as_of) }) : fill(copy.footnotePlan, { plan: exploreCopy.variant.direct, date: formatDate(data.as_of) });
  const dates = [...new Set(data.rows.map(row => row.holdings_as_of).filter((date): date is string => date !== null))].sort().map(formatDate).join(" and ");
  const expected = [start, copy.footnoteDisclaimer, ...(dates ? [fill(copy.footnoteOverlap, { dates })] : [])].join(" ");
  expect(screen.getByTestId("ex-compare-footnote").textContent).toBe(expected);
});
it("names each remove button with its fund and emits that id", () => {
  const { onRemove } = setup();
  for (const fund of golden.rows) {
    const button = screen.getByRole("button", { name: (n: string) => n === fill(copy.removeFund, { name: fund.name }) });
    expect(button).toHaveTextContent(copy.remove); fireEvent.click(button); expect(onRemove).toHaveBeenLastCalledWith(fund.scheme_id);
  }
});
it("uses a dash for a missing category name and omits a null plan", () => {
  const data = structuredClone(one) as CompareResult; data.rows[0].plan_type = null; setup(data, {});
  expect(cells("plan")[0].textContent).toBe("—");
});
it.each([golden, two, one, overlap])("draws the Top 10 weight and Manager rows between Fund size and the overlap rows for every fixture", fixture => {
  setup(fixture as CompareResult);
  const rows = Array.from(screen.getByTestId("ex-compare-table").querySelectorAll("tbody tr"), row => row.getAttribute("data-testid"));
  const expected = ["ex-compare-row-size", "ex-compare-row-top10", "ex-compare-row-manager", ...(fixture.rows.length >= 2 ? ["ex-compare-row-pairs"] : []), "ex-compare-row-portfolio"];
  expect(rows.slice(rows.indexOf("ex-compare-row-size"), rows.indexOf("ex-compare-row-size") + expected.length)).toEqual(expected);
  for (const [suffix, label] of [["top10", copy.rowTop10], ["manager", copy.rowManager]]) {
    expect(cells(suffix)).toHaveLength(fixture.rows.length);
    const header = within(screen.getByTestId(`ex-compare-row-${suffix}`)).getByRole("rowheader", { name: label });
    expect(header.tagName).toBe("TH"); expect(header).toHaveAttribute("scope", "row"); expect(header.textContent).toBe(label);
    for (const cell of cells(suffix)) expect(cell.tagName).toBe("TD");
  }
});
it("shows the Top 10 weight as a whole percent of the given string", () => {
  setup();
  golden.rows.forEach((row, i) => {
    if (row.top10_weight !== null) expect(cells("top10")[i].textContent).toBe(formatPercent(row.top10_weight, { digits: 0 }));
  });
  cleanup();
  const data = structuredClone(golden) as CompareResult;
  const values = ["46.4", "46.5", "0.000000"];
  data.rows.forEach((row, i) => { row.top10_weight = values[i]; }); setup(data);
  values.forEach((value, i) => expect(cells("top10")[i].textContent).toBe(formatPercent(value, { digits: 0 })));
  expect(cells("top10")[2].textContent).not.toBe("—");
});
it("shows a dash, never a zero, when Top 10 weight is missing", () => {
  setup();
  const missing = cells("top10")[2].textContent?.replace(/\s+/g, " ").trim();
  expect(missing).toBe(`— ${copy.portfolioNoDisclosure}`); expect(missing).not.toMatch(/\b0\b/);
  cleanup();
  const data = structuredClone(one) as CompareResult;
  data.rows[0].top10_weight = null; data.rows[0].holdings_as_of = "2026-10-31"; setup(data);
  expect(cells("top10")[0].textContent).toBe("—");
});
it("shows the manager name with the start year, the name alone, or Not available yet", () => {
  setup();
  expect(cells("manager")[0].textContent).toBe(`${golden.rows[0].manager_name}, ${golden.rows[0].manager_since!.slice(0, 4)}`);
  expect(cells("manager")[1].textContent).toBe(golden.rows[1].manager_name);
  expect(cells("manager")[2].textContent).toBe(copy.managerNotAvailable);
});
it.each([["2019-04-01", "2019"], ["2020-01-01", "2020"], ["2019-12-31", "2019"]])("takes the manager year from the date text without a Date object", (date, year) => {
  const data = structuredClone(one) as CompareResult;
  data.rows[0].manager_name = "Example Manager A"; data.rows[0].manager_since = date; setup(data);
  expect(cells("manager")[0].textContent).toBe(`${data.rows[0].manager_name}, ${year}`);
});
it("shows Not available yet when there is no manager even if a start date exists", () => {
  const data = structuredClone(one) as CompareResult;
  data.rows[0].manager_name = null; data.rows[0].manager_since = "2019-04-01"; setup(data);
  expect(cells("manager")[0].textContent).toBe(copy.managerNotAvailable);
});
it("keeps the API order in the Top 10 and Manager rows", () => {
  setup({ ...golden, rows: [...golden.rows].reverse() } as CompareResult);
  expect(cells("manager").map(cell => cell.textContent)).toEqual([
    copy.managerNotAvailable, golden.rows[1].manager_name,
    `${golden.rows[0].manager_name}, ${golden.rows[0].manager_since!.slice(0, 4)}`,
  ]);
  expect(cells("top10")[0].textContent?.replace(/\s+/g, " ").trim()).toBe(`— ${copy.portfolioNoDisclosure}`);
});
