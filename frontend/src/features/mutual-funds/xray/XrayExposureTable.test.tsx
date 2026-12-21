import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { XrayExposureTable } from "./XrayExposureTable";
import { fxExposure } from "./fixtures/xrayFixtures";
import { barWidthPct } from "./xrayLogic";

it("state 4: keeps all nine response rows, caused-by flags and exposure-width bars", () => {
  render(<XrayExposureTable exposure={fxExposure.exposure} pair={fxExposure.pair} />);
  const table = screen.getByTestId("mf-xr-exposure-table");
  expect(within(table).getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(["Stock", "Sector", "Oct (of your MFs)", "Nov", "Change", "Caused by"]);
  const rows = within(table).getAllByRole("row").slice(1);
  expect(rows).toHaveLength(9);
  for (const [index, row] of rows.entries()) {
    const expected = fxExposure.exposure.rows[index];
    expect(row).toHaveTextContent(expected.name);
    const bar = within(row).getByTestId("mf-xr-bar");
    expect(bar).toHaveStyle({ width: `${barWidthPct(expected.delta, 125)}%` });
    expect(bar).toHaveAttribute("data-direction", expected.delta.startsWith("-") ? "down" : "up");
  }
  expect(within(rows[0]).getByText("Alpha (new)")).toBeInTheDocument();
  expect(within(rows[6]).getByText("Alpha (exited)")).toBeInTheDocument();
  expect(screen.getByText(/Only your 3 largest equity funds are X-Rayed, so this is not your full stock exposure/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Across your portfolio" })).toBeInTheDocument();
});
