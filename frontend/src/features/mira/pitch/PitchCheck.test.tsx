import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MIRA_COPY } from "../copy";
import * as miraApi from "../miraApi";
import { MiraPanel } from "../MiraPanel";
import type { Row, Turn, WideSheet } from "../types";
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

  it("shows missing block, second sentence, and marks from sheet.marks", () => {
    const sheet: WideSheet = {
      sheet: "pitch",
      id: "pitch-2",
      title: "Pitch Check",
      subtitle: "Facts and questions, not a verdict",
      left: [
        { type: "sentence", text: "Guaranteed double your money.", plain: "Guaranteed double your money." },
        { type: "sentence", text: "Pasted today.", small: true, plain: "Pasted today." },
      ],
      right: [
        { type: "sentence", text: "First sentence.", plain: "First sentence." },
        { type: "sentence", text: "Second sentence.", plain: "Second sentence." },
        { type: "missing", title: "Missing cover", text: "Cover amount is not mentioned.", plain: "Missing cover" },
        { type: "rows", style: "checks", plain: "Checks", rows: [{ mark: "ok", label: "Guaranteed", sub: "Check page." }] },
      ],
      marks: [{ start: 0, end: 10, number: 1 }],
    };

    render(<PitchCheck initialSheet={sheet} onClose={vi.fn()} />);
    expect(screen.getByText("Pasted today.")).toBeInTheDocument();
    expect(screen.getByText("Second sentence.")).toBeInTheDocument();
    expect(screen.getByText("Missing cover")).toBeInTheDocument();
    expect(screen.getByText("Cover amount is not mentioned.")).toBeInTheDocument();
    const mark = document.querySelector("mark");
    expect(mark).toHaveTextContent("Guaranteed1");

    fireEvent.click(document.querySelector(".mira-wa")!);
    const box = screen.getByRole("textbox", { name: MIRA_COPY.en.pitchTextareaAria });
    fireEvent.change(box, { target: { value: "Changed text" } });
    expect(document.querySelector("mark")).toBeNull();
  });

  it("waits for a running check when a slider moves", async () => {
    vi.useFakeTimers();
    const initial: WideSheet = {
      sheet: "pitch",
      id: "pitch-1",
      title: "Pitch Check",
      subtitle: "Facts and questions, not a verdict",
      left: [{ type: "sentence", text: "Old text", plain: "Old text" }],
      right: [{ type: "sentence", text: "Old result", plain: "Old result" }],
      sliders: [
        { key: "rate", label: "Rate", min: "0", max: "12", step: "0.5", value: "6", shown: "6.0%" },
      ],
    };
    const checked: WideSheet = { ...initial, id: "pitch-2", left: [{ type: "sentence", text: "New text", plain: "New text" }] };

    let resolveCheck!: (v: WideSheet) => void;
    let checkSignal: AbortSignal | undefined;
    vi.spyOn(miraApi, "checkPitch").mockImplementation((_body, signal) => {
      checkSignal = signal;
      return new Promise(res => { resolveCheck = res; });
    });
    const updateSpy = vi.spyOn(miraApi, "updatePitch").mockResolvedValue(checked);

    render(<PitchCheck initialSheet={initial} onClose={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.pitchCheckButton }));
    const slider = screen.getByRole("slider", { name: /Rate/i });
    expect(slider).not.toBeDisabled();
    fireEvent.change(slider, { target: { value: "8" } });
    act(() => { vi.advanceTimersByTime(300); });

    expect(checkSignal?.aborted).toBe(false);
    expect(updateSpy).not.toHaveBeenCalled();

    await act(async () => {
      resolveCheck(checked);
      await Promise.resolve();
    });

    expect(updateSpy).toHaveBeenCalledWith("pitch-2", { sliders: { rate: "8" } }, expect.any(AbortSignal));
  });

  it("saves once on two taps and frees Save after a new check", async () => {
    const sheet: WideSheet = {
      sheet: "pitch",
      id: "pitch-1",
      title: "Pitch Check",
      subtitle: "Facts and questions, not a verdict",
      left: [{ type: "sentence", text: "Checked text", plain: "Checked text" }],
      right: [
        {
          type: "next",
          style: "foot",
          plain: "Save",
          items: [{ label: "Save to Promise Book", primary: true, do: { kind: "sheet", sheet: "promises", id: "pitch-1" } }],
        },
      ],
    };

    let resolveSave!: () => void;
    const saveSpy = vi.spyOn(miraApi, "savePromise").mockImplementation(
      () => new Promise(res => { resolveSave = () => res({ id: "pr-1", about: "Pitch", person: null, promised: "Checked text", found: null, status: "waiting", return_by: null, document: null }); }),
    );
    vi.spyOn(miraApi, "checkPitch").mockResolvedValue({ ...sheet, id: "pitch-2" });

    render(<PitchCheck initialSheet={sheet} onClose={vi.fn()} />);
    fireEvent.change(screen.getByRole("textbox", { name: MIRA_COPY.en.pitchTextareaAria }), { target: { value: "Edited box text" } });

    const saveBtn = screen.getByRole("button", { name: "Save to Promise Book" });
    fireEvent.click(saveBtn);
    expect(saveBtn).toBeDisabled();
    expect(saveBtn).toHaveTextContent(MIRA_COPY.en.pitchSavedToast);
    fireEvent.click(saveBtn);
    expect(saveSpy).toHaveBeenCalledTimes(1);
    expect(saveSpy).toHaveBeenCalledWith({ pitch_id: "pitch-1", promised: "Checked text" });

    await act(async () => {
      resolveSave();
      await Promise.resolve();
    });
    expect(saveBtn).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.pitchCheckButton }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Save to Promise Book" })).not.toBeDisabled();
    });
  });

  it("saves to Promise Book directly from MiraPanel when sheet action has an id", async () => {
    const saveSpy = vi.spyOn(miraApi, "savePromise").mockResolvedValue({
      id: "pr-2", about: "Brochure", person: null, promised: "18%", found: null, status: "waiting", return_by: null, document: null,
    });
    const onShowToast = vi.fn();
    const turn: Turn = {
      id: "t-n2",
      thread_id: "th-n2",
      language: "en",
      question: "Is what this brochure says right?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "next",
          style: "foot",
          plain: "Save to Promise Book",
          items: [{ label: "Save to Promise Book", primary: true, do: { kind: "sheet", sheet: "promises", id: "pitch-9" } }],
        },
      ],
    };

    render(
      <MiraPanel
        status={null}
        chips={[]}
        briefing={null}
        turns={[turn]}
        streaming={false}
        steps={[]}
        pendingQuestion={null}
        streamError={null}
        scopeNotice={null}
        consentNeeded={false}
        highlight={null}
        onClose={vi.fn()}
        onNewChat={vi.fn()}
        onAsk={vi.fn()}
        onStop={vi.fn()}
        onRetry={vi.fn()}
        onReact={vi.fn().mockResolvedValue(true)}
        onChangeMemory={vi.fn().mockResolvedValue(true)}
        onShowToast={onShowToast}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Save to Promise Book" }));
    expect(saveSpy).toHaveBeenCalledWith({ pitch_id: "pitch-9" });
    await waitFor(() => {
      expect(onShowToast).toHaveBeenCalledWith(MIRA_COPY.en.pitchSavedToast);
    });
  });

  it("only the slider that moved goes to the new pitch, the others keep the new pitch's own amounts", async () => {
    vi.useFakeTimers();
    const slider = (key: string, label: string, value: string) => ({ key, label, min: "0", max: "500000", step: "1", value, shown: value });
    const old: WideSheet = {
      sheet: "pitch", id: "pitch-old", title: "Pitch Check", subtitle: "", right: [],
      left: [{ type: "sentence", text: "Pay 1 lakh", plain: "Pay 1 lakh" }],
      sliders: [slider("pay", "You pay", "100000"), slider("rate", "Rate", "6")],
    };
    const fresh: WideSheet = { ...old, id: "pitch-new", sliders: [slider("pay", "You pay", "50000"), slider("rate", "Rate", "6")] };
    let resolveCheck!: (v: WideSheet) => void;
    let lateReply!: (v: WideSheet) => void;
    vi.spyOn(miraApi, "checkPitch").mockReturnValue(new Promise(res => { resolveCheck = res; }));
    const updateSpy = vi.spyOn(miraApi, "updatePitch")
      .mockReturnValueOnce(new Promise(res => { lateReply = res; }))
      .mockResolvedValue(fresh);
    render(<PitchCheck initialSheet={old} onClose={vi.fn()} />);

    fireEvent.change(screen.getByRole("slider", { name: /Rate/ }), { target: { value: "7" } });
    act(() => { vi.advanceTimersByTime(300); });
    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.pitchCheckButton }));
    fireEvent.change(screen.getByRole("slider", { name: /Rate/ }), { target: { value: "8" } });
    act(() => { vi.advanceTimersByTime(300); });
    await act(async () => { resolveCheck(fresh); await Promise.resolve(); });
    await act(async () => { lateReply(old); await Promise.resolve(); });   // the old pitch answers last

    expect(updateSpy).toHaveBeenLastCalledWith("pitch-new", { sliders: { pay: "50000", rate: "8" } }, expect.any(AbortSignal));
    expect(screen.getByRole("slider", { name: /You pay/ })).toHaveValue("50000");
  });
});
