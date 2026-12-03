import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./contactsApi";
import { contactsCopy as copy } from "./contactsCopy";
import { fxContacts, fxEmpty } from "./fixtures/contactsFixtures";
import { ContactsPage } from "./ContactsPage";

vi.mock("./contactsApi", () => ({ listContacts: vi.fn(), getSuggestions: vi.fn(), dismissSuggestions: vi.fn() }));
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listContacts).mockResolvedValue(structuredClone(fxContacts.contacts));
  vi.mocked(api.getSuggestions).mockResolvedValue(structuredClone(fxContacts.suggestions));
  vi.mocked(api.dismissSuggestions).mockResolvedValue(undefined);
});
function page() {
  return render(<MemoryRouter><TestScopeProvider><ContactsPage /></TestScopeProvider></MemoryRouter>);
}
it("state 1: six cards in order and all role chips", async () => {
  page();
  const cards = await screen.findAllByTestId("mf-c-card");
  expect(cards.map(card => within(card).getByTestId("mf-c-card-name").textContent)).toEqual(fxContacts.contacts.map(contact => contact.name));
  expect(screen.getByTestId("mf-c-page")).toBeInTheDocument();
  expect(screen.getByTestId("mf-c-grid")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: copy.title })).toBeInTheDocument();
  expect(screen.getByText(copy.subtitle)).toBeInTheDocument();
  expect(screen.getByTestId("mf-c-search")).toHaveAttribute("placeholder", copy.search);
  expect(screen.getByTestId("mf-c-add")).toHaveTextContent(copy.addContact);
  const filters = screen.getAllByTestId("mf-c-filter");
  expect(filters.map(filter => filter.textContent)).toEqual(["All · 6", "MF distributor · 2", "Advisor / RIA · 1", "CA / tax · 1", "Insurance · 1", "Bank RM · 1", "Stockbroker", "PMS / AIF"]);
  expect(filters.map(filter => filter.getAttribute("data-role"))).toEqual(["all", "mf_distributor", "ria", "ca", "insurance_agent", "bank_rm", "stockbroker", "pms_aif"]);
  expect(filters[0]).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(filters[2]);
  expect(filters[2]).toHaveAttribute("aria-pressed", "true");
  expect(screen.getAllByTestId("mf-c-card")).toHaveLength(1);
  expect(screen.getByTestId("mf-c-card-name")).toHaveTextContent("Vikram Rao");
  fireEvent.click(filters[0]);
  fireEvent.change(screen.getByTestId("mf-c-search"), { target: { value: "ARN-778899" } });
  expect(screen.getAllByTestId("mf-c-card")).toHaveLength(1);
  expect(screen.getByTestId("mf-c-card-name")).toHaveTextContent("Rakesh Mehta");
});
it("state 2: two suggestions and dismiss submits both ARNs", async () => {
  vi.mocked(api.listContacts).mockResolvedValue(fxEmpty.contacts);
  vi.mocked(api.getSuggestions).mockResolvedValue(structuredClone(fxEmpty.suggestions));
  page();
  await screen.findByTestId("mf-c-empty");
  expect(screen.getByTestId("mf-c-suggestions")).toHaveTextContent(copy.suggestions(2));
  expect(screen.getAllByTestId("mf-c-suggestion")[1]).toHaveTextContent(copy.nameNotFound);
  expect(screen.getAllByTestId("mf-c-empty-role")).toHaveLength(6);
  fireEvent.click(screen.getByTestId("mf-c-suggestions-dismiss"));
  await waitFor(() => expect(api.dismissSuggestions).toHaveBeenCalledWith(["ARN-112233", "ARN-445566"]));
  await waitFor(() => expect(screen.queryByTestId("mf-c-suggestions")).not.toBeInTheDocument());
});
it("buttons carry data-clickable and data-effect", async () => {
  page();
  await screen.findAllByTestId("mf-c-card");
  for (const button of screen.getAllByRole("button")) {
    expect(button).toHaveAttribute("data-clickable");
    expect(button.getAttribute("data-effect")).toBeTruthy();
  }
});
it("shows loading and a recoverable error", async () => {
  vi.mocked(api.listContacts).mockReturnValue(new Promise(() => {}));
  const view = page();
  expect(screen.getByText(copy.loading)).toBeInTheDocument();
  view.unmount();
  vi.mocked(api.listContacts).mockRejectedValue(new Error("unavailable"));
  page();
  expect(await screen.findByText(copy.error)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: copy.retry })).toBeInTheDocument();
});
