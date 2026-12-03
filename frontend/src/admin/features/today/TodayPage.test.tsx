import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { TodayPage } from "./TodayPage";
import { todayCopy as copy } from "./todayCopy";
import { todayAttention, todayQuiet, todayProviderFailed, TODAY_NOW } from "./fixtures";
import { fetchToday } from "./todayApi";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function Location() { return <output aria-label="Current route">{useLocation().pathname}</output>; }
function show(data = todayAttention) {
  return render(<MemoryRouter initialEntries={["/admin"]}><Routes>
    <Route path="/admin" element={<TodayPage initialData={data} nowIso={TODAY_NOW} />} />
    <Route path="*" element={<Location />} />
  </Routes></MemoryRouter>);
}
it("shows every state 2 page string verbatim", () => {
  show();
  for (const text of [copy.title, copy.subtitle, copy.refresh, copy.needsAPerson, "4 open", copy.dataThisMonth, copy.recentRuns, copy.allRuns, ...copy.runHeaders]) {
    expect(screen.getByText(text, { exact: true })).toBeVisible();
  }
  const table = screen.getByTestId("mf-ad-today-runs");
  for (const text of ["nav-daily", "07:30", "4 m 12 s", "14,812 NAVs", "source-check-daily", "05:15", "38 s", "2 changed · email sent once", "portfolio-disclosures-daily", "06:00", "11 m", "3 new monthly files", "filings-book-value", "Sun 04:30", "2 s", "HTTP 301 → www.nseindia.in", "monthly-reminder-email", "Next: 10 Dec", "Due list: 318 accounts", "OK", "Attention", "Failed", "—"]) {
    expect(within(table).getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  }
});
it("shows the five tiles in order with their tones", () => {
  show();
  const tiles = screen.getAllByTestId("mf-ad-today-tile");
  expect(tiles).toHaveLength(5);
  const expected = [
    ["Jobs today", "11 of 12", "1 failed: filings-book-value", "neg"],
    ["Outside sources", "82 of 84", "2 changed since yesterday", "warn"],
    ["Factsheets, Nov", "46 of 56", "9 by-hand houses due · 1 late", "warn"],
    ["MF Central hits", "3,184", "of 12,500 this contract year (25%)", "neutral"],
    ["Emails sent, 24 h", "1,206", "0 bounced · 0 complaints", "pos"],
  ];
  expected.forEach(([label, value, note, tone], index) => {
    for (const text of [label, value, note]) expect(within(tiles[index]).getByText(text, { exact: true })).toBeVisible();
    expect(tiles[index]).toHaveAttribute("data-tone", tone);
  });
});
it.each([
  [0, "Failed job", "filings-book-value stopped: moved_to:www.nseindia.in", "Data pipelines →", "/admin/pipelines"],
  [1, "Source moved", "KFintech SOA request page answers 404 since 05:15", "Source checks →", "/admin/sources"],
  [2, "By hand", "9 fund houses' November factsheets are due (ICICI, Kotak, HDFC…)", "Due list →", "/admin/pipelines"],
  [3, "Review", "Tax rules 2026-27 v2 waits for the CA's approval", "Rules & settings →", "/admin/settings"],
])("Needs a person line %s has its module link", (index, kind, text, label, route) => {
  show();
  const lines = screen.getAllByTestId("mf-ad-today-need");
  expect(lines).toHaveLength(4);
  expect(within(lines[index]).getByText(kind, { exact: true })).toBeVisible();
  expect(lines[index]).toHaveTextContent(text);
  const link = within(lines[index]).getByTestId("mf-ad-today-need-link");
  expect(link).toHaveAccessibleName(label);
  fireEvent.click(link);
  expect(screen.getByLabelText("Current route")).toHaveTextContent(route);
});
it("shows all five data bars with the state 2 labels and values", () => {
  show();
  const bars = screen.getAllByTestId("mf-ad-today-bar");
  expect(bars).toHaveLength(5);
  [
    ["Factsheets (fund managers)", "46 / 56"], ["Portfolio disclosures", "51 / 56"],
    ["NAV, daily", "Today 07:40"], ["SEBI registers (weekly)", "Synced Sun 28 Nov"],
    ["Escalation directory", "212 rows · 9 to verify"],
  ].forEach(([label, value], index) => {
    expect(within(bars[index]).getByText(label, { exact: true })).toBeVisible();
    expect(within(bars[index]).getByText(value, { exact: true })).toBeVisible();
  });
});
it("quiet day shows 0 open and no chip colour", () => {
  show(todayQuiet);
  const count = screen.getByText("0 open", { exact: true });
  expect(["warn", "neg"]).not.toContain(count.closest("[data-tone]")?.getAttribute("data-tone"));
  expect(screen.queryAllByTestId("mf-ad-today-need")).toHaveLength(0);
  expect(screen.getByText(copy.NEW_noNeeds, { exact: true })).toBeVisible();
});
it("a failed provider shows Could not be read and the rest still renders", () => {
  show(todayProviderFailed);
  expect(screen.getAllByText(copy.NEW_couldNotRead, { exact: true }).length).toBeGreaterThan(0);
  expect(screen.getByText("Jobs today", { exact: true })).toBeVisible();
  expect(screen.getByTestId("mf-ad-today-runs")).toBeVisible();
});
it("Refresh loads the next Today response", async () => {
  vi.stubGlobal("fetch", async (path: string) => {
    if (path !== "/admin/api/today") throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify(todayQuiet));
  });
  show();
  fireEvent.click(screen.getByTestId("mf-ad-today-refresh"));
  expect(await screen.findByText("0 open", { exact: true })).toBeVisible();
});
it("fetchToday reads the admin Today endpoint", async () => {
  vi.stubGlobal("fetch", async (path: string) => {
    if (path !== "/admin/api/today") throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify(todayAttention));
  });
  await expect(fetchToday()).resolves.toEqual(todayAttention);
});
