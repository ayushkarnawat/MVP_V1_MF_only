import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../lib/apiClient";
import { VaultPage } from "../../mutual-funds/vault/VaultPage";
import { vaultFixtures } from "../../mutual-funds/fixtures/vaultFixtures";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import { MIRA_COPY } from "../copy";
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

  it("shows Page not found when Mira status returns 404", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockRejectedValue(new ApiError(404, { code: "not_enabled", message: "Off" }));
    const listSpy = vi.spyOn(miraApi, "listPromises").mockResolvedValue([]);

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
    expect(listSpy).not.toHaveBeenCalled();
  });

  it("shows error with Try again and no list when loading fails", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    const listSpy = vi.spyOn(miraApi, "listPromises")
      .mockRejectedValueOnce(new ApiError(500, { code: "server_error", message: "Could not load promises." }))
      .mockResolvedValueOnce(PROMISES);

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <PromiseBook />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );

    expect(await screen.findByText("Could not load promises.")).toBeInTheDocument();
    expect(screen.queryByText("0 promises")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.tryAgain }));

    expect(await screen.findByText("3-year deposit, Suresh")).toBeInTheDocument();
    expect(listSpy).toHaveBeenCalledTimes(2);
  });

  it("reloads promises after the Pitch Check sheet closes", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    const listSpy = vi.spyOn(miraApi, "listPromises").mockResolvedValue(PROMISES);
    vi.spyOn(miraApi, "getSheet").mockResolvedValue({
      sheet: "pitch",
      id: "pitch-1",
      title: "Pitch Check",
      subtitle: "Facts and questions, not a verdict",
      left: [{ type: "sentence", text: "Test pitch", plain: "Test pitch" }],
      right: [],
    });

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <PromiseBook />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );

    expect(await screen.findByText("3-year deposit, Suresh")).toBeInTheDocument();
    expect(listSpy).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.promisePasteBtn }));
    const closeButtons = await screen.findAllByRole("button", { name: MIRA_COPY.en.receiptClose });
    fireEvent.click(closeButtons[closeButtons.length - 1]);

    await waitFor(() => {
      expect(listSpy).toHaveBeenCalledTimes(2);
    });
  });

  it("hides countdown when return_by was yesterday", async () => {
    const yesterday = new Date(Date.now() - 86_400_000);
    const yStr = `${yesterday.getFullYear()}-${String(yesterday.getMonth() + 1).padStart(2, "0")}-${String(yesterday.getDate()).padStart(2, "0")}`;
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "listPromises").mockResolvedValue([{ ...PROMISES[0], return_by: yStr }]);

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

  it("renders draft message in Hindi while keeping promised and found text unchanged", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...ENABLED_STATUS, language: "hi" });
    vi.spyOn(miraApi, "listPromises").mockResolvedValue([PROMISES[0]]);

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}><MiraProvider>
          <PromiseBook />
        </MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole("button", { name: MIRA_COPY.hi.promiseDraftBtn }));
    const draftGroup = screen.getByRole("group", { name: MIRA_COPY.hi.promiseDraftTitle });
    expect(draftGroup).toHaveTextContent("विषय: Health policy के बारे में स्पष्टीकरण");
    expect(draftGroup).toHaveTextContent("मुझसे कहा गया था: “No limit on room rent”।");
    expect(draftGroup).toHaveTextContent("काग़ज़ (पेज 14) में लिखा है: “₹5,000 a day”।");
    expect(draftGroup).toHaveTextContent(MIRA_COPY.hi.promiseDraftClosing);
  });
});
