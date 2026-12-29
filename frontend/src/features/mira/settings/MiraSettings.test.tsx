import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import { MiraProvider } from "../MiraProvider";
import * as miraApi from "../miraApi";
import type { MiraStatus } from "../types";
import { MiraSettings } from "./MiraSettings";

const STATUS_ON: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-26",
    mira_journal: "2026-12-26",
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
  name: "Asha",
};

const SCOPE_VALUE: ScopeValue = {
  viewMode: "aggregate",
  memberId: null,
  members: [
    { id: "m1", name: "Asha", profile: { id: "m1", name: "Asha", relationship: "self", is_minor: false } as ScopeValue["members"][0]["profile"] },
    { id: "m2", name: "Vikram", profile: { id: "m2", name: "Vikram", relationship: "spouse", is_minor: false } as ScopeValue["members"][0]["profile"] },
  ],
  scopeKey: "family",
  setMember: vi.fn(),
  setAggregate: vi.fn(),
  refreshMembers: vi.fn(),
};

function renderSettings() {
  return render(
    <MemoryRouter>
      <ScopeContext.Provider value={SCOPE_VALUE}>
        <MiraProvider>
          <MiraSettings />
        </MiraProvider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_ON);
  vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
  vi.spyOn(miraApi, "listMemories").mockResolvedValue([
    { id: "mem-1", kind: "preference", text: "Show amounts in lakh", source: "user", confirmed_at: "2026-12-20" },
  ]);
  vi.spyOn(miraApi, "listWatches").mockResolvedValue([
    { id: "w-1", label: "SIP reminder", condition: "3rd of each month", active: true, last_fired_at: null },
  ]);
  vi.spyOn(miraApi, "listThreads").mockResolvedValue([
    { id: "th-1", title: "Why did my total change?", last_turn_at: "2026-12-24" },
  ]);
});

afterEach(() => {
  cleanup();
});

describe("MiraSettings", () => {
  it("a failed save puts the switch back and shows the server message", async () => {
    vi.spyOn(miraApi, "putConsent").mockRejectedValue(
      new ApiError(403, { code: "consent_needed", message: "Vault consent text is not published yet." }),
    );

    renderSettings();
    const vaultSwitch = await screen.findByRole("switch", { name: "Your Vault documents" });
    expect(vaultSwitch).toHaveAttribute("aria-checked", "false");

    fireEvent.click(vaultSwitch);

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Vault consent text is not published yet."));
    expect(vaultSwitch).toHaveAttribute("aria-checked", "false");
  });

  it("turning Mira may read off asks once and names what is deleted", async () => {
    renderSettings();
    const portfolioSwitch = await screen.findByRole("switch", { name: "Your portfolio" });
    expect(portfolioSwitch).toHaveAttribute("aria-checked", "true");

    fireEvent.click(portfolioSwitch);

    const dialog = screen.getByRole("dialog", { name: "Stop using Mira?" });
    expect(dialog).toHaveTextContent("saved chats");
    expect(dialog).toHaveTextContent("remembered facts");
    expect(dialog).toHaveTextContent("watches and reminders");
  });

  it("SavedChats is off by default and shows 30, 90, 365 day options and threads when turned on", async () => {
    vi.spyOn(miraApi, "setPreferences").mockResolvedValue(STATUS_ON);
    renderSettings();
    const saveChatsSwitch = await screen.findByRole("switch", { name: "Save my chats" });
    expect(saveChatsSwitch).toHaveAttribute("aria-checked", "false");
    expect(screen.queryByRole("button", { name: "30 days" })).toBeNull();

    fireEvent.click(saveChatsSwitch);

    expect(await screen.findByRole("button", { name: "30 days" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "90 days" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "1 year" })).toBeInTheDocument();
    expect(await screen.findByText("Why did my total change?")).toBeInTheDocument();
  });
});
