import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { XraySectorHeat } from "./XraySectorHeat";
import { fxAnotherFund, fxSectorFocus } from "./fixtures/xrayFixtures";

it("has four month columns and a +2.1 cell using token colour-mix at alpha .63", () => {
  render(<XraySectorHeat fund={fxAnotherFund.funds[2]} sectorFocus={false} onSectorFocusChange={vi.fn()} />);
  const heat = screen.getByTestId("mf-xr-heat");
  expect(within(heat).getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(["Sector", "Weight now", "Aug", "Sep", "Oct", "Nov"]);
  expect(screen.getAllByTestId("mf-xr-heat-cell")).toHaveLength(20);
  const cell = screen.getAllByTestId("mf-xr-heat-cell").find(item => item.textContent === "+2.1");
  expect(cell).toBeDefined();
  expect(cell?.getAttribute("style")).toMatch(/color-mix\(.*var\(--[^)]+\).*63%/);
  expect(cell?.getAttribute("style")).not.toMatch(/\brgba?\(|#[0-9a-f]{3,8}\b/i);
});

it("state 3: focus shows stock detail and both exact trend sentences", () => {
  const onSectorFocusChange = vi.fn();
  render(<XraySectorHeat fund={fxSectorFocus.funds[0]} sectorFocus={true} onSectorFocusChange={onSectorFocusChange} />);
  expect(screen.getByText("Hover a cell for the stocks behind it")).toBeInTheDocument();
  expect(screen.getByRole("columnheader", { name: "Behind the November move" })).toBeInTheDocument();
  for (const text of ["ICICI Bank +0.3", "Infosys −1.1", "Larsen & Toubro +1.4", "Bharti Airtel new, 1.8", "Asian Paints exited"]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-trend-steady")).toHaveTextContent("IT has fallen four months in a row: 14.5% in July to 12.1% now.");
  expect(screen.getByTestId("mf-xr-trend-newest")).toHaveTextContent("Telecom went from 2.2% to 4.0% in one month, mostly Bharti Airtel.");
  fireEvent.click(screen.getAllByTestId("mf-xr-heat-cell")[0]);
  expect(onSectorFocusChange).toHaveBeenCalledWith(false);
});
