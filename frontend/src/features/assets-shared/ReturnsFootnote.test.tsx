import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ReturnsFootnote } from "./ReturnsFootnote";

it('ReturnsFootnote renders "Returns exclude 2 holdings without a cost (₹26 L)" for count 2 and value 2600000', () => {
  render(<ReturnsFootnote count={2} value="2600000" />);
  expect(screen.getByText("Returns exclude 2 holdings without a cost (₹26 L)")).toBeInTheDocument();
});

it("ReturnsFootnote renders nothing for count 0", () => {
  const { container } = render(<ReturnsFootnote count={0} value="0" />);
  expect(container).toBeEmptyDOMElement();
});

it("opens the cost fix when supplied and uses singular for one holding", () => {
  const onAddCost = vi.fn();
  render(<ReturnsFootnote count={1} value="100000" onAddCost={onAddCost} />);
  expect(screen.getByText("Returns exclude 1 holding without a cost (₹1 L)")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Add a cost" }));
  expect(onAddCost).toHaveBeenCalledOnce();
});
