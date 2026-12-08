import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { TopFiveList } from "./TopFiveList";
import type { CategorySummary, ExploreMeasure } from "../types";
import { exploreCopy, exploreHomeV3Copy as copy } from "../exploreCopy";
import { formatPercent } from "@/lib/format";
import { formatDate } from "../exploreFormat";
import data from "../fixtures/categories_groups.json";
import flags from "../fixtures/categories_flags_on.json";
const category = data.rows[0] as CategorySummary;
function mount(c = category, measure: ExploreMeasure = "ret_3y") {
  const onMeasure = vi.fn();
  const view = renderInShell(<TopFiveList category={c} measure={measure} onMeasure={onMeasure} asOf={data.as_of} />);
  return { ...view, onMeasure };
}
it.each([
  ["ret_3y", "criterion3y"], ["ret_1y", "criterion1y"], ["ret_5y", "criterion5y"], ["risk_adjusted", "criterionRisk"],
] as const)("shows the category link and heading for %s", (measure, criterion) => {
  mount(category, measure);
  expect(screen.getByTestId("ex-home-top5-heading")).toHaveTextContent(copy.heading.replace("{category}", category.name).replace("{criterion}", copy[criterion]));
  expect(screen.getByTestId("ex-home-top5-link")).toHaveAttribute("href", `/explore/categories/${category.key}`);
  if (measure !== "risk_adjusted") {
    for (const [i, row] of screen.getAllByTestId("ex-home-top5-row").entries()) expect(row).toHaveTextContent(formatPercent(category.top_funds[i][measure]));
  }
});
it("changes the measure through the segmented buttons", () => {
  const { onMeasure } = mount();
  const controls = screen.getAllByTestId("ex-home-measure");
  expect(controls.map(c => c.textContent)).toEqual([copy.measure3y, copy.measure1y, copy.measure5y, copy.measureRisk]);
  fireEvent.click(controls[1]); expect(onMeasure).toHaveBeenCalledExactlyOnceWith("ret_1y");
});
it("shows five position numbers logos links and the held badge", () => {
  mount();
  const rows = screen.getAllByTestId("ex-home-top5-row"); expect(rows).toHaveLength(5);
  for (const [i, row] of rows.entries()) {
    expect(within(row).getByText(String(i + 1), { exact: true })).toBeVisible();
    expect(within(row).getByTestId("scheme-logo")).toBeVisible();
    expect(within(row).getByRole("link")).toHaveAttribute("href", `/explore/funds/${category.top_funds[i].scheme_id}`);
    if (i === 0) expect(within(row).getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
    else expect(within(row).queryByTestId("ex-held-badge")).toBeNull();
  }
});
it("shows fewer than five without padding", () => {
  mount(data.rows[1] as CategorySummary);
  expect(screen.getAllByTestId("ex-home-top5-row")).toHaveLength(3);
});
it("shows the index note", () => {
  mount({ ...category, notes: ["index_fund"] });
  expect(screen.getByTestId("ex-home-top5")).toHaveTextContent(copy.indexNote);
});
it("uses the dated 3Y footnote and category average only for that measure", () => {
  const { unmount } = mount();
  expect(screen.getByTestId("ex-home-top5-note")).toHaveTextContent(copy.footnote.replace("{date}", formatDate(data.as_of)).replace("{average}", formatPercent(category.average_ret_3y)));
  unmount(); mount(category, "ret_1y");
  expect(screen.getByTestId("ex-home-top5-note")).toHaveTextContent(copy.footnote1y.replace("{date}", formatDate(data.as_of)));
  expect(screen.getByTestId("ex-home-top5-note")).not.toHaveTextContent(formatPercent(category.average_ret_3y));
});
it.each([data, flags])("ignores stored score and rank values", fixture => {
  const { container } = mount(fixture.rows[0] as CategorySummary);
  expect(container.querySelector('[data-testid^="ex-score-"], [data-testid^="ex-rank-"]')).toBeNull();
  expect(container).not.toHaveTextContent(/\b(?:score|rank)\b/i);
  for (const row of fixture.rows[0].top_funds) {
    if (row.rank !== null) expect(container).not.toHaveTextContent(String(row.rank));
    if (row.score !== null) expect(container).not.toHaveTextContent(row.score);
  }
});
it("shows the empty category message", () => {
  mount({ ...category, top_funds: [] });
  expect(screen.getByTestId("ex-home-empty")).toHaveTextContent(copy.emptyCategory.replace("{years}", "3 years"));
  expect(screen.queryByTestId("ex-home-top5-row")).toBeNull();
});
