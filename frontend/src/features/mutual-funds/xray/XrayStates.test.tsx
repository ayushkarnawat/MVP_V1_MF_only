import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { failedLoad, loaded } from "../testing";
import { XrayView } from "./XrayView";
import { XrayStates } from "./XrayStates";
import * as fx from "./fixtures/xrayFixtures";
import * as copy from "./xrayCopy";
import type { FundXray } from "./xrayTypes";

function mount(xray: FundXray, selectedFundId: string) {
  const onSelectFund = vi.fn();
  const result = render(<XrayView data={loaded(xray)} selectedFundId={selectedFundId} mode="funds" sectorFocus={false} onSelectFund={onSelectFund} onModeChange={vi.fn()} onSectorFocusChange={vi.fn()} />);
  return { ...result, onSelectFund };
}

it("state 6: quiet Beacon keeps sectors and omits the change table", () => {
  mount(fx.fxNoChanges, "beacon");
  expect(screen.getByTestId("mf-xr-summary")).toHaveTextContent("No holding moved by 0.25% or more. All 32 stocks are the same as in October.");
  expect(screen.getByTestId("mf-xr-quiet")).toHaveTextContent("A quiet month for Beacon Large Cap");
  expect(screen.getByTestId("mf-xr-quiet")).toHaveTextContent("Largest small moves: HDFC Bank +0.2%, Reliance −0.2%, TCS +0.1%.");
  expect(screen.getByTestId("mf-xr-heat")).toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-change-table")).not.toBeInTheDocument();
});

it("state 7: unavailable text and one working Open button per other fund", () => {
  const { onSelectFund } = mount(fx.fxHoldingsNotAvailable, "crest");
  expect(screen.getByTestId("mf-xr-hero-sentence")).toHaveTextContent("Two of your top 3 funds made 11 changes. Crest Mid Cap’s holdings aren’t available yet.");
  const panel = screen.getByTestId("mf-xr-unavailable");
  expect(panel).toHaveTextContent("Crest Mid Cap’s holdings aren’t available yet");
  expect(panel).toHaveTextContent("Crest Mutual Fund doesn’t publish its monthly holdings in a file we can read yet. We’re working on it, and its X-Ray will appear here as soon as we can.");
  expect(within(panel).getAllByRole("button")).toHaveLength(2);
  fireEvent.click(within(panel).getByRole("button", { name: "Open Alpha Flexi Cap" }));
  expect(onSelectFund).toHaveBeenCalledWith("alpha");
  expect(within(panel).getByRole("button", { name: "Open Beacon Large Cap" })).toBeInTheDocument();
});

it("state 8: one-month body and current-holdings link", () => {
  mount(fx.fxOneMonth, "beacon");
  expect(screen.getByTestId("mf-xr-one-month")).toHaveTextContent("One month so far for Beacon Large Cap");
  expect(screen.getByTestId("mf-xr-one-month")).toHaveTextContent("We have its November 2026 holdings but no earlier month to compare with. Its X-Ray appears after the December disclosure, usually by 10 December.");
  expect(screen.getByRole("link", { name: "See its current holdings" })).toHaveAttribute("href", expect.stringContaining("beacon"));
  expect(screen.queryByTestId("mf-xr-change-table")).not.toBeInTheDocument();
});

it("state 11: skeleton preserves shape with only the standard line and view switch copy", () => {
  render(<XrayView data={fx.fxLoading} selectedFundId={null} mode="funds" sectorFocus={false} onSelectFund={vi.fn()} onModeChange={vi.fn()} onSectorFocusChange={vi.fn()} />);
  expect(screen.getByTestId("mf-xr-skeleton")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-skeleton").textContent).toBe("");
  expect(screen.getByLabelText(copy.loadingLabel)).toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-hero-sentence")).not.toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-change-table")).not.toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-disclaimer")).toHaveTextContent(copy.standardLine);
});

it("error: Retry calls the loader’s retry", () => {
  const data = failedLoad<FundXray>();
  render(<XrayStates data={data} />);
  expect(screen.getByTestId("mf-xr-error")).toHaveTextContent(copy.errorTitle);
  fireEvent.click(screen.getByRole("button", { name: copy.retry }));
  expect(data.retry).toHaveBeenCalledTimes(1);
});

it("empty: explains the need for an equity fund with value", () => {
  render(<XrayStates data={loaded({ ...fx.fxEquityDefault, funds: [] })} />);
  expect(screen.getByText(copy.emptyText)).toBeInTheDocument();
});

it.each([
  [fx.fxEquityDefault, "alpha"], [fx.fxAnotherFund, "crest"], [fx.fxSectorFocus, "alpha"],
  [fx.fxExposure, "alpha"], [fx.fxMemberPriya, "echo"], [fx.fxNoChanges, "beacon"],
  [fx.fxHoldingsNotAvailable, "crest"], [fx.fxOneMonth, "beacon"], [fx.fxRenamedDemerged, "alpha"], [fx.fxDebtInTop3, "alpha"],
] as const)("every loaded state ends with the standard line", (xray, id) => {
  const { container } = mount(xray, id);
  expect(screen.getByTestId("mf-xr-disclaimer")).toHaveTextContent(copy.standardLine);
  expect(container.textContent).not.toMatch(/Illustrative data|\bpp\b|\p{Extended_Pictographic}/u);
});
