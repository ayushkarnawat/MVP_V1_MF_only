import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { k5 } from "./fixtures/k5";
import { GalleryCaseView } from "./gallery/Gallery";
import { Talk } from "./Talk";
import type { Turn } from "./types";

const CHECKED_TURN: Turn = {
  id: "t-k3-1",
  thread_id: "th-k3",
  language: "en",
  question: "what if IT falls 10% more?",
  route: "model",
  chips: [],
  highlight: null,
  test_version: false,
  blocks: [
    {
      type: "rows",
      style: "lines",
      plain: "IT exposure ₹8,75,000",
      rows: [{ label: "Your money in IT companies", value: "₹8,75,000, or 18.4%" }],
    },
    {
      type: "sentence",
      text: "About **₹87,500** off the family total, if nothing else moves.",
      plain: "About ₹87,500 off the family total, if nothing else moves.",
    },
  ],
};

describe("Packet F3: Talk and k5", () => {
  it("shows the figures first, then the words", async () => {
    render(<Talk turns={[CHECKED_TURN]} onAction={vi.fn()} />);
    expect(screen.getByText("₹8,75,000, or 18.4%")).toBeInTheDocument();
    expect(screen.queryByText(/if nothing else moves/i)).not.toBeInTheDocument();
    expect(await screen.findByText(/if nothing else moves/i)).toBeInTheDocument();
  });

  it("an answer without words (their check failed) shows its figures, and no block is dropped", () => {
    const turn: Turn = {
      ...CHECKED_TURN,
      blocks: [CHECKED_TURN.blocks[0], { type: "missing", title: "No folio yet", text: "Import a statement first.", plain: "No folio yet" }],
    };
    render(<Talk turns={[turn]} staticMode />);
    expect(screen.getByText("Your money in IT companies")).toBeInTheDocument();
    expect(screen.getByText("Import a statement first.")).toBeInTheDocument();
  });

  it("k5 has no recommendation words beside the list", () => {
    const { container } = render(<GalleryCaseView item={k5} />);
    const lines = Array.from(container.querySelectorAll(".mira-ln")).map(el => el.textContent ?? "");
    expect(lines).toHaveLength(3);
    for (const line of lines) {
      expect(line).not.toMatch(/\b(recommend|recommended|buy|best|pick|top pick)\b/i);
    }
    expect(screen.getByText("Sorted by past return on 25 Dec. Not a recommendation.")).toBeInTheDocument();
  });

  it("renders quoted note inside p.mira-mi", () => {
    const turnWithQuote: Turn = {
      id: "t-q",
      thread_id: "th-q",
      language: "en",
      question: "How am I doing?",
      route: "model",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "You wrote in January 2025: <q>Panicked in the fall. Waited. Glad I did.</q> That fall took 14.2%.",
          plain: "You wrote in January 2025: Panicked in the fall. Waited. Glad I did. That fall took 14.2%.",
        },
      ],
    };

    const { container } = render(<Talk turns={[turnWithQuote]} staticMode />);
    const qEl = container.querySelector("p.mira-mi q");
    expect(qEl).not.toBeNull();
    expect(qEl?.textContent).toBe("Panicked in the fall. Waited. Glad I did.");
  });
});
