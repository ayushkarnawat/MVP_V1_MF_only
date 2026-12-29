import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useNavigate } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import * as miraApi from "../miraApi";
import { MiraProvider, useMira } from "../MiraProvider";
import type { MiraStatus, Turn } from "../types";
import { canMiraGo, findGoTarget } from "./path";
import { Pointer } from "./Pointer";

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
  questions_left: 60, saved_chats_days: null, remember_facts: true, offer: [],
  popup: false,
  name: "Rohan",
};

describe("Packet F10: Pointer and path", () => {
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("a missing card says where to look in words", () => {
    vi.useFakeTimers();
    const onMissing = vi.fn();
    render(<Pointer card="nonexistent-card" onMissing={onMissing} />);
    act(() => {
      vi.advanceTimersByTime(5200);
    });
    expect(onMissing).toHaveBeenCalledWith("nonexistent-card");
  });

  it('"go" never presses a submit button', () => {
    const submitBtn = document.createElement("button");
    submitBtn.type = "submit";
    expect(canMiraGo(submitBtn)).toBe(false);

    const noGoLink = document.createElement("a");
    noGoLink.href = "/save";
    noGoLink.setAttribute("data-mira-go", "no");
    expect(canMiraGo(noGoLink)).toBe(false);

    const safeLink = document.createElement("a");
    safeLink.href = "/portfolio/mutual-funds/tax-and-gains";
    expect(canMiraGo(safeLink)).toBe(true);

    const safeTab = document.createElement("button");
    safeTab.type = "button";
    safeTab.setAttribute("role", "tab");
    expect(canMiraGo(safeTab)).toBe(true);

    const containerWithSubmit = document.createElement("div");
    containerWithSubmit.appendChild(submitBtn);
    expect(findGoTarget(containerWithSubmit)).toBeNull();
  });

  it("reduced motion shows the outline at once", () => {
    vi.spyOn(window, "matchMedia").mockReturnValue({
      matches: true,
      media: "(prefers-reduced-motion: reduce)",
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    } as unknown as MediaQueryList);

    const el = document.createElement("div");
    el.setAttribute("data-mira-card", "mf-tax-working");
    el.getBoundingClientRect = () => ({
      left: 100,
      top: 200,
      width: 300,
      height: 150,
      right: 400,
      bottom: 350,
      x: 100,
      y: 200,
      toJSON: () => {},
    });
    document.body.appendChild(el);

    const { container } = render(<Pointer card="mf-tax-working" />);
    const lit = container.querySelector(".mira-lit");
    expect(lit).not.toBeNull();
    expect(container.querySelector(".mira-las")).toBeNull();
    expect(container.querySelector(".mira-ptr")).toBeNull();

    document.body.removeChild(el);
  });

  it("path drawing uses window width and height", () => {
    vi.spyOn(window, "matchMedia").mockReturnValue({
      matches: false,
      media: "(prefers-reduced-motion: reduce)",
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    } as unknown as MediaQueryList);

    const el = document.createElement("div");
    el.setAttribute("data-mira-card", "mf-tax-tab");
    el.getBoundingClientRect = () => ({
      left: 100,
      top: 200,
      width: 100,
      height: 40,
      right: 200,
      bottom: 240,
      x: 100,
      y: 200,
      toJSON: () => {},
    });
    document.body.appendChild(el);

    const { container } = render(<Pointer card="mf-tax-tab" />);
    const las = container.querySelector<SVGSVGElement>(".mira-las")!;
    expect(las.style.width).toBe(`${window.innerWidth}px`);
    expect(las.style.height).toBe(`${window.innerHeight}px`);

    document.body.removeChild(el);
  });

  it("gone after a click, gone after the address changes, shown again for the same card, and go clicks safe target", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const linkClick = vi.fn();

    const turnWithHighlight: Turn = {
      id: "t-ptr",
      thread_id: "th-ptr",
      language: "en",
      question: "Where is tax?",
      route: "pattern",
      chips: [],
      highlight: "mf-tax-tab",
      test_version: false,
      blocks: [
        { type: "sentence", text: "It is under Tax & Gains.", plain: "It is under Tax & Gains." },
        { type: "next", style: "foot", plain: "", items: [{ label: "Go", primary: true, do: { kind: "open", href: "/tax", card: "mf-tax-tab" } }] },
      ],
    };
    const askSpy = vi.spyOn(miraApi, "askMira").mockResolvedValue(turnWithHighlight);

    function Harness() {
      const { openMira } = useMira();
      const navigate = useNavigate();
      return (
        <div>
          <ul>
          {/* As on the real page: the mark sits on the list item, the link is inside. */}
          <li
            data-tab="tax-and-gains"
            data-mira-card="mf-tax-tab"
            ref={node => {
              if (node) {
                node.getBoundingClientRect = () => ({
                  left: 100,
                  top: 200,
                  width: 120,
                  height: 40,
                  right: 220,
                  bottom: 240,
                  x: 100,
                  y: 200,
                  toJSON: () => {},
                });
              }
            }}
          >
          <a
            href="/tax"
            onClick={e => {
              e.preventDefault();
              linkClick();
            }}
          >
            Tax &amp; Gains
          </a>
          </li>
          </ul>
          <button type="button" onClick={() => openMira({ ask: "Where is tax?" })}>
            Ask
          </button>
          <button type="button" onClick={() => void navigate("/other")}>
            Other Page
          </button>
        </div>
      );
    }

    render(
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
            <Harness />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole("button", { name: "Ask" }));
    await screen.findAllByText("It is under Tax & Gains.");
    await waitFor(() => expect(document.querySelector(".mira-lit")).not.toBeNull());

    // First click anywhere clears the mark.
    fireEvent.pointerDown(document.body);
    expect(document.querySelector(".mira-lit")).toBeNull();

    // Pointing at the same card again works.
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    await screen.findAllByText("It is under Tax & Gains.");
    await waitFor(() => expect(document.querySelector(".mira-lit")).not.toBeNull());

    // Typing "go" clicks the safe link and sends nothing to the server.
    const callsBeforeGo = askSpy.mock.calls.length;
    const input = screen.getByLabelText("Ask Mira");
    fireEvent.pointerDown(input);   // the press that puts the cursor in the box must not clear the mark
    fireEvent.change(input, { target: { value: "go" } });
    fireEvent.submit(input.closest("form")!);
    expect(linkClick).toHaveBeenCalledTimes(1);
    expect(askSpy).toHaveBeenCalledTimes(callsBeforeGo);

    // Address change clears the mark.
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    await screen.findAllByText("It is under Tax & Gains.");
    await waitFor(() => expect(document.querySelector(".mira-lit")).not.toBeNull());
    fireEvent.click(screen.getByRole("button", { name: "Other Page" }));
    expect(document.querySelector(".mira-lit")).toBeNull();
  });
});
