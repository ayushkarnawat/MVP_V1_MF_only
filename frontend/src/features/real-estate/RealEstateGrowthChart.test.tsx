import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { formatCompactRupees, formatDate } from "../../lib/format";
import growth from "./fixtures/re_growth.json";
import { RealEstateGrowthChart } from "./RealEstateGrowthChart";

afterEach(cleanup);

it("growth chart renders three series (R12)", () => {
  render(<RealEstateGrowthChart data={growth} />);
  expect(screen.getByText("Growth over time")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Both" }));
  expect(screen.getByRole("button", { name: "Both" })).toHaveAttribute("aria-pressed", "true");
  const chart = screen.getByTestId("re-growth-chart");
  expect(within(chart).getByRole("img", { name: "Growth over time" })).toBeInTheDocument();
  expect(within(chart).getAllByTestId("re-growth-series").map(line => line.getAttribute("data-key"))).toEqual(["gross_value", "net_value", "invested"]);
  expect(within(chart).getAllByTestId("re-growth-series")[2]).toHaveAttribute("data-curve", "step");
  for (const label of ["Gross value", "Net of loans (loan balance history estimated from EMI where not updated)", "Invested cost"]) {
    expect(within(screen.getByTestId("re-growth-legend")).getByText(label)).toBeInTheDocument();
  }
  const rows = within(screen.getByTestId("re-growth-table")).getAllByRole("row").slice(1);
  expect(rows).toHaveLength(growth.points.length);
  for (const [index, point] of growth.points.entries()) {
    expect(within(rows[index]).getAllByRole("cell").map(cell => cell.textContent)).toEqual([
      formatDate(point.date), formatCompactRupees(point.gross_value), point.net_value === null ? "–" : formatCompactRupees(point.net_value), formatCompactRupees(point.invested),
    ]);
  }
});
