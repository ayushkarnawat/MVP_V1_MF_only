import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { exploreListCopy } from "../exploreCopy";
import { Pagination } from "./Pagination";

it.each([0, 1])("renders nothing for %s pages", pages => {
  const { container } = render(<Pagination page={1} pages={pages} onPage={vi.fn()} />);
  expect(container).toBeEmptyDOMElement();
});

it("names navigation and announces the current page with only previous and next buttons", () => {
  render(<Pagination page={2} pages={5} onPage={vi.fn()} />);
  expect(screen.getByRole("navigation", { name: exploreListCopy.paginationLabel })).toBe(screen.getByTestId("ex-pagination"));
  expect(screen.getByTestId("ex-pagination-status")).toHaveAttribute("aria-live", "polite");
  expect(screen.getByTestId("ex-pagination-status")).toHaveTextContent(exploreListCopy.pageOf(2, 5));
  expect(screen.getAllByRole("button").map(button => button.textContent)).toEqual([exploreListCopy.previous, exploreListCopy.next]);
});

it("requests the adjacent page", () => {
  const onPage = vi.fn();
  render(<Pagination page={2} pages={5} onPage={onPage} />);
  fireEvent.click(screen.getByTestId("ex-pagination-prev"));
  expect(onPage).toHaveBeenLastCalledWith(1);
  fireEvent.click(screen.getByTestId("ex-pagination-next"));
  expect(onPage).toHaveBeenLastCalledWith(3);
});

it.each([1, 0, 3, 9])("clamps page %s and prevents requests past a boundary", page => {
  const onPage = vi.fn();
  const current = page <= 1 ? 1 : 3;
  render(<Pagination page={page} pages={3} onPage={onPage} />);
  expect(screen.getByTestId("ex-pagination-status")).toHaveTextContent(`Page ${current} of 3`);
  const disabled = screen.getByTestId(current === 1 ? "ex-pagination-prev" : "ex-pagination-next");
  expect(disabled).toBeDisabled();
  fireEvent.click(disabled);
  expect(onPage).not.toHaveBeenCalled();
  fireEvent.click(screen.getByTestId(current === 1 ? "ex-pagination-next" : "ex-pagination-prev"));
  expect(onPage).toHaveBeenCalledWith(2);
});
