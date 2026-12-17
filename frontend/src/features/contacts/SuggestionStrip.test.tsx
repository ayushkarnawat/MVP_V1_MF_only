import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { TestScopeProvider } from "@/shell/testing";
import contractC from "@/test/fixtures/qa-fixes/contract-c-contacts.json";
import * as api from "./contactsApi";
import { ContactsPage } from "./ContactsPage";
import { fxContacts } from "./fixtures/contactsFixtures";

vi.mock("./contactsApi", () => ({
  listContacts: vi.fn(),
  getSuggestions: vi.fn(),
  dismissSuggestions: vi.fn(),
  createContact: vi.fn(),
}));

function mockGroupedFetch(data = contractC) {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(JSON.stringify(data), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.clearAllMocks();
  localStorage.clear();
  invalidateApiCache(); // the grouped suggestions are cached by URL; do not leak one test's data into the next
  vi.mocked(api.listContacts).mockResolvedValue(structuredClone(fxContacts.contacts));
  vi.mocked(api.getSuggestions).mockResolvedValue([]);
  vi.mocked(api.dismissSuggestions).mockResolvedValue(undefined);
  vi.mocked(api.createContact).mockImplementation(async (input) => ({
    ...input,
    id: "created-1",
    member_name: null,
    from_statement: true,
    format_warning: false,
    field_sources: {},
    escalation: [],
    created_at: "2026-12-16T00:00:00Z",
    updated_at: "2026-12-16T00:00:00Z",
  }));
  mockGroupedFetch();
});

function renderPage() {
  return render(
    <MemoryRouter>
      <TestScopeProvider>
        <ContactsPage />
      </TestScopeProvider>
    </MemoryRouter>,
  );
}

it("renders_three_groups", async () => {
  renderPage();

  expect(await screen.findByTestId("qf-contacts-group-distributors")).toHaveTextContent("Found in your statements");
  expect(screen.getByTestId("qf-contacts-group-distributors")).toHaveTextContent("names from AMFI's register");
  expect(screen.getByTestId("qf-contacts-group-houses")).toHaveTextContent("Fund houses and registrars for your funds");
  expect(screen.getByTestId("qf-contacts-group-regulators")).toHaveTextContent("Complaints and regulators");
  expect(screen.getByText("Anand Rathi Wealth Ltd")).toBeInTheDocument();
  expect(screen.getByText("Nippon India Mutual Fund")).toBeInTheDocument();
  expect(screen.getByText("SEBI SCORES")).toBeInTheDocument();
});

it("null_name_shows_arn_and_type_a_name_field", async () => {
  renderPage();

  const row = await screen.findByTestId("qf-contacts-suggestion-arn-2");
  expect(row).toHaveTextContent("ARN-99887");
  expect(row).toHaveTextContent("not in the register");
  expect(screen.getByTestId("qf-contacts-name-input-arn-2")).toHaveAttribute("placeholder", "Type a name (optional)");
});

it("typed_name_is_saved_on_add", async () => {
  renderPage();

  const input = await screen.findByTestId("qf-contacts-name-input-arn-2");
  fireEvent.change(input, { target: { value: "Chandra Wealth" } });
  fireEvent.click(screen.getByTestId("qf-contacts-add-arn-2"));

  await waitFor(() =>
    expect(api.createContact).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "Chandra Wealth",
        registration_id: "ARN-99887",
      }),
    ),
  );
});

it("existing_contacts_list_unchanged", async () => {
  renderPage();

  const cards = await screen.findAllByTestId("mf-c-card");
  expect(cards).toHaveLength(fxContacts.contacts.length);
});

it("suggestions_visible_when_no_contacts", async () => {
  vi.mocked(api.listContacts).mockResolvedValue([]);
  renderPage();

  expect(await screen.findByTestId("mf-c-empty")).toBeInTheDocument();
  expect(await screen.findByTestId("qf-contacts-group-distributors")).toBeInTheDocument();
});

it("dismiss_hides_group_only", async () => {
  renderPage();

  await screen.findByTestId("qf-contacts-group-distributors");
  fireEvent.click(screen.getByTestId("qf-contacts-dismiss-distributors"));

  expect(screen.queryByTestId("qf-contacts-group-distributors")).not.toBeInTheDocument();
  expect(screen.getByTestId("qf-contacts-group-houses")).toBeInTheDocument();
  expect(screen.getByTestId("qf-contacts-group-regulators")).toBeInTheDocument();
});

it("grouped_add_failure_shows_error", async () => {
  vi.mocked(api.createContact).mockRejectedValueOnce(new Error("fail"));
  renderPage();

  const btn = await screen.findByTestId("qf-contacts-add-arn-1");
  fireEvent.click(btn);

  expect(await screen.findByTestId("qf-contacts-action-error")).toHaveTextContent(
    "We couldn't load your contacts. Please try again.",
  );
  expect(screen.getByTestId("qf-contacts-suggestion-arn-1")).toBeInTheDocument();
});

it("grouped_dismiss_persists_after_remount", async () => {
  const first = renderPage();
  await screen.findByTestId("qf-contacts-group-houses");
  fireEvent.click(screen.getByTestId("qf-contacts-dismiss-houses"));
  expect(screen.queryByTestId("qf-contacts-group-houses")).not.toBeInTheDocument();
  first.unmount();

  renderPage();
  await screen.findByTestId("qf-contacts-group-distributors");
  expect(screen.queryByTestId("qf-contacts-group-houses")).not.toBeInTheDocument();
});

it("houses_and_regulators_have_open_link_and_no_add", async () => {
  mockGroupedFetch({
    groups: [
      {
        key: "houses",
        items: [{ id: "h-1", name: "Nippon India Mutual Fund", name_source: "static", arn: null, detail: "Investor service desk" }],
      },
      {
        key: "regulators",
        items: [{ id: "r-1", name: "SEBI SCORES", name_source: "sebi", arn: null, detail: "https://scores.sebi.gov.in" }],
      },
    ],
  });
  renderPage();

  await screen.findByTestId("qf-contacts-group-houses");
  expect(screen.queryByTestId("qf-contacts-add-h-1")).not.toBeInTheDocument();
  expect(screen.queryByTestId("qf-contacts-add-r-1")).not.toBeInTheDocument();
  expect(screen.queryByTestId("qf-contacts-open-h-1")).not.toBeInTheDocument();
  expect(screen.getByText("Investor service desk")).toBeInTheDocument();

  const openLink = screen.getByTestId("qf-contacts-open-r-1");
  expect(openLink).toHaveTextContent("Open");
  expect(openLink).toHaveAttribute("href", "https://scores.sebi.gov.in");
  expect(openLink).toHaveAttribute("target", "_blank");
  expect(openLink).toHaveAttribute("rel", "noopener noreferrer");
  expect(api.createContact).not.toHaveBeenCalled();
});
