import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { liveLivesAll } from "../fixtures/live-lives-all";
import { liveLivesCollege } from "../fixtures/live-lives-college";
import * as livesApi from "../livesApi";
import type { Goal, LivesOut, OneLife as OneLifeDto } from "../types";
import { AllGoals } from "./AllGoals";
import { Dots } from "./Dots";
import { LivesView } from "./LivesView";

const GOALS: Goal[] = [
  { id: "college", kind: "college", name: "Aarav’s college", amount_today: "2540000", target_date: "2032-06-01", movable: false, on: true },
  { id: "house", kind: "home", name: "House", amount_today: "1580000", target_date: "2030-12-01", movable: true, on: true },
  { id: "car", kind: "car", name: "Car", amount_today: "500000", target_date: "2029-12-01", movable: true, on: true },
  { id: "retire", kind: "retirement", name: "Retirement", amount_today: null, target_date: null, movable: false, on: true },
];

const ONE_LIFE_REPLY: OneLifeDto = {
  life: 1,
  reached: false,
  sentence: "**Life number 1.** A rough ride. The worst fall was 32%, around 2031. Aarav’s fund ends at ₹24.2 lakh.",
  points: [
    { x: "0", y: "1200000" },
    { x: "1", y: "1850000" },
    { x: "2", y: "2420000" },
  ],
};

function mockCanvas() {
  const arc = vi.fn();
  const ctx = {
    setTransform: vi.fn(),
    clearRect: vi.fn(),
    beginPath: vi.fn(),
    moveTo: vi.fn(),
    lineTo: vi.fn(),
    stroke: vi.fn(),
    arc,
    fill: vi.fn(),
    setLineDash: vi.fn(),
    measureText: vi.fn(() => ({ width: 80 })),
    fillText: vi.fn(),
    globalAlpha: 1,
    fillStyle: "",
    strokeStyle: "",
    lineWidth: 1,
    font: "",
    textAlign: "left" as CanvasTextAlign,
  };
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(ctx as unknown as CanvasRenderingContext2D);
  return { arc, ctx };
}

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("Packet F4: 1,000 lives", () => {
  it("1,000 dots are drawn from the columns", () => {
    const { arc } = mockCanvas();
    const data = liveLivesCollege.lives!;
    render(
      <Dots
        title={data.title}
        activeKey={data.activeKey}
        lives={data.lives}
        scenarios={[
          { key: "college", label: "College" },
          { key: "house", label: "House" },
          { key: "car", label: "Car" },
          { key: "retire", label: "Retirement" },
          { key: "all", label: "All together" },
          { key: "new", label: "+ Your own" },
        ]}
        staticMode
        onSelectScenario={vi.fn()}
        onSelectLife={vi.fn()}
      />,
    );

    expect(arc).toHaveBeenCalledTimes(1000);
  });

  it("keyboard walks the dots", () => {
    mockCanvas();
    const onSelectLife = vi.fn();
    const data = liveLivesCollege.lives!;
    render(
      <Dots
        title={data.title}
        activeKey={data.activeKey}
        lives={data.lives}
        scenarios={[{ key: "college", label: "College" }]}
        onSelectScenario={vi.fn()}
        onSelectLife={onSelectLife}
      />,
    );

    const canvas = screen.getByRole("img");
    fireEvent.keyDown(canvas, { key: "ArrowRight" });
    expect(onSelectLife).toHaveBeenCalledWith(1);

    fireEvent.keyDown(canvas, { key: "ArrowRight" });
    expect(onSelectLife).toHaveBeenCalledWith(2);

    fireEvent.keyDown(canvas, { key: "ArrowLeft" });
    expect(onSelectLife).toHaveBeenCalledWith(1);
  });

  it("goal that cannot move has no step", () => {
    render(
      <AllGoals
        active
        savingValue="33000"
        savingShown="₹33,000"
        goals={liveLivesAll.lives!.allGoals!}
        help={liveLivesAll.lives!.allHelp ?? null}
      />,
    );

    expect(screen.queryByRole("button", { name: /College: one year/i })).toBeNull();
    expect(screen.getByRole("button", { name: "Car: one year sooner" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "House: one year later" })).toBeInTheDocument();
  });

  it("not enough history shows the missing block and no dots", () => {
    const data: LivesOut = {
      ...liveLivesCollege.lives!.lives,
      reached: 0,
      columns: [],
      months_of_history: 4,
      help: "Import at least 12 months of statements to run 1,000 lives.",
    };
    render(
      <Dots
        title="1,000 lives, from today to Aarav’s college"
        activeKey="college"
        lives={data}
        scenarios={[{ key: "college", label: "College" }]}
        onSelectScenario={vi.fn()}
        onSelectLife={vi.fn()}
      />,
    );

    expect(screen.queryByRole("img")).toBeNull();
    expect(screen.getByText("Not enough history yet")).toBeInTheDocument();
    expect(screen.getByText("Import at least 12 months of statements to run 1,000 lives.")).toBeInTheDocument();
  });

  it("an own goal is not added before yes", async () => {
    mockCanvas();
    vi.spyOn(livesApi, "getGoals").mockResolvedValue(GOALS);
    vi.spyOn(livesApi, "runLives").mockResolvedValue(liveLivesCollege.lives!.lives);
    vi.spyOn(livesApi, "getOneLife").mockResolvedValue(ONE_LIFE_REPLY);
    const saveSpy = vi.spyOn(livesApi, "saveGoals").mockResolvedValue(GOALS);
    vi.spyOn(livesApi, "parseOwnGoal").mockResolvedValue({
      id: "t-own",
      thread_id: "th-own",
      language: "en",
      question: "Take my parents to Europe in 2029, around 8 lakh",
      route: "model",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "rows",
          style: "facts",
          plain: "Take my parents to Europe, Cost today ₹8 lakh, When in 3 years, Cost by then ₹9.5 lakh",
          rows: [
            { label: "Name", value: "Take my parents to Europe" },
            { label: "Cost today", value: "₹8 lakh", field: "800000" },
            { label: "When", value: "in 3 years", field: "2029-12-31" },
            { label: "Cost by then, prices up 6% a year", value: "₹9.5 lakh" },
          ],
        },
      ],
    });

    render(<LivesView memberName="Rohan" onClose={vi.fn()} />);
    await waitFor(() => expect(livesApi.runLives).toHaveBeenCalled());

    fireEvent.click(screen.getByRole("button", { name: "+ Your own" }));
    fireEvent.click(screen.getByRole("button", { name: "Take my parents to Europe in 2029, around 8 lakh" }));

    expect(await screen.findByText("Did I get this right?")).toBeInTheDocument();
    expect(saveSpy).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Yes, show me" }));
    await waitFor(() => expect(saveSpy).toHaveBeenCalledTimes(1));
  });
});
