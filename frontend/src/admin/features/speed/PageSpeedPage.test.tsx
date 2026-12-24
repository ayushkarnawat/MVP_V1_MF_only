import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import type { AdminMe } from "../../lib/adminTypes";
import { AdminSidebar } from "../../shell/AdminSidebar";
import { pageSpeedEmptyFixture, pageSpeedFixture } from "./fixtures";
import { PageSpeedPage } from "./PageSpeedPage";
import { formatSpeedMs, type PageSpeedData } from "./speedApi";
import { speedCopy as copy } from "./speedCopy";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("shows the approved picture's values from the fixture", () => {
  render(<PageSpeedPage initialData={pageSpeedFixture} />);

  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible();
  expect(screen.getByText(copy.subtitle)).toBeVisible();
  expect(screen.getByRole("tab", { name: "This week" })).toHaveAttribute("aria-selected", "true");

  const tiles = screen.getAllByTestId("mf-ad-speed-tile");
  expect(tiles).toHaveLength(3);

  expect(tiles[0]).toHaveAttribute("data-tone", "warn");
  expect(tiles[0]).toHaveTextContent("Slow parts");
  expect(tiles[0]).toHaveTextContent("6 of 74");
  expect(tiles[0]).toHaveTextContent("21 to 27 Dec 2026");

  expect(tiles[1]).toHaveAttribute("data-tone", "neg");
  expect(tiles[1]).toHaveTextContent("Slowest part");
  expect(tiles[1]).toHaveTextContent("Full report");
  expect(tiles[1]).toHaveTextContent("1 min 52 s on average");

  expect(tiles[2]).toHaveAttribute("data-tone", "neutral");
  expect(tiles[2]).toHaveTextContent("Slow requests");
  expect(tiles[2]).toHaveTextContent("25 of 9,412");
  expect(tiles[2]).toHaveTextContent("0.3% of all requests");

  const rows = screen.getAllByRole("row");
  expect(rows).toHaveLength(8);
  expect(rows[1]).toHaveTextContent("PDF reports");
  expect(rows[1]).toHaveTextContent("Full report");
  expect(rows[1]).toHaveTextContent("1 min 52 s");
  expect(rows[1]).toHaveTextContent("3 min 31 s");
  expect(rows[1]).toHaveTextContent("6 of 9");
  expect(rows[1]).toHaveTextContent("1 min 48 s");

  expect(rows[3]).toHaveTextContent("After an import");
  expect(rows[3]).toHaveTextContent("Analytics rebuild");
  expect(rows[3]).toHaveTextContent("11.8 s");
  expect(rows[3]).toHaveTextContent("26.4 s");
  expect(rows[3]).toHaveTextContent("0 of 12");
  expect(rows[3]).toHaveTextContent("12.1 s");

  expect(screen.getByText(copy.legend)).toBeVisible();
});

it.each([
  [900, "0.9 s"],
  [14200, "14.2 s"],
  [59960, "1 min"],
  [60000, "1 min"],
  [112000, "1 min 52 s"],
  [211000, "3 min 31 s"],
])("time %d is %s", (ms, expected) => {
  expect(formatSpeedMs(ms)).toBe(expected);
});

it("asks again for Last week and Last 4 weeks, and ignores a late reply for the earlier choice", async () => {
  let resolveLast!: (response: Response) => void;
  const lastReply = new Promise<Response>((resolve) => {
    resolveLast = resolve;
  });

  const last4Data: PageSpeedData = {
    ...pageSpeedFixture,
    week: "4",
    from: "2026-11-30",
    to: "2026-12-27",
    slow_parts: 2,
    total_parts: 74,
    slowest: { part: "Compare", average_ms: 700 },
  };
  const lateLastData: PageSpeedData = {
    ...pageSpeedFixture,
    week: "last",
    slow_parts: 99,
    total_parts: 100,
  };

  const fetchMock = vi.fn((input: string | URL | Request) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url === "/admin/api/page-speed?week=this") {
      return Promise.resolve(new Response(JSON.stringify(pageSpeedFixture)));
    }
    if (url === "/admin/api/page-speed?week=last") {
      return lastReply;
    }
    if (url === "/admin/api/page-speed?week=4") {
      return Promise.resolve(new Response(JSON.stringify(last4Data)));
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  render(<PageSpeedPage />);
  await screen.findByText("6 of 74");

  fireEvent.click(screen.getByRole("tab", { name: "Last week" }));
  fireEvent.click(screen.getByRole("tab", { name: "Last 4 weeks" }));

  await screen.findByText("2 of 74");
  expect(screen.getByText("30 Nov to 27 Dec 2026")).toBeVisible();

  resolveLast(new Response(JSON.stringify(lateLastData)));
  await waitFor(() => {
    expect(screen.queryByText("99 of 100")).not.toBeInTheDocument();
  });
  expect(screen.getByText("2 of 74")).toBeVisible();
  expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
    "/admin/api/page-speed?week=this",
    "/admin/api/page-speed?week=last",
    "/admin/api/page-speed?week=4",
  ]);
});

it("an empty week shows the sentence and no tiles", () => {
  render(<PageSpeedPage initialData={pageSpeedEmptyFixture} />);

  expect(screen.queryAllByTestId("mf-ad-speed-tile")).toHaveLength(0);
  expect(screen.getByText(copy.empty)).toBeVisible();
});

it("a failed load shows the same Banner as the System page", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "Speed stats unavailable" }), { status: 500 }));

  render(<PageSpeedPage />);

  const banner = await screen.findByRole("alert");
  expect(banner).toHaveClass("ufa-ban", "ufa-ban-n");
  expect(banner).toHaveTextContent("Admin request failed (500)");
});

it("a week that cannot be loaded never shows the numbers of the week before it", async () => {
  vi.stubGlobal("fetch", async (input: string) =>
    input.endsWith("week=this")
      ? new Response(JSON.stringify(pageSpeedFixture))
      : new Response(JSON.stringify({ detail: "Speed stats unavailable" }), { status: 500 }));

  render(<PageSpeedPage />);
  await screen.findByText("6 of 74");
  fireEvent.click(screen.getByRole("tab", { name: "Last week" }));

  await screen.findByRole("alert");
  expect(screen.queryByText("6 of 74")).not.toBeInTheDocument();
  expect(screen.queryAllByRole("row")).toHaveLength(0);
});

it("the red colour is only on rows with slow parts", () => {
  render(<PageSpeedPage initialData={pageSpeedFixture} />);

  const rows = screen.getAllByRole("row").slice(1);
  expect(rows).toHaveLength(7);

  // Row 0 (Full report, slow = 6) has red on Slowest cell
  const slowSpan = within(rows[0]).getByText("3 min 31 s");
  expect(slowSpan).toHaveStyle({ color: "var(--neg-text)", fontWeight: 600 });

  // Row 2 (Analytics rebuild, slow = 0) has weight 600 without red colour
  const okSpan = within(rows[2]).getByText("26.4 s");
  expect(okSpan).toHaveStyle({ fontWeight: 600 });
  expect(okSpan.style.color).toBe("");
});

it("the menu entry is above System and hidden without system.view", () => {
  const baseMe: AdminMe = {
    id: "staff-1",
    name: "Alpha",
    email: "alpha@example.test",
    role: "support",
    permissions: ["today.view", "system.view"],
    environment: "staging",
    idle_seconds_left: 1440,
    session_seconds_left: 28000,
    features: { mfcentral: false },
  };

  const { rerender } = render(
    <MemoryRouter initialEntries={["/admin/speed"]}>
      <AdminSidebar me={baseMe} onSignOut={() => {}} />
    </MemoryRouter>,
  );

  const items = screen.getAllByTestId("mf-ad-nav-item").map((el) => el.getAttribute("data-module"));
  const speedIndex = items.indexOf("speed");
  const systemIndex = items.indexOf("system");
  expect(speedIndex).toBeGreaterThanOrEqual(0);
  expect(systemIndex).toBe(speedIndex + 1);

  rerender(
    <MemoryRouter initialEntries={["/admin"]}>
      <AdminSidebar me={{ ...baseMe, permissions: ["today.view"] }} onSignOut={() => {}} />
    </MemoryRouter>,
  );

  const hiddenItems = screen.getAllByTestId("mf-ad-nav-item").map((el) => el.getAttribute("data-module"));
  expect(hiddenItems).not.toContain("speed");
  expect(hiddenItems).not.toContain("system");
});
