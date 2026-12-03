import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { CostsStep } from "./CostsStep";
import { costsPdf, exitLoadUnknown, slabMissing } from "../fixtures/whatIfFixtures";
it("03/3 displays eight cost rows with server rules and the reinvestable total", () => {
  render(<CostsStep {...costsPdf} onDraftChange={vi.fn()} onNext={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getAllByTestId("mf-wi-cost-row")).toHaveLength(8);
  expect(screen.getByTestId("mf-wi-cost-total")).toHaveTextContent("₹9,71,221");
  expect(screen.getByText("Costs ₹28,779 (2.9%)")).toBeInTheDocument();
  expect(screen.getByText("4% of ₹26,365")).toBeInTheDocument();
});
it("03/4 blocks an unknown exit load until explicit input", () => {
  const onDraftChange = vi.fn();
  const { rerender } = render(<CostsStep {...exitLoadUnknown} onDraftChange={onDraftChange} onNext={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByText("Next: assumptions")).toHaveAttribute("aria-disabled", "true");
  expect(screen.getByTestId("mf-wi-exit-load-error")).toHaveTextContent("Required to continue");
  fireEvent.change(screen.getByTestId("mf-wi-exit-load-input"), { target: { value: "1" } }); expect(onDraftChange).toHaveBeenCalled();
  fireEvent.click(screen.getByTestId("mf-wi-exit-load-none")); expect(onDraftChange).toHaveBeenCalledTimes(2);
  rerender(<CostsStep {...costsPdf} draft={{ ...costsPdf.draft, overrides: { ...costsPdf.draft.overrides, no_exit_load: [costsPdf.request.sells[0].scheme_id] } }} onDraftChange={onDraftChange} onNext={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByText("Next: assumptions")).not.toHaveAttribute("aria-disabled", "true");
});
it("withholds the tax total when a slab is missing", () => {
  render(<CostsStep {...slabMissing} onDraftChange={vi.fn()} onNext={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByText("add your slab")).toBeInTheDocument(); expect(screen.queryByTestId("mf-wi-cost-total")).toBeNull();
});
it.each([
  ["2026-11-20", "Rates as on 20 Nov 2026 from the CA-approved rule table. Debt and specified funds would use your slab rate."],
  ["2026-02-30", ""],
])("formats the rule date through the shared date policy (%s)", (rates_as_on, expected) => {
  render(<CostsStep {...costsPdf} response={{ ...costsPdf.response, settings_used: { ...costsPdf.response.settings_used, rates_as_on } }} onDraftChange={vi.fn()} onNext={vi.fn()} onBack={vi.fn()} />);
  if (expected) expect(screen.getByTestId("mf-wi-rates-as-on").textContent).toBe(expected);
  else expect(screen.queryByTestId("mf-wi-rates-as-on")).toBeNull();
});
