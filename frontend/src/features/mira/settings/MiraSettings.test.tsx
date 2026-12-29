import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import { MiraProvider } from "../MiraProvider";
import * as miraApi from "../miraApi";
import type { ConsentText, MiraStatus } from "../types";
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
  questions_left: 60, saved_chats_days: null, remember_facts: true, offer: [],
  popup: false,
  name: "Asha",
};

const TEXTS: ConsentText[] = [
  { key: "mira", version: "3", title: "Mira may read your portfolio", body: "What it reads: your funds.\nWhat is kept: your questions for 24 hours." },
  { key: "mira_journal", version: "1", title: "Mira may read your Journal notes", body: "Your own words." },
  { key: "mira_vault", version: "2", title: "Mira may read your Vault documents", body: "Only when you ask." },
  { key: "mira_training", version: "1", title: "Unifolio may learn from your questions", body: "Your choice." },
];

const SCOPE_VALUE: ScopeValue = {
  viewMode: "aggregate",
  memberId: null,
  members: [
    { id: "m1", name: "Asha", profile: { id: "m1", name: "Asha", relationship: "self" } as unknown as ScopeValue["members"][0]["profile"] },
    { id: "m2", name: "Vikram", profile: { id: "m2", name: "Vikram", relationship: "spouse" } as unknown as ScopeValue["members"][0]["profile"] },
    { id: "m3", name: "Tara", profile: { id: "m3", name: "Tara", relationship: "child" } as unknown as ScopeValue["members"][0]["profile"] },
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
  vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue(TEXTS);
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
    // The published text comes first. Nothing is stored before the yes.
    expect(await screen.findByText("Only when you ask.")).toBeInTheDocument();
    expect(miraApi.putConsent).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Agree" }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Vault consent text is not published yet."));
    expect(vaultSwitch).toHaveAttribute("aria-checked", "false");
  });

  it("turning Mira may read off asks once and names what is deleted", async () => {
    renderSettings();
    const portfolioSwitch = await screen.findByRole("switch", { name: "Your portfolio" });
    expect(portfolioSwitch).toHaveAttribute("aria-checked", "true");

    fireEvent.click(portfolioSwitch);

    const dialog = screen.getByRole("dialog", { name: "Stop using Mira?" });
    expect(dialog).toHaveTextContent("chats, memories, briefings and unfinished jobs");
    expect(dialog).not.toHaveTextContent("reminders");   // they stay
  });

  it("SavedChats is off by default and shows 30, 90, 365 day options and threads when turned on", async () => {
    vi.spyOn(miraApi, "setPreferences").mockResolvedValue({ ...STATUS_ON, saved_chats_days: 90 });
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

  it("what the server says about chats and facts is what the switches show", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...STATUS_ON, saved_chats_days: 30, remember_facts: false });
    const setPreferences = vi.spyOn(miraApi, "setPreferences").mockResolvedValue(STATUS_ON);
    renderSettings();
    const chats = await screen.findByRole("switch", { name: "Save my chats" });
    expect(chats).toHaveAttribute("aria-checked", "true");
    expect(screen.getByRole("switch", { name: "Remember facts I confirm" })).toHaveAttribute("aria-checked", "false");

    fireEvent.click(chats);   // off deletes them, so it asks
    expect(setPreferences).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Yes, delete" }));
    await waitFor(() => expect(setPreferences).toHaveBeenCalledWith({ saved_chats_days: 0 }));
    await waitFor(() => expect(chats).toHaveAttribute("aria-checked", "false"));
  });

  it("a memory is deleted only after a second yes", async () => {
    const deleteMemory = vi.spyOn(miraApi, "deleteMemory").mockResolvedValue();
    renderSettings();
    const row = (await screen.findByText("Show amounts in lakh")).closest<HTMLElement>(".mira-rw")!;
    fireEvent.click(within(row).getByRole("button", { name: "Delete" }));
    expect(deleteMemory).not.toHaveBeenCalled();
    fireEvent.click(within(row).getByRole("button", { name: "Yes, delete" }));
    await waitFor(() => expect(deleteMemory).toHaveBeenCalledWith("mem-1"));
  });

  it("delete everything reads the facts again, so none is left behind", async () => {
    const list = vi.spyOn(miraApi, "listMemories").mockRejectedValueOnce(new Error("offline"));
    list.mockResolvedValue([{ id: "mem-9", kind: "name", text: "Papa means Suresh", source: "user", confirmed_at: "2026-12-20" }]);
    vi.spyOn(miraApi, "deleteAllThreads").mockResolvedValue();
    const deleteMemory = vi.spyOn(miraApi, "deleteMemory").mockResolvedValue();
    renderSettings();
    fireEvent.click(await screen.findByRole("button", { name: "Delete everything Mira remembers" }));
    fireEvent.click(screen.getByRole("button", { name: "Yes, delete" }));
    await waitFor(() => expect(deleteMemory).toHaveBeenCalledWith("mem-9"));
  });

  it("children are not listed among the adults, and training has its own switch", async () => {
    renderSettings();
    expect(await screen.findByText("Vikram")).toBeInTheDocument();
    expect(screen.queryByText(/Tara/)).toBeNull();
    expect(await screen.findByRole("switch", { name: "Unifolio may learn from your questions" })).toHaveAttribute("aria-checked", "false");
    expect(screen.getByText("Agreed 26 Dec 2026")).toBeInTheDocument();
  });
});
