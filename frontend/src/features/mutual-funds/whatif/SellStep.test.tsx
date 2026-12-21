import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { SellStep } from "./SellStep";
import { sellStepBeacon } from "../fixtures/whatIfFixtures";
import { expectInteractivity } from "../testing";
import { PLEDGES_NOT_CHECKED } from "./whatIfCopy";
it("03/1 shows FIFO lots, grandfathering and facts without inferring timings", () => {
  const { container } = render(<SellStep {...sellStepBeacon} onDraftChange={vi.fn()} onNext={vi.fn()} />);
  expect(screen.getAllByTestId("mf-wi-lot-row")).toHaveLength(3);
  for (const text of ["Long · grandfathered", "Long", "Short", "31 Jan 2018 value (paid ₹1,95,000)", "Lot 3: exit load ends in 202 days", "Lot 3: becomes long-term in 203 days", "Facts only. No advice on timing."]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.getByText("₹2,60,000")).toBeInTheDocument();
  expect(screen.getByText("Next: choose replacement")).toBeInTheDocument(); expectInteractivity(container);
});
it("shows the CAS-only pledge caveat without claiming units are unpledged", () => {
  render(<SellStep {...sellStepBeacon} response={{ ...sellStepBeacon.response, facts: [PLEDGES_NOT_CHECKED] }} onDraftChange={vi.fn()} onNext={vi.fn()} />);
  expect(screen.getByText(PLEDGES_NOT_CHECKED)).toBeInTheDocument();
});
it("does not show the 'Sell from another fund too' button, which has no behaviour behind it", () => {
  render(<SellStep {...sellStepBeacon} onDraftChange={vi.fn()} onNext={vi.fn()} />);
  expect(screen.queryByTestId("mf-wi-add-sell")).not.toBeInTheDocument();
  expect(screen.queryByText("Sell from another fund too")).not.toBeInTheDocument();
});

it("runs_on_enter", () => {
  const onCalculate = vi.fn();
  const onNext = vi.fn();
  render(<SellStep {...sellStepBeacon} onDraftChange={vi.fn()} onNext={onNext} onCalculate={onCalculate} />);
  fireEvent.keyDown(screen.getByTestId("mf-wi-sell-amount"), { key: "Enter" });
  expect(onCalculate).toHaveBeenCalledTimes(1);
  expect(onNext).not.toHaveBeenCalled();
});

it("runs_on_button", () => {
  const onCalculate = vi.fn();
  render(<SellStep {...sellStepBeacon} onDraftChange={vi.fn()} onNext={vi.fn()} onCalculate={onCalculate} />);
  fireEvent.click(screen.getByTestId("qf-whatif-show-result"));
  expect(onCalculate).toHaveBeenCalledTimes(1);
});
