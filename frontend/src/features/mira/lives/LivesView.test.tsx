import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, type MockInstance, vi } from "vitest";
import { liveLivesAll } from "../fixtures/live-lives-all";
import { liveLivesCollege } from "../fixtures/live-lives-college";
import * as livesApi from "../livesApi";
import type { Goal, GoalDraft, LivesGoal, LivesOut, LivesSetup, OneLife } from "../types";
import { AllGoals } from "./AllGoals";
import { Dots } from "./Dots";
import { LivesView, type LivesViewProps } from "./LivesView";

const HOUSE: LivesGoal = {
  goal_id: "g-house", label: "House", mode: "save", movable: true, on: true, looking_at: "the house", title: "1,000 lives, from today to the house",
  question: "Will the house money be enough?", subtitle: "You have ₹4 lakh for it today.", note: null, pot: "400000", ask: null,
  sliders: [{ key: "monthly", label: "SIP each month", min: "0", max: "50000", step: "1000", value: "7000", shown: "₹7,000", unit: "inr" }],
};
const CAR: LivesGoal = { ...HOUSE, goal_id: "g-car", label: "Car", looking_at: "the car", title: "1,000 lives, from today to the car", question: "Will the car money be enough?", pot: "100000" };
const SETUP: LivesSetup = {
  goals: [HOUSE, CAR],
  all: { label: "All together", movable: false, on: true, looking_at: "all your goals", title: "1,000 lives, all your goals at once", question: "Can we have all of it?",
    subtitle: "It is the same money.", note: null, pot: "500000", sliders: [{ ...HOUSE.sliders[0], label: "Saving each month", value: "14000", shown: "₹14,000" }] },
  examples: ["A trip in 2029, around 8 lakh"],
  missing: null,
};
const GOALS: Goal[] = [
  { id: "g-house", kind: "home", name: "House", amount_today: "1580000", target_date: "2030-12-01", movable: true, on: true },
  { id: "g-car", kind: "car", name: "Car", amount_today: "500000", target_date: "2029-12-01", movable: true, on: true },
];
const DRAFT: GoalDraft = { kind: "trip", name: "A trip", amount_today: "800000", target_date: "2029-12-31", rows: [{ label: "Cost today", value: "₹8 lakh" }], ask: null };
const LIVES: LivesOut = {
  ...liveLivesCollege.lives!.lives, per_goal: [], help: null, try_that: null, sliders: [], note: null, missing: null, months_of_history: 60,
};
const ONE: OneLife = { life: 51, reached: false, sentence: "**Life number 51.** The fund ends at ₹24.2 lakh.", big: "₹24.2 lakh", tail: null, target: "3500000", points: [{ x: "0", y: "1200000" }, { x: "1", y: "2420000" }] };
const PER_GOAL: LivesOut["per_goal"] = [
  { goal_id: "g-house", name: "House, ₹20 lakh", when: "4 years", note: "Alone 1000. With the rest 995.", alone: 1000, together: 995, on: true, movable: true, can_sooner: true, can_later: true },
  { goal_id: "g-car", name: "Car, ₹6 lakh", when: "3 years", note: "Alone 1000. With the rest 1000.", alone: 1000, together: 1000, on: true, movable: true, can_sooner: true, can_later: true },
];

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
        lives={{ ...LIVES, ...data.lives }}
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
        lives={{ ...LIVES, ...data.lives }}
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
    render(<AllGoals active saving={liveLivesAll.lives!.savingSlider} goals={liveLivesAll.lives!.allGoals!} help={null} />);
    expect(screen.queryByRole("button", { name: /College: one year/i })).toBeNull();
    expect(screen.getByRole("button", { name: "Car: one year sooner" })).toBeInTheDocument();
  });
});

describe("1,000 lives in the app", () => {
  let run: MockInstance<typeof livesApi.runLives>;
  beforeEach(() => {
    mockCanvas();
    vi.spyOn(livesApi, "getLivesSetup").mockResolvedValue(SETUP);
    vi.spyOn(livesApi, "getGoals").mockResolvedValue(GOALS);
    vi.spyOn(livesApi, "getOneLife").mockResolvedValue(ONE);
    vi.spyOn(livesApi, "readGoal").mockResolvedValue(DRAFT);
    run = vi.spyOn(livesApi, "runLives").mockResolvedValue(LIVES);
  });
  const show = (more: Partial<LivesViewProps> = {}) => render(<LivesView memberName="Meera" memberId="m1" onClose={vi.fn()} {...more} />);
  const last = () => run.mock.calls.at(-1)![0];
  const drawn = () => screen.findByRole("img");

  it("shows only the goals and words the server sent, and asks with its values", async () => {
    show();
    await drawn();
    expect(screen.getByText("Will the house money be enough?")).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/Aarav|Rohan|Retirement/);
    expect(last()).toMatchObject({ mode: "save", goal_ids: ["g-house"], pot: "400000", monthly: "7000", member_id: "m1" });
  });

  it("too little history: says why and asks for nothing", async () => {
    vi.spyOn(livesApi, "getLivesSetup").mockResolvedValue({ ...SETUP, missing: { type: "missing", title: "Not enough history", text: "This needs at least 36 months.", plain: "x" } });
    show();
    expect(await screen.findByText("This needs at least 36 months.")).toBeInTheDocument();
    expect(screen.queryByRole("img")).toBeNull();
    expect(run).not.toHaveBeenCalled();
  });

  it("an error is shown and Try again asks once more", async () => {
    run.mockRejectedValueOnce(new Error("offline"));
    show();
    expect(await screen.findByRole("alert")).toHaveTextContent("I couldn't finish that. Please try again.");
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await drawn();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("a slider that moved just before another goal was picked does not come back", async () => {
    show();
    await drawn();
    fireEvent.change(screen.getByRole("slider", { name: /SIP each month/ }), { target: { value: "20000" } });
    fireEvent.click(screen.getByRole("button", { name: "Car" }));
    await waitFor(() => expect(last().goal_ids).toEqual(["g-car"]));
    await new Promise(r => setTimeout(r, 400));
    expect(run.mock.calls.map(c => c[0].goal_ids[0])).toEqual(["g-house", "g-car"]);
  });

  it("all together: ticks, years and Try that all reach the server, and one goal always stays", async () => {
    run.mockResolvedValue({ ...LIVES, per_goal: PER_GOAL, help: "**What helps most:** more each month.", try_that: { monthly: "19000" } });
    show();
    await drawn();
    fireEvent.click(screen.getByRole("button", { name: "All together" }));
    fireEvent.click(await screen.findByRole("button", { name: "House: one year later" }));
    await waitFor(() => expect(last().moves).toEqual({ "g-house": 1 }));
    fireEvent.click(screen.getByRole("button", { name: "Try that" }));
    await waitFor(() => expect(last().monthly).toBe("19000"));
    fireEvent.click(screen.getByRole("checkbox", { name: /Car/ }));
    await waitFor(() => expect(last().goal_ids).toEqual(["g-house"]));
    fireEvent.click(screen.getByRole("checkbox", { name: /House/ }));
    expect(await screen.findByText("Keep at least one goal ticked.")).toBeInTheDocument();
    expect(last().goal_ids).toEqual(["g-house"]);
  });

  it("an own goal is saved only after Yes, and the saved goals stay", async () => {
    const save = vi.spyOn(livesApi, "saveGoals").mockImplementation(async goals => goals);
    show();
    await drawn();
    fireEvent.click(screen.getByRole("button", { name: "+ Your own" }));
    fireEvent.click(screen.getByRole("button", { name: "A trip in 2029, around 8 lakh" }));
    expect(await screen.findByText("Did I get this right?")).toBeInTheDocument();
    expect(save).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Yes, show me" }));
    await waitFor(() => expect(save).toHaveBeenCalledTimes(1));
    expect(save.mock.calls[0][0].map(g => g.name)).toEqual(["House", "Car", "A trip"]);
  });

  it("when the saved goals cannot be read, nothing is overwritten", async () => {
    vi.spyOn(livesApi, "getGoals").mockRejectedValue(new Error("offline"));
    const save = vi.spyOn(livesApi, "saveGoals");
    show();
    await drawn();
    fireEvent.click(screen.getByRole("button", { name: "+ Your own" }));
    fireEvent.click(screen.getByRole("button", { name: "A trip in 2029, around 8 lakh" }));
    fireEvent.click(await screen.findByRole("button", { name: "Yes, show me" }));
    expect(await screen.findByText("I couldn't finish that. Please try again.")).toBeInTheDocument();
    expect(save).not.toHaveBeenCalled();
    expect(screen.getByText("Did I get this right?")).toBeInTheDocument();
  });

  it("hide amounts hides them in one life too", async () => {
    show({ hidden: true });
    await drawn();
    fireEvent.click(screen.getByRole("button", { name: "An unlucky life" }));
    expect(await screen.findByText(/Life number 51/)).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/₹\d/);
  });
});
