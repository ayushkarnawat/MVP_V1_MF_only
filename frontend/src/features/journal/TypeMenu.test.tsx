import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { TypeMenu } from "./TypeMenu";
import { WORKSPACE } from "./fixtures";
it("state 7 lists the eight built-ins, custom types and Custom… in order", () => {
  const onSelect = vi.fn(), onCustom = vi.fn();
  render(<TypeMenu types={WORKSPACE.types} onSelect={onSelect} onCustom={onCustom} onClose={vi.fn()} />);
  expect(screen.getByTestId("mf-02-type-menu")).toHaveTextContent("NOTE TYPE");
  expect(screen.getAllByTestId("mf-02-type-option").map(node => node.textContent)).toEqual(["Fund note", "Goal", "Life event", "Market view", "Advisor / CA", "Idea / watchlist", "Lesson learnt", "Free note", "Tax planning", "SIP changes"]);
  fireEvent.click(screen.getAllByTestId("mf-02-type-option")[4]);
  expect(onSelect).toHaveBeenCalledWith(WORKSPACE.types[4]);
  fireEvent.click(screen.getByRole("button", { name: /Custom…/ }));
  expect(onCustom).toHaveBeenCalledOnce();
  expect(screen.getByText("Make your own type")).toBeInTheDocument();
});
