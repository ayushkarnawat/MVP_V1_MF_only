import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LineAreaChart } from "@/components/ui/charts/line-area-chart";
import { HistoryChart } from "@/features/history/HistoryChart";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import * as miraApi from "../miraApi";
import { MiraProvider, useMira } from "../MiraProvider";
import type { MiraStatus, Turn } from "../types";
import { CircleLayer } from "./CircleLayer";
import { pickRange, type PickSeries } from "./pick";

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

const SAMPLE_CIRCLE_TURN: Turn = {
  id: "tc-1",
  thread_id: "th-c1",
  language: "en",
  question: "Alpha fell 12.1% here",
  route: "pattern",
  chips: [],
  highlight: null,
  test_version: false,
  blocks: [{ type: "sentence", text: "It fell from ₹2,74,812 to ₹2,41,522.", plain: "It fell from ₹2,74,812 to ₹2,41,522." }],
};

function makeCircle(cx: number, cy: number, rx = 38, ry = 8): [number, number][] {
  const pts: [number, number][] = [];
  for (let i = 0; i < 24; i++) {
    const t = (i / 24) * Math.PI * 2;
    pts.push([cx + Math.cos(t) * rx, cy + Math.sin(t) * ry]);
  }
  return pts;
}

function buildThreeCloseLines(): PickSeries[] {
  const dates = Array.from({ length: 20 }, (_, i) => `2026-01-${String(i + 1).padStart(2, "0")}`);
  return [
    {
      key: "alpha",
      points: dates.map((at, i) => ({ x: 40 + i * 30, y: 80 + Math.sin(i * 0.4) * 3, at })),
    },
    {
      key: "beacon",
      points: dates.map((at, i) => ({ x: 40 + i * 30, y: 98 + Math.cos(i * 0.4) * 3, at })),
    },
    {
      key: "foxtrot",
      points: dates.map((at, i) => ({ x: 40 + i * 30, y: 116 + Math.sin(i * 0.3) * 3, at })),
    },
  ];
}

function renderWithMira(
  ui: React.ReactElement,
  {
    enabled = true,
    language = "en" as "en" | "hi",
    viewMode = "aggregate" as "aggregate" | "member",
    memberId = null as string | null,
  } = {},
) {
  vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...ENABLED_STATUS, enabled, language });
  vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
  return render(
    <MemoryRouter>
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
        <MiraProvider>{ui}</MiraProvider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
}

describe("Packet F6: CircleLayer and pickRange", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("picks the right line among three close ones across 30 sample circles", () => {
    const three = buildThreeCloseLines();
    for (let sIdx = 0; sIdx < 3; sIdx++) {
      const target = three[sIdx];
      for (let sample = 0; sample < 10; sample++) {
        const centerIdx = 2 + sample;
        const pt = target.points[centerIdx];
        const circle = makeCircle(pt.x + 15, pt.y, 48, 8);
        const result = pickRange(circle, three);
        expect(result).toHaveProperty("series", target.key);
        if ("series" in result) {
          expect(result.from <= result.to).toBe(true);
        }
      }
    }
  });

  it("close call asks which line", () => {
    const closeLines: PickSeries[] = [
      {
        key: "fund_a",
        points: [
          { x: 100, y: 100, at: "2026-01-01" },
          { x: 130, y: 100, at: "2026-01-02" },
          { x: 160, y: 100, at: "2026-01-03" },
          { x: 190, y: 100, at: "2026-01-04" },
          { x: 220, y: 100, at: "2026-01-05" },
        ],
      },
      {
        key: "fund_b",
        points: [
          { x: 100, y: 108, at: "2026-01-01" },
          { x: 130, y: 108, at: "2026-01-02" },
          { x: 160, y: 108, at: "2026-01-03" },
          { x: 190, y: 108, at: "2026-01-04" },
          { x: 220, y: 108, at: "2026-01-05" },
        ],
      },
    ];
    const result = pickRange(makeCircle(160, 104, 70, 20), closeLines);
    expect(result).toEqual({ ask: ["fund_a", "fund_b"] });
  });

  it("circle outside the lines says so", async () => {
    const three = buildThreeCloseLines();
    const empty = pickRange(makeCircle(400, 380, 30, 20), three);
    expect(empty).toEqual({ ask: [] });

    renderWithMira(
      <div style={{ position: "relative", width: 600, height: 300 }}>
        <CircleLayer
          chart="home_wealth"
          series={three.map(s => ({ key: s.key, points: s.points }))}
          toX={i => 40 + i * 30}
          toY={v => v}
          width={600}
          height={300}
        />
      </div>,
    );

    const btn = await screen.findByRole("button", { name: /Circle to ask/i });
    fireEvent.click(btn);
    const overlay = screen.getByTestId("mira-circle-overlay");
    overlay.getBoundingClientRect = () => ({ left: 0, top: 0, width: 600, height: 300, right: 600, bottom: 300, x: 0, y: 0, toJSON: () => {} });
    fireEvent.pointerDown(overlay, { clientX: 500, clientY: 280, pointerId: 1 });
    fireEvent.pointerMove(overlay, { clientX: 520, clientY: 280, pointerId: 1 });
    fireEvent.pointerMove(overlay, { clientX: 520, clientY: 295, pointerId: 1 });
    fireEvent.pointerMove(overlay, { clientX: 500, clientY: 295, pointerId: 1 });
    fireEvent.pointerUp(overlay);
    expect(screen.getAllByText(/outside the lines/i).length).toBeGreaterThanOrEqual(1);
  });

  it("keyboard gives the same range", async () => {
    vi.spyOn(miraApi, "postPoints").mockResolvedValue(SAMPLE_CIRCLE_TURN);
    const onRange = vi.fn();
    const series = buildThreeCloseLines().slice(0, 1);
    renderWithMira(
      <div style={{ position: "relative", width: 600, height: 300 }}>
        <CircleLayer
          chart="home_wealth"
          series={series}
          toX={i => 40 + i * 30}
          toY={v => v}
          width={600}
          height={300}
          onRange={onRange}
        />
      </div>,
    );

    const btn = await screen.findByRole("button", { name: /Circle to ask/i });
    const container = btn.closest("[data-mira-circle]")!;
    fireEvent.keyDown(container, { key: "c" });
    fireEvent.keyDown(container, { key: "ArrowRight", shiftKey: true });
    fireEvent.keyDown(container, { key: "Enter" });
    expect(onRange).toHaveBeenCalledWith({
      series: "alpha",
      from: "2026-01-10",
      to: "2026-01-13",
    });
  });

  it("a chart with no dates does not show the button", async () => {
    renderWithMira(
      <div style={{ position: "relative", width: 400, height: 240 }}>
        <CircleLayer
          chart="home_wealth"
          series={[{ key: "value", name: "Portfolio", values: [100, 120, 110] }]}
          toX={i => i * 50}
          toY={v => v}
          width={400}
          height={240}
        />
      </div>,
    );
    await act(async () => {
      await Promise.resolve();
    });
    expect(screen.queryByRole("button", { name: /Circle to ask/i })).toBeNull();
  });

  it("a drag of a handle over 20 moves asks once on release", async () => {
    const postSpy = vi.spyOn(miraApi, "postPoints").mockResolvedValue(SAMPLE_CIRCLE_TURN);
    const series = buildThreeCloseLines().slice(0, 1);
    renderWithMira(
      <div style={{ position: "relative", width: 600, height: 300 }}>
        <CircleLayer
          chart="home_wealth"
          series={series}
          toX={i => 40 + i * 30}
          toY={v => v}
          width={600}
          height={300}
        />
      </div>,
    );

    const btn = await screen.findByRole("button", { name: /Circle to ask/i });
    const parent = btn.closest("[data-mira-circle]")!.parentElement!;
    fireEvent.keyDown(parent, { key: "c" });

    const overlay = screen.getByTestId("mira-circle-overlay");
    overlay.getBoundingClientRect = () => ({ left: 0, top: 0, width: 600, height: 300, right: 600, bottom: 300, x: 0, y: 0, toJSON: () => {} });

    const toHandle = screen.getByRole("slider", { name: "To" });
    fireEvent.pointerDown(toHandle, { clientX: 370, clientY: 80, pointerId: 1 });
    for (let step = 1; step <= 20; step++) {
      fireEvent.pointerMove(window, { clientX: 370 + step * 5, clientY: 80, pointerId: 1 });
    }
    expect(postSpy).not.toHaveBeenCalled();
    fireEvent.pointerUp(window, { pointerId: 1 });
    expect(postSpy).toHaveBeenCalledTimes(1);
  });

  it("a pause in the middle of a handle drag keeps the handle, and the range stays on the chart after the answer", async () => {
    const postSpy = vi.spyOn(miraApi, "postPoints").mockResolvedValue(SAMPLE_CIRCLE_TURN);
    renderWithMira(
      <div style={{ position: "relative", width: 600, height: 300 }}>
        <CircleLayer chart="home_wealth" series={buildThreeCloseLines().slice(0, 1)} toX={i => 40 + i * 30} toY={v => v} width={600} height={300} />
      </div>,
    );
    const btn = await screen.findByRole("button", { name: /Circle to ask/i });
    fireEvent.keyDown(btn.closest("[data-mira-circle]")!.parentElement!, { key: "c" });
    screen.getByTestId("mira-circle-overlay").getBoundingClientRect = () => ({ left: 0, top: 0, width: 600, height: 300, right: 600, bottom: 300, x: 0, y: 0, toJSON: () => {} });
    const handle = screen.getByRole("slider", { name: "To" });
    vi.useFakeTimers();
    fireEvent.pointerDown(handle, { clientX: 370, clientY: 80, pointerId: 1 });
    fireEvent.pointerMove(window, { clientX: 400, clientY: 80, pointerId: 1 });
    await act(async () => { vi.advanceTimersByTime(400); });
    expect(postSpy).toHaveBeenCalledTimes(1);
    expect(handle).toBeInTheDocument();
    fireEvent.pointerMove(window, { clientX: 460, clientY: 80, pointerId: 1 });
    fireEvent.pointerUp(window, { pointerId: 1 });
    expect(postSpy).toHaveBeenCalledTimes(2);
    const [first, second] = postSpy.mock.calls.map(call => call[0]);
    expect(second.from).toBe(first.from);
    expect(second.to > first.to).toBe(true);
    vi.useRealTimers();
    // The first Esc is for the layer: Mira stays open and the range stays marked.
    fireEvent.keyDown(document.body, { key: "Escape" });
    expect(screen.queryByTestId("mira-circle-overlay")).toBeNull();
    expect(screen.getByTestId("mira-circle-mark")).toHaveStyle({ pointerEvents: "none" });
  });

  it("the button can be pressed while the layer is awake, and Enter on it never asks", async () => {
    const postSpy = vi.spyOn(miraApi, "postPoints").mockResolvedValue(SAMPLE_CIRCLE_TURN);
    const series = buildThreeCloseLines().slice(0, 1);
    renderWithMira(
      <div style={{ position: "relative", width: 600, height: 300 }}>
        <CircleLayer
          chart="home_wealth"
          series={series}
          toX={i => 40 + i * 30}
          toY={v => v}
          width={600}
          height={300}
        />
      </div>,
    );

    const btn = await screen.findByRole("button", { name: /Circle to ask/i });
    fireEvent.click(btn);
    expect(btn).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("mira-circle-overlay")).toBeInTheDocument();

    fireEvent.keyDown(btn, { key: "Enter" });
    expect(postSpy).not.toHaveBeenCalled();

    fireEvent.click(btn);
    expect(btn).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByTestId("mira-circle-overlay")).toBeNull();
  });

  it("asleep, onMonth of History is still called", async () => {
    const onMonth = vi.fn();
    renderWithMira(
      <HistoryChart
        points={[
          { month: "2025-10", value: 100000, valueText: "100000", invested: 90000, investedText: "90000", partial: false, missing: [] },
          { month: "2025-11", value: 110000, valueText: "110000", invested: 90000, investedText: "90000", partial: false, missing: [] },
        ]}
        onSelectMonth={onMonth}
        selectedMonth={null}
      />,
    );

    await screen.findByRole("button", { name: /Circle to ask/i });
    const svg = screen.getByRole("img", { name: "Portfolio value by month" });
    svg.getBoundingClientRect = () => ({ left: 0, top: 0, width: 640, height: 240, right: 640, bottom: 240, x: 0, y: 0, toJSON: () => {} });
    fireEvent.click(svg, { clientX: 596, clientY: 100 });
    expect(onMonth).toHaveBeenCalled();
  });

  it("a finger that moves 30 px within 500 ms does not wake it, but holding still for 500 ms does", async () => {
    vi.useFakeTimers();
    const series = buildThreeCloseLines().slice(0, 1);
    renderWithMira(
      <div data-testid="chart-box" style={{ position: "relative", width: 600, height: 300 }}>
        <CircleLayer
          chart="home_wealth"
          series={series}
          toX={i => 40 + i * 30}
          toY={v => v}
          width={600}
          height={300}
        />
      </div>,
    );

    await act(async () => {
      await Promise.resolve();
    });
    const box = screen.getByTestId("chart-box");

    fireEvent.pointerDown(box, { pointerType: "touch", clientX: 100, clientY: 100 });
    fireEvent.pointerMove(box, { pointerType: "touch", clientX: 100, clientY: 130 });
    act(() => {
      vi.advanceTimersByTime(600);
    });
    expect(screen.queryByTestId("mira-circle-overlay")).toBeNull();
    fireEvent.pointerUp(box, { pointerType: "touch" });

    fireEvent.pointerDown(box, { pointerType: "touch", clientX: 100, clientY: 100 });
    act(() => {
      vi.advanceTimersByTime(500);
    });
    expect(screen.getByTestId("mira-circle-overlay")).toBeInTheDocument();
  });

  it("a late first answer does not replace the second", async () => {
    const answers: ((t: Turn) => void)[] = [];
    vi.spyOn(miraApi, "postPoints").mockImplementation(() => new Promise<Turn>(r => { answers.push(r); }));
    function Probe() {
      const { openMira } = useMira();
      const ask = (to: string) => openMira({ points: { chart: "home_wealth", series: "alpha", member_id: null, from: "2026-01-01", to, period: "1M" }, dates: ["2026-01-01", "2026-01-02", "2026-01-03"] });
      return <><button type="button" onClick={() => ask("2026-01-02")}>One</button><button type="button" onClick={() => ask("2026-01-03")}>Two</button></>;
    }
    renderWithMira(<Probe />);
    fireEvent.click(await screen.findByRole("button", { name: "One" }));
    await waitFor(() => expect(answers).toHaveLength(1));
    fireEvent.click(screen.getByRole("button", { name: "Two" }));
    await waitFor(() => expect(answers).toHaveLength(2));
    await act(async () => { answers[1]({ ...SAMPLE_CIRCLE_TURN, id: "tc-2", question: "Second answer" }); });
    await act(async () => { answers[0]({ ...SAMPLE_CIRCLE_TURN, id: "tc-1", question: "Late first answer" }); });
    expect(screen.getByText("Second answer")).toBeInTheDocument();
    expect(screen.queryByText("Late first answer")).toBeNull();
  });

  it("sends the right body to /mira/points for a family and for one member, and an answer from another scope is gone", async () => {
    let resolveFirst!: (t: Turn) => void;
    let resolveSecond!: (t: Turn) => void;
    const postSpy = vi
      .spyOn(miraApi, "postPoints")
      .mockImplementationOnce(() => new Promise<Turn>(r => { resolveFirst = r; }))
      .mockImplementationOnce(() => new Promise<Turn>(r => { resolveSecond = r; }));

    function Probe() {
      const { openMira } = useMira();
      return (
        <button
          type="button"
          onClick={() =>
            openMira({
              points: {
                chart: "fund_growth",
                series: "fund",
                member_id: null,
                from: "2026-01-01",
                to: "2026-01-10",
                period: "3Y",
                scheme_id: "INF123",
              },
              dates: ["2026-01-01", "2026-01-10"],
            })
          }
        >
          Trigger Circle
        </button>
      );
    }

    const { unmount } = renderWithMira(<Probe />, { viewMode: "aggregate", memberId: null });
    fireEvent.click(await screen.findByRole("button", { name: "Trigger Circle" }));
    await waitFor(() => expect(postSpy).toHaveBeenCalled());
    expect(postSpy).toHaveBeenLastCalledWith(
      {
        chart: "fund_growth",
        series: "fund",
        member_id: null,
        from: "2026-01-01",
        to: "2026-01-10",
        period: "3Y",
        scheme_id: "INF123",
      },
      expect.any(AbortSignal),
    );
    expect(await screen.findByText("What happened here?")).toBeInTheDocument();
    unmount();

    renderWithMira(<Probe />, { viewMode: "member", memberId: "m2" });
    fireEvent.click(await screen.findByRole("button", { name: "Trigger Circle" }));
    expect(postSpy).toHaveBeenLastCalledWith(
      {
        chart: "fund_growth",
        series: "fund",
        member_id: "m2",
        from: "2026-01-01",
        to: "2026-01-10",
        period: "3Y",
        scheme_id: "INF123",
      },
      expect.any(AbortSignal),
    );

    await act(async () => {
      resolveSecond({ ...SAMPLE_CIRCLE_TURN, id: "tc-2", question: "Second answer" });
    });
    expect(await screen.findByText("Second answer")).toBeInTheDocument();

    await act(async () => {
      resolveFirst({ ...SAMPLE_CIRCLE_TURN, id: "tc-1", question: "Stale first answer" });
    });
    expect(screen.queryByText("Stale first answer")).toBeNull();
  });

  it("chart behaves as before when asleep", async () => {
    renderWithMira(
      <LineAreaChart
        series={[{ key: "value", name: "Portfolio", color: "var(--c1)", values: [100, 120, 110] }]}
        labels={i => `D${i}`}
        formatValue={v => `₹${v}`}
        ariaLabel="Test chart"
        width={400}
        height={240}
        overlay={g => (
          <CircleLayer
            chart="home_wealth"
            dates={["2026-01-01", "2026-01-02", "2026-01-03"]}
            {...g}
          />
        )}
      />,
    );

    await screen.findByRole("button", { name: /Circle to ask/i });
    expect(screen.queryByTestId("mira-circle-overlay")).toBeNull();
    expect(screen.getByTestId("chart-overlay")).toBeInTheDocument();
  });
});
