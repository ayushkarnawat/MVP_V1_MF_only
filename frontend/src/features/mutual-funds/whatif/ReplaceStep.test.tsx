import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ReplaceStep } from "./ReplaceStep";
import { replacementCrestDelta } from "../fixtures/whatIfFixtures";
it("03/2 displays server amounts and forwards edits without client money arithmetic", () => {
  const onDraftChange = vi.fn();
  render(<ReplaceStep {...replacementCrestDelta} onDraftChange={onDraftChange} onNext={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByTestId("mf-wi-buy-amount-0")).toHaveTextContent("₹5,82,733");
  expect(screen.getByTestId("mf-wi-buy-amount-1")).toHaveTextContent("₹3,88,488");
  expect(screen.getByTestId("mf-wi-buy-total")).toHaveTextContent("₹9,71,221");
  fireEvent.change(screen.getByTestId("mf-wi-buy-split-0"), { target: { value: "55" } }); expect(onDraftChange).toHaveBeenCalled();
});
it("does not recompute a server-supplied allocation from the entered percentage", () => {
  const response = { ...replacementCrestDelta.response, buy_amounts: replacementCrestDelta.response.buy_amounts.map((buy, i) => i === 0 ? { ...buy, amount: "582734" } : buy) };
  render(<ReplaceStep {...replacementCrestDelta} response={response} onDraftChange={vi.fn()} onNext={vi.fn()} onBack={vi.fn()} />);
  expect(screen.getByTestId("mf-wi-buy-amount-0")).toHaveTextContent("₹5,82,734");
});
