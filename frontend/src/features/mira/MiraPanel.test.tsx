import fs from "node:fs";
import path from "node:path";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../lib/apiClient";
import { TopBar } from "../../shell/layout/TopBar";
import { ImportContext, ScopeContext } from "../../shell/scope/ScopeContext";
import { MIRA_CARDS } from "./cards";
import { miraGalleryEnabled } from "./galleryGuard";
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

const ENABLED_STATUS: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-01",
    mira_journal: "2026-12-01",
    mira_vault: "2026-12-01",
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

const SAMPLE_TURN: Turn = {
  id: "t-1",
  thread_id: "th-1",
  language: "en",
  question: "Why did my total change?",
  route: "pattern",
  chips: [],
  highlight: null,
  test_version: false,
  blocks: [{ type: "sentence", text: "Market added ₹51,000.", plain: "Market added ₹51,000." }],
};

function TestHarness({
  initialPath = "/home",
  viewMode = "aggregate" as "aggregate" | "member",
  memberId = null as string | null,
}) {
  return (
    <MemoryRouter initialEntries={[initialPath]}>
      <ScopeContext.Provider
        value={{
          viewMode,
          memberId,
          members: [
            { id: "m1", name: "Rohan" },
            { id: "m2", name: "Meera" },
          ],
          selectedMember: memberId ? { id: memberId, name: memberId === "m1" ? "Rohan" : "Meera" } : undefined,
          scopeKey: viewMode === "member" ? `member:${memberId}` : "aggregate",
          setMember: vi.fn(),
          setAggregate: vi.fn(),
          refreshMembers: vi.fn(),
        }}
      >
        <ImportContext.Provider value={{ openImport: vi.fn() }}>
          <MiraProvider>
            <TopBar />
            <Routes>
              <Route path="*" element={<DoorsProbe />} />
            </Routes>
          </MiraProvider>
        </ImportContext.Provider>
      </ScopeContext.Provider>
    </MemoryRouter>
  );
}

function DoorsProbe() {
  const { openMira } = useMira();
  return (
    <div>
      <button type="button" onClick={() => openMira({ ask: "How is this calculated?", page: { route: "/home", card: "home-wealth" } })}>
        Door Wealth
      </button>
      <button type="button" onClick={() => openMira({ ask: "Understand today's change", page: { route: "/home", card: "home-wealth" } })}>
        Door Glance
      </button>
      <button type="button" onClick={() => openMira({ page: { route: "/portfolio/mutual-funds", card: "mf-overview-glance" } })}>
        Door Overview
      </button>
      <button type="button" onClick={() => openMira({ ask: "Ask Mira a follow-up", page: { route: "/portfolio/mutual-funds/fund", card: "fund-returns" } })}>
        Door Fund
      </button>
      <button type="button" onClick={() => openMira({ ask: "Tell me about this scenario", page: { route: "/planning", card: "crash-2020" } })}>
        Door Planning
      </button>
    </div>
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("Packet F1: MiraPanel and doors", () => {
  it("opens from the top bar, hides the button, gives focus back on Esc", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);

    render(<TestHarness />);
    const btn = await screen.findByRole("button", { name: /Ask Mira/ });
    btn.focus();
    fireEvent.click(btn);

    expect(await screen.findByRole("complementary", { name: "Mira panel" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Ask Mira/ })).toBeNull();

    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("complementary", { name: "Mira panel" })).toBeNull());
    expect(screen.getByRole("button", { name: /Ask Mira/ })).toHaveFocus();
  });

  it("opens from all five doors with their page and card", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const askSpy = vi.spyOn(miraApi, "askMira").mockResolvedValue(SAMPLE_TURN);

    render(<TestHarness />);
    await screen.findByRole("button", { name: /Ask Mira/ });

    fireEvent.click(screen.getByRole("button", { name: "Door Wealth" }));
    expect(await screen.findByRole("complementary", { name: "Mira panel" })).toBeInTheDocument();
    expect(askSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: expect.objectContaining({ route: "/home", card: "home-wealth" }) }),
      expect.any(Object),
    );
    fireEvent.keyDown(window, { key: "Escape" });

    fireEvent.click(screen.getByRole("button", { name: "Door Glance" }));
    expect(askSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: expect.objectContaining({ route: "/home", card: "home-wealth" }) }),
      expect.any(Object),
    );
    fireEvent.keyDown(window, { key: "Escape" });

    fireEvent.click(screen.getByRole("button", { name: "Door Overview" }));
    expect(await screen.findByText(/Looking at/)).toHaveTextContent("Overview");
    fireEvent.keyDown(window, { key: "Escape" });

    fireEvent.click(screen.getByRole("button", { name: "Door Fund" }));
    expect(askSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: expect.objectContaining({ route: "/portfolio/mutual-funds/fund", card: "fund-returns" }) }),
      expect.any(Object),
    );
    fireEvent.keyDown(window, { key: "Escape" });

    fireEvent.click(screen.getByRole("button", { name: "Door Planning" }));
    expect(askSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: expect.objectContaining({ route: "/planning", card: "crash-2020" }) }),
      expect.any(Object),
    );
  });

  it("shows each step, then the answer, and announces the answer once", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);

    let finish!: (t: Turn) => void;
    vi.spyOn(miraApi, "askMira").mockImplementation((_body, h) => {
      h.onStep("Reading your holdings");
      h.onStep("Checking prices");
      return new Promise<Turn>(resolve => {
        finish = resolve;
      });
    });

    render(<TestHarness />);
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    await screen.findByRole("complementary", { name: "Mira panel" });

    const input = screen.getByLabelText("Ask Mira");
    fireEvent.change(input, { target: { value: "Why did my total change?" } });
    fireEvent.submit(input.closest("form")!);

    expect(await screen.findByText("Reading your holdings")).toBeInTheDocument();
    expect(screen.getByText("Checking prices")).toBeInTheDocument();

    await act(async () => {
      finish(SAMPLE_TURN);
    });

    expect(await screen.findByText("Market added ₹51,000.", { selector: "p" })).toBeInTheDocument();
    // Once on the page, once for screen readers, in one live region only.
    expect(screen.getAllByText("Market added ₹51,000.")).toHaveLength(2);
    expect([...document.querySelectorAll('[aria-live="polite"]')].filter(el => el.textContent === "Market added ₹51,000.")).toHaveLength(1);
  });

  // [RF]
  it("a stream that stops half way shows one line and a Try again button", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(miraApi, "askMira").mockRejectedValue(new Error("Stream ended before answer"));

    render(<TestHarness />);
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    await screen.findByRole("complementary", { name: "Mira panel" });

    const input = screen.getByLabelText("Ask Mira");
    fireEvent.change(input, { target: { value: "Why?" } });
    fireEvent.submit(input.closest("form")!);

    expect(await screen.findByText("I couldn't finish that. Please try again.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  // [RF]
  it("no reply for 20 seconds shows the same line", async () => {
    vi.useFakeTimers();
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(globalThis, "fetch").mockImplementation((_url, init) => {
      return new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => {
          reject(new DOMException("Aborted", "AbortError"));
        });
      });
    });

    render(<TestHarness />);
    await act(async () => {
      await Promise.resolve();
    });
    fireEvent.click(screen.getByRole("button", { name: /Ask Mira/ }));
    await act(async () => {
      await Promise.resolve();
    });

    const input = screen.getByLabelText("Ask Mira");
    fireEvent.change(input, { target: { value: "Slow question" } });
    fireEvent.submit(input.closest("form")!);

    await act(async () => {
      vi.advanceTimersByTime(20_000);
      await Promise.resolve();
    });

    expect(screen.getByText("I couldn't finish that. Please try again.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("another person or slider value takes the place of the old answer", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const chart = (total: string, id: string): Turn => ({ ...SAMPLE_TURN, id, blocks: [
      { type: "sentence", text: total, plain: total },
      { type: "chart", chart: "lots", plain: "Lots", points: [{ x: "2023", y: "10", label: "2023" }],
        tabs: [{ key: "family", label: "Family", on: true }, { key: "m2", label: "Meera", on: false }],
        sliders: [{ key: "amount", label: "Amount", min: "0", max: "100", step: "1", value: "50", shown: "₹50" }] },
    ] });
    let finish!: (t: Turn) => void;
    const ask = vi.spyOn(miraApi, "askMira").mockResolvedValueOnce(chart("Old figure", "t-1"))
      .mockImplementation(() => new Promise<Turn>(resolve => { finish = resolve; }));

    render(<TestHarness />);
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    const input = await screen.findByRole("textbox", { name: "Ask Mira" });
    fireEvent.change(input, { target: { value: "Why?" } });
    fireEvent.submit(input.closest("form")!);
    await screen.findByText("Old figure");

    fireEvent.click(screen.getByRole("button", { name: "Meera" }));
    expect(ask.mock.calls[1][0].page.member_id).toBe("m2");
    expect(screen.getByText("Old figure")).toBeInTheDocument();
    await act(async () => finish(chart("New figure", "t-2")));
    expect(screen.getByText("New figure")).toBeInTheDocument();
    expect(screen.queryByText("Old figure")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Family" }));
    expect(ask.mock.calls[2][0].page.member_id).toBeNull();
    fireEvent.change(screen.getByRole("slider", { name: "Amount" }), { target: { value: "70" } });
    await waitFor(() => expect(ask).toHaveBeenCalledTimes(4));
    expect(ask.mock.calls[3][0]).toMatchObject({ text: "Why did my total change?", sliders: { amount: "70" }, source: "button", page: { member_id: null } });
    expect(ask.mock.calls[1][0].sliders).toEqual({ amount: "50" });
    expect(ask.mock.calls[2][1].signal.aborted).toBe(true);
  });

  it("a click before Mira's state is known asks again, and never says coming soon by mistake", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockRejectedValue(new ApiError(500, "down"));
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    render(<TestHarness />);
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    expect(await screen.findByRole("status")).toHaveTextContent("I couldn't finish that. Please try again.");
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    fireEvent.click(screen.getByRole("button", { name: /Ask Mira/ }));
    expect(await screen.findByRole("complementary", { name: "Mira panel" })).toBeInTheDocument();
  });

  it("the server's own words are shown, and a daily limit has no Try again", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ code: "limit_reached", message: "That was your last question for today." }), { status: 429 }));
    render(<TestHarness />);
    fireEvent.click(await screen.findByRole("button", { name: "Door Wealth" }));
    expect(await screen.findByText("That was your last question for today.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });

  // [RF]
  it("switching the family member drops the running answer", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    let aborted = false;
    vi.spyOn(miraApi, "askMira").mockImplementation((_body, h) => {
      h.signal.addEventListener("abort", () => {
        aborted = true;
      });
      return new Promise(() => {});
    });

    const { rerender } = render(<TestHarness viewMode="aggregate" memberId={null} />);
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    await screen.findByRole("complementary", { name: "Mira panel" });

    const input = screen.getByLabelText("Ask Mira");
    fireEvent.change(input, { target: { value: "Running question" } });
    fireEvent.submit(input.closest("form")!);

    rerender(<TestHarness viewMode="member" memberId="m1" />);
    expect(aborted).toBe(true);
    expect(await screen.findByText("Now looking at Rohan. This is a new conversation.")).toBeInTheDocument();
  });

  it("not_enabled keeps today's words", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockRejectedValue(new ApiError(404, { code: "not_enabled" }));
    render(<TestHarness />);
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Mira is coming soon. Your portfolio assistant will be here to help.",
    );
  });

  it("the gallery route is missing in a production build", () => {
    expect(miraGalleryEnabled(true, "/__mira")).toBe(true);
    expect(miraGalleryEnabled(false, "/__mira")).toBe(false);
    expect(miraGalleryEnabled(true, "/home")).toBe(false);
  });

  it("every name in cards.ts is on a page", () => {
    const featuresDir = path.resolve(__dirname, "..");
    const allSources: string[] = [];
    const walk = (dir: string) => {
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) walk(full);
        else if (/\.(ts|tsx)$/.test(entry.name) && !entry.name.endsWith(".test.tsx")) {
          allSources.push(fs.readFileSync(full, "utf8"));
        }
      }
    };
    walk(featuresDir);
    const joined = allSources.join("\n");
    for (const card of MIRA_CARDS) {
      expect(joined).toContain(`data-mira-card="${card}"`);
    }
  });

  it("no import of MiraComingSoonDialog is left", () => {
    const srcDir = path.resolve(__dirname, "../..");
    const hits: string[] = [];
    const walk = (dir: string) => {
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) walk(full);
        else if (/\.(ts|tsx)$/.test(entry.name) && !entry.name.includes("MiraComingSoonDialog")) {
          const text = fs.readFileSync(full, "utf8");
          if (full !== __filename && text.includes("MiraComingSoonDialog")) hits.push(full);
        }
      }
    };
    walk(srcDir);
    expect(hits).toEqual([]);
  });
});
