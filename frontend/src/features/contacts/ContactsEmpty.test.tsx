import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ContactsEmpty } from "./ContactsEmpty";
import { contactsCopy as copy } from "./contactsCopy";

it("state 2: exact copy, six role buttons and chosen role", () => {
  const onAdd = vi.fn();
  render(<ContactsEmpty onAdd={onAdd} />);
  expect(screen.getByTestId("mf-c-empty")).toBeInTheDocument();
  expect(screen.getByText(copy.emptyTitle)).toBeInTheDocument();
  expect(screen.getByText(copy.emptyBody)).toBeInTheDocument();
  const buttons = screen.getAllByTestId("mf-c-empty-role");
  expect(buttons.map(button => button.textContent)).toEqual(["Advisor / RIA", "CA / tax", "Insurance agent", "Bank RM", "Stockbroker", "PMS / AIF"]);
  fireEvent.click(buttons[0]);
  expect(onAdd).toHaveBeenCalledWith("ria");
  for (const button of buttons) {
    expect(button).toHaveAttribute("data-clickable");
    expect(button.getAttribute("data-effect")).toBeTruthy();
  }
});
