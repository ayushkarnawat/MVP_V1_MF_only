import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { SuggestionStrip } from "./SuggestionStrip";
import { fxContacts, fxEmpty } from "./fixtures/contactsFixtures";
import { contactsCopy as copy } from "./contactsCopy";

it("state 1: singular message and Add passes the chosen ARN", () => {
  const onAdd = vi.fn();
  render(<SuggestionStrip suggestions={fxContacts.suggestions} onAdd={onAdd} onDismiss={vi.fn()} />);
  expect(screen.getByTestId("mf-c-suggestions")).toHaveTextContent(copy.foundInStatements);
  expect(screen.getByText(copy.suggestions(1))).toBeInTheDocument();
  expect(screen.getByTestId("mf-c-suggestion")).toHaveTextContent("Sharma Wealth Services");
  expect(screen.getByTestId("mf-c-suggestion")).toHaveTextContent("ARN-112233 · 4 funds · Rahul, Priya");
  fireEvent.click(screen.getByTestId("mf-c-suggestion-add"));
  expect(onAdd).toHaveBeenCalledWith("ARN-112233");
});
it("state 2: unknown name, singular fund and dismiss", () => {
  const onDismiss = vi.fn();
  render(<SuggestionStrip suggestions={fxEmpty.suggestions} onAdd={vi.fn()} onDismiss={onDismiss} />);
  const items = screen.getAllByTestId("mf-c-suggestion");
  expect(items).toHaveLength(2);
  expect(items[1]).toHaveTextContent("Name not found at AMFI");
  expect(items[1]).toHaveTextContent("ARN-445566 · 1 fund · Asha");
  expect(within(items[1]).getByTestId("mf-c-suggestion-add")).toHaveTextContent(copy.add);
  fireEvent.click(screen.getByTestId("mf-c-suggestions-dismiss"));
  expect(onDismiss).toHaveBeenCalledTimes(1);
});
