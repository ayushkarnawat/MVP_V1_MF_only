import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import type { HomePortfolioReady } from "../types";
import fixtures from "../fixtures/home_portfolio.json";
import { exploreCopy, exploreHomeCopy } from "../exploreCopy";
import { PortfolioSection } from "./PortfolioSection";

it("labels the portfolio region with its visible heading", () => {
  render(<PortfolioSection portfolio={fixtures.ready as HomePortfolioReady} />);
  const region = screen.getByRole("region", { name: exploreCopy.portfolioContext });
  const heading = within(region).getByRole("heading", { name: exploreCopy.portfolioContext });
  expect(heading.id).not.toBe("");
  expect(region).toHaveAttribute("aria-labelledby", heading.id);
  expect(region).toHaveAttribute("data-testid", "ex-home-portfolio");
});

it("does not invent scores ranks or a report card from the portfolio", () => {
  const { container } = render(<PortfolioSection portfolio={fixtures.ready as HomePortfolioReady} />);
  expect(container).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
});

it("renders the stored funds, categories and largest category by test id", () => {
  const portfolio = fixtures.ready as HomePortfolioReady;
  render(<PortfolioSection portfolio={portfolio} />);
  expect(screen.getByTestId("ex-home-funds-held")).toHaveTextContent(String(portfolio.funds_held));
  expect(screen.getByTestId("ex-home-categories")).toHaveTextContent(String(portfolio.categories));
  const largest = screen.getByTestId("ex-home-largest-category");
  expect(largest).toHaveTextContent(portfolio.largest_category!.label);
  expect(largest).toHaveTextContent(portfolio.largest_category!.share_pct);
  const region = screen.getByTestId("ex-home-portfolio");
  for (const label of [exploreHomeCopy.fundsHeld, exploreHomeCopy.portfolioCategories, exploreHomeCopy.largestCategory]) {
    expect(region).toHaveTextContent(label);
  }
  expect(region).toHaveTextContent(portfolio.scope_label);
});

it("renders stored allocation and categories not held as inert links", () => {
  const portfolio = fixtures.ready as HomePortfolioReady;
  render(<PortfolioSection portfolio={portfolio} />);
  const region = screen.getByTestId("ex-home-portfolio");
  for (const row of portfolio.allocation) {
    expect(region).toHaveTextContent(row.label);
    expect(region).toHaveTextContent(row.share_pct);
  }
  expect(region).toHaveTextContent(exploreHomeCopy.missingCategories);
  for (const name of portfolio.not_held_categories) {
    const link = within(region).getByRole("link", { name: new RegExp(name) });
    expect(link).toHaveAttribute("aria-disabled", "true");
    expect(link).not.toHaveAttribute("href");
  }
});
