import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { fixture } from "@/features/home/fixtures";
import type { SummaryResponse } from "@/features/home/types";
import { exploreCopy } from "../exploreCopy";
import { PortfolioSection } from "./PortfolioSection";

it("labels the portfolio region with its visible heading", () => {
  render(<PortfolioSection summary={fixture<SummaryResponse>("summary_family")} />);
  const region = screen.getByRole("region", { name: exploreCopy.portfolioContext });
  const heading = within(region).getByRole("heading", { name: exploreCopy.portfolioContext });
  expect(heading.id).not.toBe("");
  expect(region).toHaveAttribute("aria-labelledby", heading.id);
  expect(region).toHaveAttribute("data-testid", "ex-home-portfolio");
});

it("does not invent scores ranks or a report card from the summary", () => {
  const { container } = render(<PortfolioSection summary={fixture<SummaryResponse>("summary_family")} />);
  expect(container).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
});
