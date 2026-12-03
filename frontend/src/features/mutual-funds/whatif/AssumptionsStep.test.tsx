import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { AssumptionsStep } from "./AssumptionsStep";
import { assumptionsEmpty } from "../fixtures/whatIfFixtures";
it("03/6 leaves both returns blank; horizon offers 1–30 with 10 selected", () => {
  const onDraftChange = vi.fn();
  const { rerender } = render(<AssumptionsStep {...assumptionsEmpty} onDraftChange={onDraftChange} onCompare={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByTestId("mf-wi-keep-cagr")).toHaveValue(""); expect(screen.getByTestId("mf-wi-switch-cagr")).toHaveValue("");
  expect(screen.getByTestId("mf-wi-horizon")).toHaveValue("10");
  expect(screen.getAllByRole("option").map(x => (x as HTMLOptionElement).value)).toEqual(Array.from({ length: 30 }, (_, i) => String(i + 1)));
  expect(screen.getByTestId("mf-wi-compare-btn")).toHaveAttribute("aria-disabled", "true");
  fireEvent.change(screen.getByTestId("mf-wi-keep-cagr"), { target: { value: "11" } }); expect(onDraftChange).toHaveBeenCalled();
  rerender(<AssumptionsStep {...assumptionsEmpty} draft={{ ...assumptionsEmpty.draft, keepCagr: "11", switchCagr: "13" }} onDraftChange={onDraftChange} onCompare={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByTestId("mf-wi-compare-btn")).not.toHaveAttribute("aria-disabled", "true");
});
