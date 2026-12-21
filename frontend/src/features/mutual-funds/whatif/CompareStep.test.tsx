import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { CompareStep } from "./CompareStep";
import { comparePdf } from "../fixtures/whatIfFixtures";
it("03/7 prints the comparison, outlines the chosen cell and shows ten annual bars", () => {
  render(<CompareStep {...comparePdf} onSaveJournal={vi.fn()} onChangeAssumptions={vi.fn()} />);
  expect(screen.getByTestId("mf-wi-after-tax-row")).toHaveTextContent("+₹4,35,844");
  expect(screen.getByTestId("mf-wi-break-even")).toHaveTextContent("11.15% a year");
  expect(screen.getByTestId("mf-wi-break-even")).toHaveTextContent("₹33,234");
  const selected = screen.getByTestId("mf-wi-grid-cell-2-3");
  expect(selected.style.outline).not.toBe(""); expect(selected).toHaveTextContent("+4.36");
  expect(screen.getAllByTestId("mf-wi-grid-pos").length).toBeGreaterThan(0);
  expect(screen.getAllByTestId("mf-wi-grid-neg").length).toBeGreaterThan(0);
  expect(within(screen.getByTestId("mf-wi-year-bars")).getByTestId("mf-wi-year-bar-2")).toHaveTextContent("0.4");
  for (let n = 1; n <= 10; n++) expect(screen.getByTestId(`mf-wi-year-bar-${n}`)).toBeInTheDocument();
});
it("03/8 delegates saving; PDF stays disabled until its report host is supplied", () => {
  const onSaveJournal = vi.fn(); const onSaveReport = vi.fn();
  const { rerender } = render(<CompareStep {...comparePdf} onSaveJournal={onSaveJournal} onChangeAssumptions={vi.fn()} />);
  fireEvent.click(screen.getByTestId("mf-wi-save-journal")); expect(onSaveJournal).toHaveBeenCalledOnce();
  expect(screen.getByTestId("mf-wi-save-pdf")).toHaveAttribute("aria-disabled", "true");
  expect(screen.getByTestId("mf-wi-save-pdf")).toHaveAttribute("title", "Finish the comparison to download it.");
  rerender(<CompareStep {...comparePdf} onSaveJournal={onSaveJournal} onChangeAssumptions={vi.fn()} onSaveReport={onSaveReport} />);
  fireEvent.click(screen.getByTestId("mf-wi-save-pdf")); expect(onSaveReport).toHaveBeenCalledOnce();
});
