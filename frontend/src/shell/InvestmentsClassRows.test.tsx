import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import { InvestmentsClassRows } from "./InvestmentsClassRows";
import { paths } from "./nav/paths";
import { formatCompactRupees, formatPercent } from "../lib/format";

const rows = [
  { key: "gold", value: "3960000.00", share: "4.5", invested: "1300000.00", gain: "2660000.00", xirr: "20.7" },
  { key: "real_estate", value: "64000000.00", share: "72.7", invested: "31000000.00", gain: "33000000.00", xirr: null },
] as const;

it("Investments rows show value and share (S2)", () => {
  render(<MemoryRouter><table><tbody><InvestmentsClassRows rows={rows} /></tbody></table></MemoryRouter>);
  expect(screen.getAllByRole("row")).toHaveLength(2);
  for (const [index, label, href] of [[0, "Gold", paths.gold()], [1, "Real Estate", paths.realEstate()]] as const) {
    const row = within(screen.getByRole("row", { name: new RegExp(label) }));
    const data = rows[index];
    expect(row.getByRole("link", { name: label })).toHaveAttribute("href", href);
    const cells = row.getAllByRole("cell");
    expect(cells).toHaveLength(6);
    expect(cells[1]).toHaveTextContent(formatCompactRupees(data.value));
    expect(cells[2]).toHaveTextContent(formatPercent(data.share));
    expect(cells[3]).toHaveTextContent(formatCompactRupees(data.invested));
    expect(cells[4]).toHaveTextContent(formatCompactRupees(data.gain));
    expect(cells[5]).toHaveTextContent(data.xirr === null ? "–" : formatPercent(data.xirr));
    expect(row.queryByText(/Soon/i)).not.toBeInTheDocument();
  }
  expect(screen.queryByText("new")).not.toBeInTheDocument();
  expect(screen.getByText("net of loans")).toBeInTheDocument();
});
