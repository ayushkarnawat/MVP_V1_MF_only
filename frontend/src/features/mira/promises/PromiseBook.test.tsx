import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { VaultPage } from "../../mutual-funds/vault/VaultPage";
import { vaultFixtures } from "../../mutual-funds/fixtures/vaultFixtures";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import * as miraApi from "../miraApi";
import type { MiraPromise } from "../miraApi";
import { MiraProvider } from "../MiraProvider";
import type { MiraStatus } from "../types";
import { PromiseBook } from "./PromiseBook";

const SCOPE = {
  viewMode: "aggregate" as const, memberId: null, members: [], selectedMember: undefined, scopeKey: "aggregate",
  setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn(),
};

const ENABLED_STATUS: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-01",
    mira_journal: null,
    mira_vault: null,
    mira_voice: null,
    mira_pictures: null,
    mira_training: null,
  },
  suggestions: false,
  voice: false,
  pictures: false,
  questions_left: 60,
  popup: false,
  name: "Rohan",
};

const PROMISES: MiraPromise[] = [
  {
    id: "p1",
    about: "Health policy",
    person: "Meera",
    promised: "No limit on room rent",
    found: "₹5,000 a day",
    status: "differs",
    return_by: null,
    document: { id: "doc-1", name: "Health policy", page: 14 },
  },
  {
    id: "p2",
    about: "3-year deposit",
    person: "Suresh",
    promised: "7.4% a year",
    found: "7.4% a year",
    status: "matches",
    return_by: "2099-01-09",
    document: null,
  },
];

beforeEach(() => {
  vi.restoreAllMocks();
});

describe("Packet F9: PromiseBook", () => {
  it("no countdown without a date", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "listPromises").mockResolvedValue([PROMISES[0]]);

    const { container } = render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <PromiseBook />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );

    expect((await screen.findAllByText("Health policy, Meera")).length).toBeGreaterThan(0);
    expect(container.querySelector(".mira-clock")).toBeNull();
  });

  it("shows countdown when return_by is present and opens DraftCard", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "listPromises").mockResolvedValue(PROMISES);

    const { container } = render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <PromiseBook />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );

    expect(await screen.findByText("3-year deposit, Suresh")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Draft a message to the insurer"));
    expect(screen.getByRole("group", { name: "Message to the insurer" })).toBeInTheDocument();

    fireEvent.click(screen.getByText("3-year deposit, Suresh"));
    expect(container.querySelector(".mira-clock")).not.toBeNull();
  });

  it("shows Page not found when Mira is off", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...ENABLED_STATUS, enabled: false });
    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <PromiseBook />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    });
  });

  it("shows Promise Book link in VaultPage only when Mira is on", async () => {
    const { rerender } = render(<VaultPage data={vaultFixtures.all} />);
    expect(screen.queryByRole("link", { name: "Promise Book" })).toBeNull();

    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    rerender(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <VaultPage data={vaultFixtures.all} />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByRole("link", { name: "Promise Book" })).toBeInTheDocument();
    });
  });
});
