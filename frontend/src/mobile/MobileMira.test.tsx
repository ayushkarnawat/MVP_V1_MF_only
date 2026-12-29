import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MiraProvider, useMira } from "@/features/mira";
import * as miraApi from "@/features/mira/miraApi";
import type { MiraStatus, Turn } from "@/features/mira/types";
import { ScopeContext, type ScopeValue } from "@/shell";
import { MobileRoot } from "./MobileRoot";

vi.mock("../features/auth/AuthContext", () => ({
  useAuth: () => ({ loading: false, logout: vi.fn(), me: { user_id: "u-1" } }),
  useOptionalAuth: () => ({ me: { user_id: "u-1" } }),
}));
vi.mock("../features/scenarios/ScenariosScreen", () => ({ ScenariosScreen: () => <div>Scenarios</div> }));
vi.mock("./features/dashboard/MobileDashboardView", () => ({ MobileDashboardView: () => <div>First page</div> }));
vi.mock("./features/analytics/MobileAnalyticsView", () => ({ MobileAnalyticsView: () => <div>Analytics page</div> }));
vi.mock("./features/import/MobileImportView", () => ({ MobileImportView: () => <div>Import page</div> }));

const SCOPE = { viewMode: "aggregate", memberId: null, scopeKey: "aggregate", members: [], userId: "u1", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() } as unknown as ScopeValue;
const STATUS: MiraStatus = {
  enabled: true, mode: "full", language: "en", suggestions: false, voice: false, pictures: false, questions_left: 60, popup: false, name: "Rohan",
  consent: { mira: "2026-12-01", mira_journal: null, mira_vault: null, mira_voice: null, mira_pictures: null, mira_training: null },
  saved_chats_days: null, remember_facts: true, offer: [],
};
const turn = (href: string): Turn => ({
  id: "t-1", thread_id: "th-1", language: "en", question: "Where?", route: "pattern", chips: [], highlight: null, test_version: false,
  blocks: [{ type: "next", style: "pills", plain: "", items: [{ label: "Open it here", do: { kind: "open", href } }] }],
});
function Door() {
  const { openMira } = useMira();
  return <button type="button" onClick={() => openMira({ ask: "Where?" })}>Door</button>;
}
const show = () => render(
  <MemoryRouter initialEntries={["/home"]}>
    <ScopeContext.Provider value={SCOPE}><MiraProvider phone><MobileRoot /><Door /></MiraProvider></ScopeContext.Provider>
  </MemoryRouter>,
);

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS);
  vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
  vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue([]);
  vi.spyOn(miraApi, "listMemories").mockResolvedValue([]);
  vi.spyOn(miraApi, "listWatches").mockResolvedValue([]);
});
afterEach(cleanup);

describe("Mira on the phone", () => {
  it("an Open button goes to the phone's own screen and Mira makes way", async () => {
    vi.spyOn(miraApi, "askMira").mockResolvedValue(turn("/portfolio/mutual-funds/analytics"));
    show();
    fireEvent.click(screen.getByRole("button", { name: "Door" }));
    fireEvent.click(await screen.findByRole("button", { name: "Open it here" }));
    expect(await screen.findByText("Analytics page")).toBeInTheDocument();
    expect(screen.queryByRole("complementary", { name: "Mira panel" })).toBeNull();
  });

  it("a page the phone does not have is said plainly, and Mira stays", async () => {
    vi.spyOn(miraApi, "askMira").mockResolvedValue(turn("/portfolio/mutual-funds/vault"));
    show();
    fireEvent.click(screen.getByRole("button", { name: "Door" }));
    fireEvent.click(await screen.findByRole("button", { name: "Open it here" }));
    expect(await screen.findByText(/on the Unifolio website/)).toBeInTheDocument();
    expect(screen.getByRole("complementary", { name: "Mira panel" })).toBeInTheDocument();
  });

  it("New conversation closes the settings", async () => {
    vi.spyOn(miraApi, "askMira").mockResolvedValue(turn("/home"));
    show();
    fireEvent.click(screen.getByRole("button", { name: "Door" }));
    fireEvent.click(await screen.findByRole("button", { name: "Open Data & privacy" }));
    expect(await screen.findByRole("button", { name: "Stop using Mira" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "New conversation" }));
    expect(screen.queryByRole("button", { name: "Stop using Mira" })).toBeNull();
  });

  it("the permission can be taken back on the phone too", async () => {
    vi.spyOn(miraApi, "askMira").mockResolvedValue(turn("/home"));
    const putConsent = vi.spyOn(miraApi, "putConsent").mockResolvedValue({ ...STATUS, consent: { ...STATUS.consent, mira: null } });
    show();
    fireEvent.click(screen.getByRole("button", { name: "Door" }));
    fireEvent.click(await screen.findByRole("button", { name: "Open Data & privacy" }));
    fireEvent.click(await screen.findByRole("button", { name: "Stop using Mira" }));
    fireEvent.click(screen.getByRole("button", { name: "Stop and delete" }));
    await waitFor(() => expect(putConsent).toHaveBeenCalledWith("mira", false));
  });
});
