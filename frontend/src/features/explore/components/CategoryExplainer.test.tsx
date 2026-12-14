import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import fixture from "../fixtures/category_funds_flexi.json";
import { CategoryExplainer } from "./CategoryExplainer";
afterEach(cleanup);
it("shows the category definition collapsed with an expandable control", () => {
  render(<CategoryExplainer explainer={fixture.explainer} />);
  expect(screen.getByTestId("ex-cat-explainer")).toHaveTextContent(copy.category.explainerTitle);
  expect(screen.getByTestId("ex-cat-explainer")).toHaveTextContent(fixture.explainer.invests);
  expect(screen.getByRole("button", { name: copy.category.readMore })).toHaveAttribute("aria-expanded", "false");
  for (const key of ["drivers", "risks", "horizon", "costs"] as const) expect(screen.queryByText(fixture.explainer[key])).not.toBeInTheDocument();
});
it("expands the four further paragraphs and collapses again", () => {
  render(<CategoryExplainer explainer={fixture.explainer} />);
  fireEvent.click(screen.getByRole("button", { name: copy.category.readMore }));
  expect(screen.getByRole("button", { name: copy.category.readLess })).toHaveAttribute("aria-expanded", "true");
  const more = screen.getByTestId("ex-cat-explainer-more");
  expect(Array.from(more.querySelectorAll("p")).map(p => p.textContent)).toEqual([fixture.explainer.drivers, fixture.explainer.risks, fixture.explainer.horizon, fixture.explainer.costs]);
  fireEvent.click(screen.getByRole("button", { name: copy.category.readLess }));
  expect(screen.queryByTestId("ex-cat-explainer-more")).not.toBeInTheDocument();
});
it("renders no card or wrapper when the explainer is missing", () => {
  const view = render(<CategoryExplainer explainer={null} />); expect(view.container).toBeEmptyDOMElement();
});
