import fs from "node:fs";
import path from "node:path";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AnswerBlocks } from "./AnswerBlocks";
import { Chart } from "./blocks/Chart";
import { GalleryCaseView } from "./gallery/Gallery";
import { GALLERY_CASES, getGalleryCase } from "./gallery/cases";
import * as miraApi from "./miraApi";
import { MiraPanel } from "./MiraPanel";
import type { Block, MiraStatus, Receipt, Turn } from "./types";

const CASES = GALLERY_CASES.map(c => c.name);

function normalizeText(s: string | null | undefined): string {
  return (s ?? "").replace(/\s+/g, " ").trim();
}

function signature(root: Element): { tag: string; cls: string; text: string }[] {
  const out: { tag: string; cls: string; text: string }[] = [];
  const walk = (el: Element) => {
    const cls = (el.getAttribute("class") ?? "").split(/\s+/).filter(Boolean).sort().join(" ");
    const directText = Array.from(el.childNodes)
      .filter(n => n.nodeType === Node.TEXT_NODE)
      .map(n => n.textContent ?? "")
      .join(" ");
    out.push({ tag: el.tagName.toLowerCase(), cls, text: normalizeText(directText) });
    for (const child of Array.from(el.children)) {
      walk(child);
    }
  };
  walk(root);
  return out;
}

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

const RECEIPT_DATA: Receipt = {
  id: "r-m3",
  title: "Why did my total change this month?",
  formula: "Today minus 30 Nov minus new money equals market gain.",
  inputs: [{ label: "Units bought 12 May 2023", value: "₹1,62,000" }],
  figures: [{ label: "Tax and exit load", value: "₹1,133", total: true }],
  data_dates: [{ label: "Prices of", value: "24 Dec 2026" }],
  left_out: ["gains from a folio last updated on 2 Oct."],
  rule_version: "Tax rules, version 3.",
  newer_data: true,
};

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("Packet F2: AnswerBlocks and ReceiptSheet", () => {
  it.each(CASES)("%s has the same tags, classes and texts as its markup file", name => {
    const markupPath = path.resolve(
      __dirname,
      "../../../../Docs/orchestration/mira-reference/markup",
      `${name}.html`,
    );
    const html = fs.readFileSync(markupPath, "utf8");
    const doc = new DOMParser().parseFromString(html, "text/html");
    const expectedRoot = doc.body.firstElementChild!;
    const item = getGalleryCase(name)!;
    const { container } = render(<GalleryCaseView item={item} />);
    const actualRoot = container.firstElementChild!;
    expect(signature(actualRoot)).toEqual(signature(expectedRoot));
  });

  // [RF]
  it("unknown block shows plain text", () => {
    const unknown = { type: "future_widget", plain: "Fallback plain explanation" } as unknown as Block;
    render(<AnswerBlocks blocks={[unknown]} />);
    expect(screen.getByText("Fallback plain explanation")).toBeInTheDocument();
  });

  // [RF]
  it("long fund name wraps and ₹99,99,99,999 does not push the row out", () => {
    const longRow: Block = {
      type: "rows",
      style: "lines",
      plain: "Long fund ₹99,99,99,999",
      rows: [
        {
          label: "Very Long Mutual Fund Name Direct Plan Growth Option Institutional Series",
          value: "₹99,99,99,999",
        },
      ],
    };
    const { container } = render(<AnswerBlocks blocks={[longRow]} />);
    const row = container.querySelector(".mira-ln")!;
    expect(row).toHaveTextContent("Very Long Mutual Fund Name Direct Plan Growth Option Institutional Series");
    expect(row).toHaveTextContent("₹99,99,99,999");
  });

  it("only the last slider move is shown", () => {
    vi.useFakeTimers();
    const onAgain = vi.fn();
    render(
      <Chart
        chart="lots"
        plain="Amount taken out"
        points={[{ x: "2023", y: "100", label: "Bought 2023" }]}
        sliders={[
          {
            key: "amount",
            label: "Amount taken out",
            min: "50000",
            max: "300000",
            step: "1000",
            value: "200000",
            shown: "₹2,00,000",
          },
        ]}
        onAgain={onAgain}
      />,
    );

    const slider = screen.getByRole("slider", { name: "Amount taken out" });
    fireEvent.change(slider, { target: { value: "100000" } });
    act(() => {
      vi.advanceTimersByTime(150);
    });
    fireEvent.change(slider, { target: { value: "250000" } });
    act(() => {
      vi.advanceTimersByTime(300);
    });

    expect(onAgain).toHaveBeenCalledTimes(1);
    expect(onAgain).toHaveBeenCalledWith({ memberKey: undefined, sliders: { amount: "250000" } });
  });

  it("server text with <b> shows as text", () => {
    render(
      <AnswerBlocks
        blocks={[{ type: "sentence", text: "Hello <b>world</b>", plain: "Hello <b>world</b>" }]}
      />,
    );
    expect(screen.getByText("Hello <b>world</b>")).toBeInTheDocument();
  });

  it("a month where the market fell more than you added stays inside the chart", () => {
    render(<Chart chart="waterfall" plain="Fell" points={[{ x: "30 Nov", y: "4671900" }, { x: "New money", y: "33000" }, { x: "Market", y: "-80000" }, { x: "Today", y: "4624900" }]} />);
    const bars = [...screen.getByRole("img").querySelectorAll("rect")].map(r => [Number(r.getAttribute("y")), Number(r.getAttribute("height"))]);
    for (const [y, height] of bars) { expect(y).toBeGreaterThanOrEqual(24); expect(y + height).toBeLessThanOrEqual(142); }
    expect(bars[3][1]).toBeLessThan(bars[0][1]);
  });

  it("every chart has its plain text", () => {
    const charts: Block[] = [
      { type: "chart", chart: "waterfall", plain: "Waterfall plain", points: [{ x: "A", y: "10" }, { x: "B", y: "20" }] },
      { type: "chart", chart: "split", plain: "Split plain", points: [{ x: "A", y: "10", label: "A" }] },
      { type: "chart", chart: "lots", plain: "Lots plain", points: [{ x: "A", y: "10", label: "A" }] },
      { type: "chart", chart: "compare", plain: "Compare plain", points: [{ x: "A", y: "10", amount: "10" }] },
      { type: "chart", chart: "line", plain: "Line plain", points: [{ x: "2020", y: "10" }, { x: "2026", y: "20" }] },
      { type: "chart", chart: "sure", plain: "Sure plain", points: [{ x: "How sure", y: "72", label: "Fairly sure" }] },
    ];
    render(<AnswerBlocks blocks={charts} />);
    for (const label of ["Waterfall plain", "Split plain", "Lots plain", "Compare plain", "Line plain", "Sure plain"]) {
      expect(screen.getByRole("img", { name: label })).toBeInTheDocument();
    }
  });

  it("receipt opens, traps focus and closes to the same button", async () => {
    vi.spyOn(miraApi, "getReceipt").mockResolvedValue(RECEIPT_DATA);
    const turn: Turn = {
      id: "t-r",
      thread_id: "th-r",
      language: "en",
      question: "Why?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "next",
          style: "foot",
          plain: "Show the working",
          items: [{ label: "Show the working", do: { kind: "receipt", id: "r-m3" } }],
        },
      ],
    };

    render(
      <MiraPanel
        status={ENABLED_STATUS}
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
      />,
    );

    const trigger = screen.getByRole("button", { name: "Show the working" });
    trigger.focus();
    fireEvent.click(trigger);

    const dialog = await screen.findByRole("dialog", { name: "How this was worked out" });
    expect(dialog).toBeInTheDocument();
    expect(await screen.findByText("Newer data is available")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save as PDF" })).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog", { name: "How this was worked out" })).toBeNull());
    expect(trigger).toHaveFocus();
  });
});
