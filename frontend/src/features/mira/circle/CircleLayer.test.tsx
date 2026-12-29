import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { LineAreaChart } from "@/components/ui/charts/line-area-chart";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import * as miraApi from "../miraApi";
import { MiraProvider } from "../MiraProvider";
import type { MiraStatus } from "../types";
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
  questions_left: 60,
  popup: false,
  name: "Rohan",
};

function makeCircle(cx: number, cy: number, rx = 38, ry = 22): [number, number][] {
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
      points: dates.map((at, i) => ({ x: 40 + i * 30, y: 80 + Math.sin(i * 0.4) * 8, at })),
    },
    {
      key: "beacon",
      points: dates.map((at, i) => ({ x: 40 + i * 30, y: 145 + Math.cos(i * 0.4) * 8, at })),
    },
    {
      key: "foxtrot",
      points: dates.map((at, i) => ({ x: 40 + i * 30, y: 210 + Math.sin(i * 0.3) * 8, at })),
    },
  ];
}

function renderWithMira(ui: React.ReactElement, enabled = true) {
  vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...ENABLED_STATUS, enabled });
  vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
  return render(
    <MemoryRouter>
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
        <MiraProvider>{ui}</MiraProvider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
}

describe("Packet F6: CircleLayer and pickRange", () => {
  it("picks the right line among three close ones across 30 sample circles", () => {
    const three = buildThreeCloseLines();
    for (let sIdx = 0; sIdx < 3; sIdx++) {
      const target = three[sIdx];
      for (let sample = 0; sample < 10; sample++) {
        const centerIdx = 2 + sample;
        const pt = target.points[centerIdx];
        const circle = makeCircle(pt.x + 15, pt.y, 48, 22);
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
    expect(screen.getByText(/outside the lines/i)).toBeInTheDocument();
  });

  it("keyboard gives the same range", async () => {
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
