import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ScopeProvider } from "../../shell/scope/ScopeProvider";
import { BriefingCard } from "./BriefingCard";
import { BriefingPopup } from "./BriefingPopup";
import * as miraApi from "./miraApi";
import { MiraProvider } from "./MiraProvider";
import type { Briefing, MiraStatus, Turn } from "./types";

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
  questions_left: 60,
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

function renderAtHome() {
  return render(
    <MemoryRouter initialEntries={["/home"]}>
      <ScopeProvider>
        <MiraProvider>
          <main>
            <button type="button">Home focus</button>
            <BriefingCard />
          </main>
        </MiraProvider>
      </ScopeProvider>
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

    expect(screen.queryByText("While you were away")).not.toBeInTheDocument();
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

    const btn = screen.getByRole("button", { name: "What should I do?" });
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

    fireEvent.click(screen.getByRole("button", { name: "Not useful" }));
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

    fireEvent.click(screen.getByRole("button", { name: "What should I do?" }));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });

    const panel = screen.getByRole("complementary", { name: "Mira panel" });
    expect(panel).toHaveTextContent("While you were away");
    expect(panel).toHaveTextContent("Nothing today.");
  });
});
