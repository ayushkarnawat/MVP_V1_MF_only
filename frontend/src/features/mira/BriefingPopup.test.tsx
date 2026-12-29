import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, useNavigate } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ScopeContext } from "../../shell/scope/ScopeContext";
import type { ScopeValue } from "../../shell/scope/scopeTypes";
import { BriefingCard } from "./BriefingCard";
import { BriefingPopup } from "./BriefingPopup";
import * as miraApi from "./miraApi";
import { MiraProvider } from "./MiraProvider";
import type { Briefing, MiraStatus, Turn } from "./types";

const SCOPE = { viewMode: "aggregate", memberId: null, scopeKey: "family", selectedMember: null, members: [], userId: "u1" } as unknown as ScopeValue;

const STATUS_WITH_POPUP: MiraStatus = {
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
  popup: true,
  name: "Rohan",
};

const SAMPLE_BRIEFING: Briefing = {
  id: "b-k1",
  since: "Since Thursday, 8:40 pm",
  sentence:
    "US tech fell after new chip export limits, and Indian IT shares slid too. You felt it in one place: **Nova Technology is down ₹6,190**. Your other funds more than made up for it, so the family is **up ₹10,210**.",
  rows: [
    { label: "Your money in IT companies", value: "₹8,75,000, or 18.4%" },
    { label: "Not in your prices yet", value: "Friday night in the US" },
  ],
  items: [
    { label: "What should I do?", primary: true, do: { kind: "ask", text: "What should I do?" } },
    { label: "How do you know?", do: { kind: "ask", text: "How do you know?" } },
    { label: "Talk about it", do: { kind: "focus" } },
    { label: "Not useful", do: { kind: "react", target: "briefing", id: "b-k1", value: "not_useful" } },
  ],
  footer: "Prices of 25 Dec. News checked at 7:15 am.",
};

const SAMPLE_TURN: Turn = {
  id: "t-1",
  thread_id: "th-1",
  language: "en",
  question: "What should I do?",
  route: "pattern",
  chips: [],
  blocks: [{ type: "sentence", text: "Nothing today.", plain: "Nothing today." }],
  highlight: null,
  test_version: false,
};

/** The Home card below has the same buttons. */
const inPopup = (name: string) => within(screen.getByRole("status")).getByRole("button", { name });

function renderAtHome() {
  return render(
    <MemoryRouter initialEntries={["/home"]}>
      <ScopeContext.Provider value={SCOPE}>
        <MiraProvider>
          <main>
            <button type="button">Home focus</button>
            <BriefingCard />
          </main>
        </MiraProvider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
}

describe("Packet F3: BriefingPopup and BriefingCard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    sessionStorage.clear();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows once a visit, not again after a reload", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(SAMPLE_BRIEFING);

    const first = renderAtHome();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      vi.advanceTimersByTime(650);
    });

    expect(screen.getByRole("status")).toHaveTextContent("While you were away");
    first.unmount();

    // Simulate reload in the same session: sessionStorage persists
    renderAtHome();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      vi.advanceTimersByTime(650);
    });

    expect(screen.queryByRole("status")).not.toBeInTheDocument();   // the card stays, the pop-up does not come back
  });

  it("does not take focus or play sound", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(SAMPLE_BRIEFING);

    renderAtHome();
    const homeButton = screen.getByRole("button", { name: "Home focus" });
    homeButton.focus();

    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      vi.advanceTimersByTime(650);
    });

    const popup = screen.getByRole("status");
    expect(popup).toHaveTextContent("While you were away");
    expect(homeButton).toHaveFocus();
    expect(popup.querySelector("audio")).toBeNull();
  });

  it("204 shows nothing", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);

    renderAtHome();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      vi.advanceTimersByTime(650);
    });

    expect(screen.queryByText("While you were away")).not.toBeInTheDocument();
  });

  it("two quick taps ask once", () => {
    const onAction = vi.fn();
    render(<BriefingPopup briefing={SAMPLE_BRIEFING} onAction={onAction} onClose={vi.fn()} />);

    const btn = inPopup("What should I do?");
    fireEvent.click(btn);
    fireEvent.click(btn);

    expect(onAction).toHaveBeenCalledTimes(1);
    expect(onAction).toHaveBeenCalledWith({ kind: "ask", text: "What should I do?" });
  });

  it("Not useful closes popup and records reaction, Home card remains", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(SAMPLE_BRIEFING);
    const reactSpy = vi.spyOn(miraApi, "sendReaction").mockResolvedValue(undefined);

    renderAtHome();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      vi.advanceTimersByTime(650);
    });

    await act(async () => {
      fireEvent.click(inPopup("Not useful"));
      await Promise.resolve();
    });
    expect(reactSpy).toHaveBeenCalledWith({ target: "briefing", id: "b-k1", value: "not_useful" });
    expect(screen.getByText("Noted. Less like this.")).toBeInTheDocument();
    expect(screen.getByTestId("mira-briefing-card")).toBeInTheDocument();
  });

  it("What should I do opens panel with briefing on top and answer below", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(SAMPLE_BRIEFING);
    vi.spyOn(miraApi, "askMira").mockResolvedValue(SAMPLE_TURN);

    renderAtHome();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      vi.advanceTimersByTime(650);
    });

    fireEvent.click(inPopup("What should I do?"));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });

    vi.useRealTimers();   // the panel is loaded only when it is needed
    const panel = await screen.findByRole("complementary", { name: "Mira panel" });
    expect(panel).toHaveTextContent("While you were away");
    expect(panel).toHaveTextContent("Nothing today.");
  });

  it("Noted is not said when the server did not get it", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(SAMPLE_BRIEFING);
    vi.spyOn(miraApi, "sendReaction").mockRejectedValue(new Error("offline"));
    renderAtHome();
    await act(async () => { await Promise.resolve(); await Promise.resolve(); });
    act(() => { vi.advanceTimersByTime(650); });
    await act(async () => {
      fireEvent.click(inPopup("Not useful"));
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(screen.queryByText("Noted. Less like this.")).not.toBeInTheDocument();
    expect(screen.getByText("I couldn't finish that. Please try again.")).toBeInTheDocument();
  });

  it("the pop-up does not follow the person off Home", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_WITH_POPUP);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(SAMPLE_BRIEFING);
    function Leave() {
      const go = useNavigate();
      return <button type="button" onClick={() => void go("/vault")}>Leave</button>;
    }
    render(
      <MemoryRouter initialEntries={["/home"]}>
        <ScopeContext.Provider value={SCOPE}><MiraProvider><Leave /></MiraProvider></ScopeContext.Provider>
      </MemoryRouter>,
    );
    await act(async () => { await Promise.resolve(); await Promise.resolve(); });
    act(() => { vi.advanceTimersByTime(650); });
    expect(screen.getByText("While you were away")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Leave" }));
    expect(screen.queryByText("While you were away")).not.toBeInTheDocument();
  });
});
