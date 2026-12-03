import { useState } from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { PrintModeProvider } from "../../../lib/printMode";
import { loaded, expectInteractivity } from "../testing";
import { XrayView } from "./XrayView";
import { fxDebtInTop3, fxEquityDefault, fxExposure, fxMemberPriya } from "./fixtures/xrayFixtures";
import { standardLine } from "./xrayCopy";
import type { FundXray } from "./xrayTypes";

function Harness({ xray = fxEquityDefault }: { xray?: FundXray }) {
  const [selectedFundId, select] = useState(xray.funds[0]?.scheme_id ?? null);
  const [mode, setMode] = useState<"funds" | "exposure">("funds");
  const [sectorFocus, setFocus] = useState(false);
  return <XrayView data={loaded(xray)} selectedFundId={selectedFundId} mode={mode} sectorFocus={sectorFocus} onSelectFund={select} onModeChange={setMode} onSectorFocusChange={setFocus} />;
}

it("state 1: shows the hero, three chips, three cards and Alpha’s panel", () => {
  const { container } = render(<Harness />);
  expect(screen.getByTestId("mf-xr-view")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-hero-sentence")).toHaveTextContent("Your top 3 funds made 14 changes. For you, Telecom rose 0.3% and IT fell 0.4%.");
  expect(screen.getAllByTestId("mf-xr-chip")).toHaveLength(3);
  expect(screen.getByTestId("mf-xr-cards")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-panel")).toHaveTextContent("Alpha Flexi Cap");
  expect(screen.getByTestId("mf-xr-disclaimer")).toHaveTextContent(standardLine);
  expectInteractivity(container);
});

it("state 2: card 1 is selected by default; clicking card 3 shows Crest’s panel", () => {
  render(<Harness />);
  expect(screen.getByTestId("mf-xr-card-1")).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("mf-xr-card-1")).toHaveAttribute("data-selected", "true");
  fireEvent.click(screen.getByTestId("mf-xr-card-3"));
  expect(screen.getByTestId("mf-xr-card-3")).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("mf-xr-card-1")).toHaveAttribute("aria-pressed", "false");
  expect(screen.getByTestId("mf-xr-panel")).toHaveTextContent("Crest Mid Cap");
  expect(screen.getByTestId("mf-xr-panel")).toHaveTextContent("Persistent Systems");
});

it("state 3: heat-cell click opens sector focus; Escape and a second click close it", () => {
  render(<Harness />);
  fireEvent.click(screen.getAllByTestId("mf-xr-heat-cell")[0]);
  expect(screen.getByTestId("mf-xr-trend-steady")).toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-change-table")).not.toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-bars")).not.toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-banner")).not.toBeInTheDocument();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(screen.getByTestId("mf-xr-change-table")).toBeInTheDocument();
  fireEvent.click(screen.getAllByTestId("mf-xr-heat-cell")[0]);
  fireEvent.click(screen.getAllByTestId("mf-xr-heat-cell")[0]);
  expect(screen.queryByTestId("mf-xr-trend-steady")).not.toBeInTheDocument();
});

it("state 4: Your exposure replaces the panel and keeps the hero and cards", () => {
  render(<Harness xray={fxExposure} />);
  fireEvent.click(screen.getByTestId("mf-xr-switch-exposure"));
  expect(screen.getByTestId("mf-xr-switch-exposure")).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("mf-xr-exposure-table")).toBeInTheDocument();
  expect(screen.queryByTestId("mf-xr-panel")).not.toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-hero-sentence")).toHaveTextContent("Across your 3 largest funds, 9 stocks moved 0.1% or more in your portfolio.");
  expect(screen.getByTestId("mf-xr-cards")).toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-xr-switch-funds"));
  expect(screen.getByTestId("mf-xr-panel")).toBeInTheDocument();
});

it("state 5: member wording and funds come from the member fixture", () => {
  render(<Harness xray={fxMemberPriya} />);
  expect(screen.getByTestId("mf-xr-hero-eyebrow")).toHaveTextContent("What moved in Priya’s top funds · October → November 2026 disclosures");
  expect(screen.getByTestId("mf-xr-hero-sentence")).toHaveTextContent("Priya’s top 3 funds made 12 changes. For Priya, Healthcare rose 0.4%.");
  expect(screen.getByTestId("mf-xr-card-1")).toHaveTextContent("₹4.10 L · 38% of Priya’s MFs");
  expect(screen.getByText("of Priya’s portfolio")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-card-1")).toHaveTextContent("Echo ELSS Tax Saver");
  expect(screen.getByTestId("mf-xr-card-3")).toHaveTextContent("Gamma Small Cap");
});

it("state 10: skipped debt appears above the hero and never takes an equity card", () => {
  render(<Harness xray={fxDebtInTop3} />);
  const note = screen.getByTestId("mf-xr-skipped-note");
  expect(note).toHaveTextContent("Delta Short Duration (₹6.10 L, your #3 fund) is a debt fund, so it isn’t X-Rayed: debt funds hold bonds, not stocks, and have no sectors. Crest Mid Cap, your next-largest equity fund, is shown instead.");
  expect(note.compareDocumentPosition(screen.getByTestId("mf-xr-hero")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(within(screen.getByTestId("mf-xr-cards")).queryByText("Delta Short Duration")).not.toBeInTheDocument();
});

it("print renders hero and all three fund panels in order without controls", () => {
  const { container } = render(<PrintModeProvider value={{ folios: "masked", dataDates: true }}><Harness /></PrintModeProvider>);
  expect(screen.getByTestId("mf-xr-hero")).toBeInTheDocument();
  for (const [index, fund] of fxEquityDefault.funds.entries()) {
    const block = screen.getByTestId(`mf-xr-print-fund-${index + 1}`);
    expect(block).toHaveAttribute("data-print-block");
    expect(block).toHaveTextContent(fund.name);
  }
  expect([...container.querySelectorAll("[data-print-block]")].map(block => block.getAttribute("data-testid"))).toEqual(["mf-xr-print-fund-1", "mf-xr-print-fund-2", "mf-xr-print-fund-3"]);
  expect(screen.queryByTestId("mf-xr-hero-switch")).not.toBeInTheDocument();
  expect(screen.queryAllByRole("button")).toHaveLength(0);
});
