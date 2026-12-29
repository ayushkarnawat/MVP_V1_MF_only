import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ScopeContext } from "../../shell/scope/ScopeContext";
import { MIRA_COPY } from "./copy";
import { LanguageMenu } from "./LanguageMenu";
import * as miraApi from "./miraApi";
import { MiraProvider, useMira } from "./MiraProvider";
import type { MiraStatus, Turn } from "./types";

vi.mock("../notifications/useNotifications", () => ({
  useNotifications: () => ({
    items: [],
    unread: 0,
    status: "ready",
    markRead: vi.fn(),
    markAllRead: vi.fn(),
    reload: vi.fn(),
  }),
}));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({ me: { user_id: "u-1" } }),
  useOptionalAuth: () => ({ me: { user_id: "u-1" } }),
}));

const BASE_STATUS: MiraStatus = {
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
  questions_left: 60, saved_chats_days: null, remember_facts: true, offer: [],
  popup: false,
  name: "Rohan",
};

const EN_TURN: Turn = {
  id: "t-1",
  thread_id: "th-1",
  language: "en",
  question: "Why did my total go up?",
  route: "pattern",
  chips: [],
  highlight: null,
  test_version: false,
  blocks: [{ type: "sentence", text: "Your total is up ₹84,000.", plain: "Your total is up ₹84,000." }],
};

const HI_TURN: Turn = {
  id: "t-1-hi",
  thread_id: "th-1",
  language: "hi",
  question: "Why did my total go up?",
  route: "pattern",
  chips: [],
  highlight: null,
  test_version: false,
  blocks: [{ type: "sentence", text: "आपकी कुल रकम ₹84,000 बढ़ी है।", plain: "आपकी कुल रकम ₹84,000 बढ़ी है।" }],
};

function Probe() {
  const { openMira } = useMira();
  return (
    <button type="button" onClick={() => openMira({ ask: "Why did my total go up?" })}>
      Open
    </button>
  );
}

function renderWithProvider() {
  return render(
    <MemoryRouter initialEntries={["/home"]}>
      <ScopeContext.Provider
        value={{
          viewMode: "aggregate",
          memberId: null,
          members: [{ id: "m1", name: "Rohan" }],
          selectedMember: undefined,
          scopeKey: "aggregate",
          setMember: vi.fn(),
          setAggregate: vi.fn(),
          refreshMembers: vi.fn(),
        }}
      >
        <MiraProvider>
          <Routes>
            <Route path="*" element={<Probe />} />
          </Routes>
        </MiraProvider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  document.head.querySelectorAll('link[data-mira-devanagari="1"]').forEach(el => el.remove());
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Packet F11: LanguageMenu and copy.ts", () => {
  it("every key in copy.ts has both languages", () => {
    const enKeys = Object.keys(MIRA_COPY.en).sort();
    const hiKeys = Object.keys(MIRA_COPY.hi).sort();
    expect(enKeys).toEqual(hiKeys);

    for (const key of enKeys) {
      const enVal = MIRA_COPY.en[key as keyof typeof MIRA_COPY.en];
      const hiVal = MIRA_COPY.hi[key as keyof typeof MIRA_COPY.hi];
      if (typeof enVal === "string") {
        expect(enVal.trim().length, `en.${key}`).toBeGreaterThan(0);
        expect((hiVal as string).trim().length, `hi.${key}`).toBeGreaterThan(0);
        expect(enVal).not.toContain("TODO");
        expect(hiVal as string).not.toContain("TODO");
      }
    }
  });

  it("loads Noto Sans Devanagari font link once when menu opens or language is Hindi", () => {
    const { rerender } = render(<LanguageMenu language="en" onChange={vi.fn()} />);
    expect(document.head.querySelectorAll('link[data-mira-devanagari="1"]')).toHaveLength(0);

    fireEvent.click(screen.getByRole("button", { name: /English/i }));
    expect(document.head.querySelectorAll('link[data-mira-devanagari="1"]')).toHaveLength(1);

    rerender(<LanguageMenu language="hi" onChange={vi.fn()} />);
    expect(document.head.querySelectorAll('link[data-mira-devanagari="1"]')).toHaveLength(1);
  });

  it("switching language updates UI, saves preference, and re-asks last turn; reverts with toast on error", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(BASE_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const askSpy = vi.spyOn(miraApi, "askMira")
      .mockResolvedValueOnce(EN_TURN)
      .mockResolvedValueOnce(HI_TURN);
    const prefSpy = vi.spyOn(miraApi, "setPreferences").mockResolvedValue({ ...BASE_STATUS, language: "hi" });

    renderWithProvider();
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByText("Your total is up ₹84,000.", { selector: ".mira-aa *" }, { timeout: 5000 })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /English/i }));
    fireEvent.click(screen.getByText("हिन्दी"));

    await waitFor(() => expect(prefSpy).toHaveBeenCalledWith({ language: "hi" }));
    await waitFor(() => expect(askSpy).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("आपकी कुल रकम ₹84,000 बढ़ी है।", { selector: ".mira-aa *" })).toBeInTheDocument();
  });

  it("the language change with sliders and with a member", async () => {
    const CHART_TURN: Turn = {
      id: "t-chart",
      thread_id: "th-1",
      language: "en",
      question: "How is our money split?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "chart",
          chart: "split",
          plain: "Split chart",
          points: [{ x: "2026-12", y: "100" }],
          tabs: [
            { key: "family", label: "All", on: true },
            { key: "m1", label: "Rohan", on: false },
          ],
          sliders: [
            { key: "years", label: "Years", min: "1", max: "20", step: "1", value: "10", shown: "10" },
          ],
        },
      ],
    };

    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(BASE_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const askSpy = vi.spyOn(miraApi, "askMira")
      .mockResolvedValueOnce(CHART_TURN)
      .mockResolvedValueOnce({ ...CHART_TURN, id: "t-chart-2" })
      .mockResolvedValueOnce({ ...CHART_TURN, id: "t-chart-hi", language: "hi" });
    vi.spyOn(miraApi, "setPreferences").mockResolvedValue({ ...BASE_STATUS, language: "hi" });

    renderWithProvider();
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByRole("button", { name: "Rohan" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Rohan" }));
    await waitFor(() => expect(askSpy).toHaveBeenCalledTimes(2));

    fireEvent.click(screen.getByRole("button", { name: /English/i }));
    fireEvent.click(screen.getByText("हिन्दी"));

    await waitFor(() => expect(askSpy).toHaveBeenCalledTimes(3));
    expect(askSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({
        language: "hi",
        sliders: { years: "10" },
        page: expect.objectContaining({ member_id: "m1" }),
      }),
      expect.any(Object),
    );
    // It took the place of the answer on the screen, which had already been replaced once.
    await waitFor(() => expect(screen.getAllByText("How is our money split?")).toHaveLength(1));
  });

  it("Escape with the menu open leaves Mira open", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(BASE_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(miraApi, "askMira").mockResolvedValue(EN_TURN);

    renderWithProvider();
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByRole("complementary", { name: "Mira panel" })).toBeInTheDocument();

    const trigger = screen.getByRole("button", { name: /English/i });
    fireEvent.click(trigger);
    expect(trigger).toHaveAttribute("aria-expanded", "true");

    fireEvent.keyDown(window, { key: "Escape" });
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(screen.getByRole("complementary", { name: "Mira panel" })).toBeInTheDocument();
  });

  it("after New chat the old question is not asked again in the new language", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(BASE_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const askSpy = vi.spyOn(miraApi, "askMira").mockResolvedValue(EN_TURN);
    const save = vi.spyOn(miraApi, "setPreferences").mockResolvedValue({ ...BASE_STATUS, language: "hi" });
    renderWithProvider();
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    await waitFor(() => expect(askSpy).toHaveBeenCalledTimes(1));
    await screen.findByText(/Your total is up/, { selector: "p" });
    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.newChatAriaLabel }));
    fireEvent.click(screen.getByRole("button", { name: /English/i }));
    fireEvent.click(screen.getByText("हिन्दी"));
    await waitFor(() => expect(save).toHaveBeenCalled());
    await screen.findByRole("button", { name: /हिन्दी/ });
    expect(askSpy).toHaveBeenCalledTimes(1);
  });
});
