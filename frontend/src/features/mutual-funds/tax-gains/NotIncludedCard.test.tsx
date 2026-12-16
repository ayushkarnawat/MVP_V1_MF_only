import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { EstimateCard } from "./EstimateCard";
import { NotIncludedCard } from "./NotIncludedCard";
import { TaxGainsPage } from "./TaxGainsPage";
import { TaxTiles } from "./TaxTiles";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import { partialTotals, report } from "../fixtures/taxGainsFixtures";

// Tax D4: totals for what can be worked out, the rest clearly marked as not included.
it("lists each left-out fund with who, sold or held, why and value", () => {
  render(<NotIncludedCard data={partialTotals.data} />);
  const card = screen.getByTestId("mf-tg-not-included");
  expect(card).toHaveTextContent(TAX_GAINS_COPY.notIncludedTitle);
  expect(card).toHaveTextContent(TAX_GAINS_COPY.notIncludedBody);
  const rows = within(card).getAllByTestId("mf-tg-not-included-row");
  expect(rows).toHaveLength(2);
  expect(rows[0]).toHaveTextContent("Delta Short Duration");
  expect(rows[0]).toHaveTextContent("Asha");
  expect(rows[0]).toHaveTextContent(TAX_GAINS_COPY.notIncludedSold);
  expect(rows[0]).toHaveTextContent("The purchase date or cost of these units is not known.");
  expect(rows[0]).toHaveTextContent("₹3,52,800");
  expect(rows[1]).toHaveTextContent(TAX_GAINS_COPY.notIncludedHeld);
  expect(rows[1]).toHaveTextContent("We don't have a recent price for this fund.");
});

it("renders nothing when every figure is complete", () => {
  const { container } = render(<NotIncludedCard data={report.data} />);
  expect(container).toBeEmptyDOMElement();
});

it("keeps the tiles and marks them partial instead of blanking them", () => {
  render(<TaxTiles data={partialTotals.data} />);
  expect(screen.getByTestId("mf-tg-tile-tax")).toHaveTextContent("₹16,780");
  expect(screen.getByTestId("mf-tg-tile-tax")).toHaveTextContent(TAX_GAINS_COPY.partialSales);
  expect(screen.getByTestId("mf-tg-tile-st")).toHaveTextContent(TAX_GAINS_COPY.partialSales);
  expect(screen.getByTestId("mf-tg-tile-unrealised")).toHaveTextContent(TAX_GAINS_COPY.partialHoldings);
  expect(screen.getAllByTestId("mf-tg-partial")).toHaveLength(4);
});

it("does not mark complete totals partial", () => {
  render(<TaxTiles data={report.data} />);
  expect(screen.queryByTestId("mf-tg-partial")).not.toBeInTheDocument();
});

it("the estimate adds up the members it can work out and says it is partial", () => {
  render(<EstimateCard data={partialTotals.data} />);
  const lines = screen.getAllByTestId("mf-tg-estimate-line");
  expect(lines.map(line => line.dataset.key)).toEqual(["ltcg_above_exemption", "equity_stcg", "slab_gains", "cess"]);
  expect(screen.getByTestId("mf-tg-estimate")).toHaveTextContent("Cess 4%₹645");
  expect(screen.getByTestId("mf-tg-estimate-partial")).toHaveTextContent(TAX_GAINS_COPY.estimatePartial);
});

it("the page shows the not-included card with the partial totals", () => {
  render(<TaxGainsPage {...partialTotals} />);
  expect(screen.getByTestId("mf-tg-not-included")).toBeInTheDocument();
  expect(screen.getByTestId("mf-tg-tile-tax")).toBeInTheDocument();
});
