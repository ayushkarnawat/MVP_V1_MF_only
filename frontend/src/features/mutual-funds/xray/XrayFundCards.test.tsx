import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { expectInteractivity } from "../testing";
import { XrayFundCards } from "./XrayFundCards";
import { fxEquityDefault, fxHoldingsNotAvailable } from "./fixtures/xrayFixtures";

it("shows three ranked cards, five-cell strips and counts; selection calls back", () => {
  const onSelectFund = vi.fn();
  const { container } = render(<XrayFundCards funds={fxEquityDefault.funds} memberName={null} selectedFundId="alpha" onSelectFund={onSelectFund} />);
  for (let n = 1; n <= 3; n++) expect(screen.getByTestId(`mf-xr-card-${n}`)).toHaveTextContent(`YOUR #${n} EQUITY FUND`);
  expect(screen.getByTestId("mf-xr-card-1")).toHaveTextContent("₹11.25 L · 23% of your MFs");
  expect(screen.getByTestId("mf-xr-card-1")).toHaveTextContent("+2 new");
  expect(screen.getByTestId("mf-xr-card-1")).toHaveTextContent("−1 exited");
  expect(screen.getByTestId("mf-xr-card-1")).toHaveTextContent("3 moved");
  expect(screen.getByTestId("mf-xr-card-2")).toHaveTextContent("No changes this month");
  expect(screen.getAllByTestId("mf-xr-card-strip")).toHaveLength(3);
  for (const strip of screen.getAllByTestId("mf-xr-card-strip")) expect(strip.querySelectorAll("[title]")).toHaveLength(5);
  fireEvent.click(screen.getByTestId("mf-xr-card-3"));
  expect(onSelectFund).toHaveBeenCalledWith("crest");
  expectInteractivity(container);
});

it("state 7: unavailable selected card remains clickable and is dimmed to .72", () => {
  render(<XrayFundCards funds={fxHoldingsNotAvailable.funds} memberName={null} selectedFundId="crest" onSelectFund={vi.fn()} />);
  expect(screen.getByTestId("mf-xr-card-3")).toHaveStyle({ opacity: "0.72" });
  expect(screen.getByTestId("mf-xr-card-3")).toHaveTextContent("Holdings not available");
  expect(screen.getByTestId("mf-xr-card-3")).toHaveAttribute("aria-pressed", "true");
});
