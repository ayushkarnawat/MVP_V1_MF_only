import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { PROFILE_NAV } from "../lib/profileNav";
import ProfileDocumentsPage from "./ProfileDocumentsPage";

const mockNavigate = vi.fn();
vi.mock("@/shell/nav/useAppNavigate", () => ({
  useAppNavigate: () => mockNavigate,
}));

vi.mock("@/features/auth/session", () => ({
  getToken: () => "test-token",
}));

vi.mock("../ProfileFrame", () => ({
  ProfileFrame: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

const SAMPLE_DOCS = [
  {
    id: "d1",
    kind: "confirmation",
    report_kind: null,
    title: "CAS statement, Nov 2026",
    folio_masked: null,
    member_id: "m1",
    issuer: "CAMS",
    period_label: "Nov 2026",
    how_it_came: "Upload",
    added_on: "2026-12-02",
    status: "filed",
  },
  {
    id: "d2",
    kind: "soa",
    report_kind: null,
    title: "SOA, Parag Parikh Flexi Cap",
    folio_masked: "1234",
    member_id: "m1",
    issuer: "PPFAS",
    period_label: "Nov 2026",
    how_it_came: "Request",
    added_on: "2026-11-14",
    status: "filed",
  },
  {
    id: "d3",
    kind: "gains",
    report_kind: null,
    title: "Capital gains report FY 2025-26",
    folio_masked: null,
    member_id: "m1",
    issuer: "Unifolio",
    period_label: "FY 2025-26",
    how_it_came: "Created",
    added_on: "2026-08-03",
    status: "filed",
  },
  {
    id: "d4",
    kind: "other",
    report_kind: null,
    title: "KYC acknowledgement",
    folio_masked: null,
    member_id: "m1",
    issuer: "KRA",
    period_label: null,
    how_it_came: "Upload",
    added_on: "2026-07-01",
    status: "filed",
  },
];

function mockFetchResponses({
  consentAccepted = true,
  docs = SAMPLE_DOCS,
}: {
  consentAccepted?: boolean;
  docs?: typeof SAMPLE_DOCS;
} = {}) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url = String(input);
    if (url.includes("/vault/consents")) {
      return new Response(
        JSON.stringify([{ document_type: "vault_storing", document_version: "1", content: "", accepted: consentAccepted }]),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.includes("/vault/documents")) {
      return new Response(JSON.stringify(docs), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    return new Response(new Blob(["pdf"], { type: "application/pdf" }), { status: 200 });
  });
}

beforeEach(() => {
  vi.restoreAllMocks();
  mockNavigate.mockReset();
});

it("documents_tab_stays_in_profile", () => {
  const item = PROFILE_NAV.find(entry => entry.id === "documents");
  expect(item).toBeDefined();
  expect(item?.path).toBe("/profile/documents");
  expect(item?.badge).toBeUndefined();
});

it("list_equals_vault_list", async () => {
  mockFetchResponses();
  render(<MemoryRouter><ProfileDocumentsPage /></MemoryRouter>);

  expect(await screen.findByText("CAS statement, Nov 2026")).toBeInTheDocument();
  expect(screen.getByText("SOA, Parag Parikh Flexi Cap")).toBeInTheDocument();
  expect(screen.getByText("Capital gains report FY 2025-26")).toBeInTheDocument();
  expect(screen.getByText("KYC acknowledgement")).toBeInTheDocument();

  expect(screen.getByTestId("qf-profile-docs-chip-all")).toHaveTextContent("All 4");
  expect(screen.getByTestId("qf-profile-docs-chip-statements")).toHaveTextContent("Statements 1");
  expect(screen.getByTestId("qf-profile-docs-chip-soas")).toHaveTextContent("SOAs 1");
  expect(screen.getByTestId("qf-profile-docs-chip-tax")).toHaveTextContent("Tax 1");
  expect(screen.getByTestId("qf-profile-docs-chip-other")).toHaveTextContent("Other 1");

  fireEvent.click(screen.getByTestId("qf-profile-docs-chip-soas"));
  expect(screen.getByText("SOA, Parag Parikh Flexi Cap")).toBeInTheDocument();
  expect(screen.queryByText("CAS statement, Nov 2026")).not.toBeInTheDocument();
});

it("row_has_view_and_download_only", async () => {
  mockFetchResponses();
  render(<MemoryRouter><ProfileDocumentsPage /></MemoryRouter>);

  await screen.findByText("CAS statement, Nov 2026");
  expect(screen.getAllByRole("button", { name: "View" })).toHaveLength(4);
  expect(screen.getAllByRole("button", { name: "Download" })).toHaveLength(4);
});

it("no_upload_request_or_delete", async () => {
  mockFetchResponses();
  render(<MemoryRouter><ProfileDocumentsPage /></MemoryRouter>);

  await screen.findByText("CAS statement, Nov 2026");
  expect(screen.queryByRole("button", { name: /upload/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /request/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /delete/i })).not.toBeInTheDocument();
});

it("open_vault_button_navigates_to_vault", async () => {
  mockFetchResponses();
  render(<MemoryRouter><ProfileDocumentsPage /></MemoryRouter>);

  const btn = await screen.findByTestId("qf-profile-docs-open-vault");
  fireEvent.click(btn);
  expect(mockNavigate).toHaveBeenCalledWith("/portfolio/mutual-funds/vault");
});

it("no_consent_shows_vault_empty_state", async () => {
  mockFetchResponses({ consentAccepted: false });
  render(<MemoryRouter><ProfileDocumentsPage /></MemoryRouter>);

  expect(await screen.findByTestId("qf-profile-docs-empty")).toHaveTextContent(
    "Documents live in your Vault. Open Vault to get started.",
  );
  expect(screen.getByTestId("qf-profile-docs-open-vault")).toHaveTextContent("Open Vault");
  expect(screen.queryByText("CAS statement, Nov 2026")).not.toBeInTheDocument();
});

it("shows loading and error states", async () => {
  vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("network"));
  render(<MemoryRouter><ProfileDocumentsPage /></MemoryRouter>);

  expect(screen.getByRole("status")).toBeInTheDocument();
  await waitFor(() => expect(screen.getByRole("alert")).toBeInTheDocument());
});
