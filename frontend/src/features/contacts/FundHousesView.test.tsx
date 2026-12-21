import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./contactsApi";
import { contactsCopy as copy } from "./contactsCopy";
import { fxContacts, fxFundHouses, fxFundHousesPriya, fxFundHousesUnverified } from "./fixtures/contactsFixtures";
import { ContactsPage } from "./ContactsPage";

vi.mock("./contactsApi", () => ({
  listContacts: vi.fn(), getSuggestions: vi.fn(), dismissSuggestions: vi.fn(), getFundHouses: vi.fn(),
}));
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.listContacts).mockResolvedValue(structuredClone(fxContacts.contacts));
  vi.mocked(api.getSuggestions).mockResolvedValue([]);
  vi.mocked(api.getFundHouses).mockResolvedValue(structuredClone(fxFundHouses));
});
function page(path = "/contacts?view=fund-houses", memberId?: string) {
  return render(<MemoryRouter initialEntries={[path]}><TestScopeProvider scope={memberId ? { memberId, viewMode: "member" } : { memberId: null, viewMode: "aggregate" }}><ContactsPage /></TestScopeProvider></MemoryRouter>);
}
it("switches from people to fund houses and back using the existing Contacts page", async () => {
  page("/contacts");
  await screen.findAllByTestId("mf-c-card");
  const toggle = screen.getByTestId("mf-c-view-switch");
  const people = within(toggle).getByRole("button", { name: copy.NEW_peopleView });
  const houses = within(toggle).getByRole("button", { name: copy.NEW_fundHousesView });
  expect(people).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(houses);
  await screen.findByTestId("mf-c-fund-houses");
  expect(houses).toHaveAttribute("aria-pressed", "true");
  expect(people).toHaveAttribute("aria-pressed", "false");
  expect(api.getFundHouses).toHaveBeenCalled();
  expect(screen.queryByTestId("mf-c-grid")).not.toBeInTheDocument();
  expect(screen.queryByTestId("mf-c-suggestions")).not.toBeInTheDocument();
  fireEvent.click(people);
  await screen.findAllByTestId("mf-c-card");
  expect(screen.queryByTestId("mf-c-fund-houses")).not.toBeInTheDocument();
});
it("renders held AMCs then registrars as cards with roles, verified dates and existing action patterns", async () => {
  page();
  const cards = await screen.findAllByTestId("mf-c-fund-house");
  expect(cards).toHaveLength(4);
  expect(cards.map(card => within(card).getByRole("heading").textContent)).toEqual(["Alpha MF", "Beacon MF", "CAMS", "KFintech"]);
  cards.forEach((card, index) => {
    const entry = fxFundHouses[index];
    expect(card).toHaveTextContent(index < 2 ? copy.NEW_fundHouseRole : copy.NEW_registrarRole);
    expect(card).toHaveTextContent("verified on 20 Nov 2026");
    const call = within(card).getByRole("link", { name: copy.NEW_fundHouseCallLabel(entry.name) });
    expect(call).toHaveAttribute("href", `tel:${entry.phone}`);
    const email = within(card).getByRole("link", { name: copy.NEW_fundHouseEmailLabel(entry.name) });
    expect(email).toHaveAttribute("href", `mailto:${entry.email}`);
    expect(card.textContent).not.toContain(entry.phone);
    expect(card.textContent).not.toContain(entry.email);
  });
});
it("member scope requests only that member's fund houses and registrars", async () => {
  vi.mocked(api.getFundHouses).mockResolvedValue(structuredClone(fxFundHousesPriya));
  page("/contacts?view=fund-houses", "priya");
  const cards = await screen.findAllByTestId("mf-c-fund-house");
  expect(api.getFundHouses).toHaveBeenCalledWith("priya");
  expect(cards.map(card => within(card).getByRole("heading").textContent)).toEqual(["Beacon MF", "CAMS"]);
});
it("accepts the fund-page deep link and shows the named AMC", async () => {
  page("/contacts?view=fund-houses&amc=Beacon%20MF");
  await screen.findByTestId("mf-c-fund-houses");
  expect(screen.getByRole("heading", { name: "Beacon MF" })).toBeInTheDocument();
  expect(screen.queryByTestId("mf-c-grid")).not.toBeInTheDocument();
});
it("never displays an entry without a verified date", async () => {
  vi.mocked(api.getFundHouses).mockResolvedValue([...structuredClone(fxFundHouses), fxFundHousesUnverified]);
  page();
  expect(await screen.findAllByTestId("mf-c-fund-house")).toHaveLength(4);
  expect(screen.queryByText(fxFundHousesUnverified.name)).not.toBeInTheDocument();
});
it("uses the existing empty-card pattern with NEW_ copy", async () => {
  vi.mocked(api.getFundHouses).mockResolvedValue([]);
  page();
  expect(await screen.findByText(copy.NEW_fundHousesEmptyTitle)).toBeInTheDocument();
  expect(screen.getByText(copy.NEW_fundHousesEmptyBody)).toBeInTheDocument();
  expect(screen.queryByTestId("mf-c-fund-house")).not.toBeInTheDocument();
});
it("distinguishes loading and error; retry loads the held directory again", async () => {
  vi.mocked(api.getFundHouses).mockReturnValue(new Promise(() => {}));
  const view = page();
  expect(screen.getByText(copy.NEW_fundHousesLoading)).toBeInTheDocument();
  view.unmount();
  vi.mocked(api.getFundHouses).mockRejectedValueOnce(new Error("unavailable")).mockResolvedValueOnce(structuredClone(fxFundHouses));
  page();
  expect(await screen.findByText(copy.NEW_fundHousesError)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_fundHousesRetry }));
  await waitFor(() => expect(screen.getAllByTestId("mf-c-fund-house")).toHaveLength(4));
});
it("view controls retain clickable/effect hooks", async () => {
  page();
  await screen.findAllByTestId("mf-c-fund-house");
  for (const button of within(screen.getByTestId("mf-c-view-switch")).getAllByRole("button")) {
    expect(button).toHaveAttribute("data-clickable");
    expect(button.getAttribute("data-effect")).toBeTruthy();
  }
});
