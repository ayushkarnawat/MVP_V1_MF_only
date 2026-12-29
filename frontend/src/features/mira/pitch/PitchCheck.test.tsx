import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MIRA_COPY } from "../copy";
import * as miraApi from "../miraApi";
import type { Row, WideSheet } from "../types";
import { Claims } from "./Claims";
import { PitchCheck } from "./PitchCheck";
import { WhatYouWereTold, type PitchClaim } from "./WhatYouWereTold";

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("Packet F9: PitchCheck, Claims, WhatYouWereTold", () => {
  it("a mark and its check have the same number", () => {
    const text = "Double your money, fully guaranteed.";
    const claims: PitchClaim[] = [
      { start: 0, end: 17, number: 1 },
      { start: 25, end: 35, number: 2 },
    ];
    const checks: Row[] = [
      { mark: "ok", mark_text: "✓", label: "Double your money", sub: "True as a total." },
      { mark: "q", mark_text: "?", label: "Guaranteed", sub: "Ask for the page." },
    ];
    const { container } = render(
      <>
        <WhatYouWereTold text={text} claims={claims} />
        <Claims rows={checks} />
      </>,
    );
    const marks = container.querySelectorAll("mark");
    expect(marks).toHaveLength(2);
    expect(marks[0].querySelector("sup")).toHaveTextContent("1");
    expect(marks[1].querySelector("sup")).toHaveTextContent("2");
    const items = container.querySelectorAll(".mira-cl");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveAttribute("data-claim", "1");
    expect(items[1]).toHaveAttribute("data-claim", "2");
  });

  it("overlapping claims do not break the text", () => {
    const text = "Pay ₹1 lakh a year for 10 years and get ₹20 lakh.";
    const claims: PitchClaim[] = [
      { start: 0, end: 20, number: 1 },
      { start: 10, end: 31, number: 2 },
      { start: -5, end: 6, number: 3 },
      { start: 100, end: 200, number: 4 },
    ];
    const { container } = render(<WhatYouWereTold text={text} claims={claims} />);
    expect(container.querySelector(".mira-wa p")?.textContent?.replace(/\d+/g, m => (m === "1" || m === "2" || m === "3" ? "" : m))).toContain(
      "Pay ₹",
    );
    // Exact full text without any duplicated or dropped characters (ignoring <sup> numbers)
    const clone = container.querySelector(".mira-wa p")!.cloneNode(true) as HTMLElement;
    clone.querySelectorAll("sup").forEach(s => s.remove());
    expect(clone.textContent).toBe(text);
  });

  it("no verdict word in copy.ts", () => {
    const forbidden = /\b(scam|fraud|cheat|fake|misleading|toxic|terrible|worthless|dhokha|galat|jhooth)\b/i;
    const allStrings = [
      ...Object.values(MIRA_COPY.en).flatMap(v => (typeof v === "string" ? [v] : Array.isArray(v) ? v : Object.values(v).flat())),
      ...Object.values(MIRA_COPY.hi).flatMap(v => (typeof v === "string" ? [v] : Array.isArray(v) ? v : Object.values(v).flat())),
    ];
    for (const s of allStrings) {
      expect(s).not.toMatch(forbidden);
    }
  });

  it("pitch text with HTML shows as text", () => {
    const text = 'Hello <script>alert("x")</script> <b>bold</b> world';
    const { container } = render(<WhatYouWereTold text={text} claims={[]} />);
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("b")).toBeNull();
    expect(screen.getByText(text)).toBeInTheDocument();
  });

  it("sends PATCH /mira/pitches/{id} 300 ms after the last slider move", async () => {
    vi.useFakeTimers();
    const sheet: WideSheet = {
      sheet: "pitch",
      id: "pitch-1",
      title: "Pitch Check",
      subtitle: "Facts and questions, not a verdict",
      left: [{ type: "sentence", text: "Sir, guaranteed plan.", plain: "Sir, guaranteed plan." }],
      right: [
        { type: "figure", value: "4.5% a year", tone: "plain", plain: "4.5% a year" },
        { type: "rows", style: "checks", plain: "Checks", rows: [{ mark: "ok", label: "The return", sub: "Worked out." }] },
      ],
      sliders: [
        { key: "pay", label: "You pay each year", min: "10000", max: "500000", step: "5000", value: "100000", shown: "₹1,00,000" },
        { key: "rate", label: "Compare with a rate you choose", min: "0", max: "12", step: "0.5", value: "6", shown: "6.0%" },
      ],
    };
    const updateSpy = vi.spyOn(miraApi, "updatePitch").mockResolvedValue(sheet);

    render(<PitchCheck initialSheet={sheet} onClose={vi.fn()} />);

    const slider = screen.getByRole("slider", { name: /You pay each year/i });
    fireEvent.change(slider, { target: { value: "150000" } });
    act(() => {
      vi.advanceTimersByTime(150);
    });
    fireEvent.change(slider, { target: { value: "200000" } });
    act(() => {
      vi.advanceTimersByTime(300);
    });

    expect(updateSpy).toHaveBeenCalledTimes(1);
    expect(updateSpy).toHaveBeenCalledWith(
      "pitch-1",
      { sliders: { pay: "200000", rate: "6" } },
      expect.any(AbortSignal),
    );
  });
});
