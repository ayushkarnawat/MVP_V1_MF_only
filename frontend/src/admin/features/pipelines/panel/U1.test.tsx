import { readdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { dueList, dueListEmpty } from "./fixtures";
import { HouseList } from "./HouseList";
import { PanelButton } from "./PanelButton";
import { PanelShell } from "./PanelShell";
import { ResultLine } from "./ResultLine";
import type { DueItem, DueList } from "./types";

const noop = () => undefined;
const list = (due: DueList, on: Partial<Record<"onOpen" | "onOpenPage" | "onNotOutYet", (item: DueItem) => void>> = {}) =>
  render(<HouseList due={due} onOpen={on.onOpen ?? noop} onOpenPage={on.onOpenPage ?? noop} onNotOutYet={on.onNotOutYet ?? noop} />);
const withFirst = (change: Partial<DueItem>): DueList => ({ ...dueList, items: [{ ...dueList.items[0], ...change }, ...dueList.items.slice(1)] });
const text = (element: HTMLElement) => (element.textContent ?? "").replace(/\s+/g, " ").trim();

describe("U1 panel frame", () => {
  it("shows the title and the badge", () => {
    render(<PanelShell title="Unifolio Collector" badge="Staging"><p>inside</p></PanelShell>);
    const panel = screen.getByTestId("amc-panel");
    expect(panel).toHaveTextContent("Unifolio Collector");
    expect(panel).toHaveTextContent("Staging");
    expect(panel).toHaveTextContent("inside");
  });

  it("buttons are real buttons and respect disabled", async () => {
    const press = vi.fn();
    render(<><PanelButton primary onClick={press}>One</PanelButton><PanelButton onClick={press} disabled>Two</PanelButton></>);
    await userEvent.click(screen.getByRole("button", { name: "One" }));
    await userEvent.click(screen.getByRole("button", { name: "Two" }));
    expect(press).toHaveBeenCalledTimes(1);
  });

  it("a result line shows its title and note", () => {
    render(<ResultLine tone="ok" title="Schemes matched" note="12 · last month 12" />);
    expect(screen.getByText("Schemes matched")).toBeInTheDocument();
    expect(screen.getByText("12 · last month 12")).toBeInTheDocument();
  });
});

describe("U1 month list", () => {
  it("shows the month, the counts and the progress", () => {
    const { container } = list(dueList);
    expect(text(container)).toContain("December 2026 files · houses our users hold come first");
    expect(text(container)).toContain("9 of 21 done · 1 needs a look · 11 to do");
    const bar = screen.getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "43");
    expect(bar).toHaveAttribute("data-testid", "amc-panel-progress");
  });

  it("leaves out a zero part and uses the plural", () => {
    const { container, unmount } = list({ ...dueList, needs_look: 0, to_do: 12 });
    expect(text(container)).toContain("9 of 21 done · 12 to do");
    unmount();
    expect(text(list({ ...dueList, needs_look: 2, to_do: 10 }).container)).toContain("2 need a look");
  });

  it("puts the first open house in the Now card", async () => {
    const onOpenPage = vi.fn();
    const onNotOutYet = vi.fn();
    list(dueList, { onOpenPage, onNotOutYet });
    const card = screen.getByTestId("amc-next");
    for (const part of ["Edelweiss · holdings", "Now", "1 file last month · saved 21 Dec", "What to pick",
      '"Monthly Portfolio - December 2026 (all schemes, xlsx)". Not the fortnightly debt file.']) expect(text(card)).toContain(part);
    await userEvent.click(within(card).getByRole("button", { name: "Open page" }));
    await userEvent.click(within(card).getByRole("button", { name: "Not out yet" }));
    expect(onOpenPage).toHaveBeenCalledExactlyOnceWith(dueList.items[0]);
    expect(onNotOutYet).toHaveBeenCalledExactlyOnceWith(dueList.items[0]);
  });

  it("leaves out what is not known in the Now card", () => {
    list(withFirst({ last_month_files: [], saved_at: null, hint: { pick: "Pick this.", avoid: null } }));
    const card = text(screen.getByTestId("amc-next"));
    expect(card).not.toContain("last month");
    expect(card).not.toContain("saved");
    expect(card).toContain("Pick this.");
    expect(card).not.toContain("null");
  });

  it("lists the other houses in the server's order, with their words", () => {
    list(dueList);
    expect(screen.getAllByTestId("amc-house-row").map(text)).toEqual([
      "HSBCHoldings · 44 files last monthto do",
      "BandhanHoldings · 77 files last monthto do",
      "KotakFactsheet · 1 fileto do",
      "SBIHoldings · automatic run failedfailed",
      "Mahindra ManulifeHoldings · 1 filesaved",
      "JM FinancialHoldings · 17 files1 needs a look",
    ]);
  });

  it("says late, and opens a house by keyboard", async () => {
    const onOpen = vi.fn();
    const items = dueList.items.map((item, i) => (i === 1 ? { ...item, status: "late" as const } : item));
    list({ ...dueList, items }, { onOpen });
    const row = screen.getAllByTestId("amc-house-row")[0];
    expect(text(row)).toContain("late");
    within(row).queryByRole("button")?.focus();
    if (document.activeElement === document.body) row.focus();
    await userEvent.keyboard("{Enter}");
    expect(onOpen).toHaveBeenCalledExactlyOnceWith(items[1]);
  });

  it("says when nothing is left", () => {
    const { container } = list(dueListEmpty);
    expect(text(container)).toContain("Everything is in for December 2026.");
    expect(screen.queryByTestId("amc-next")).toBeNull();
  });
});

it("no sample word is left in a component", () => {
  const folder = resolve("src/admin/features/pipelines/panel");
  const files = readdirSync(folder).filter(name => name.endsWith(".tsx") && !name.endsWith(".test.tsx"));
  expect(files.length).toBeGreaterThan(0);
  for (const name of files) expect(readFileSync(resolve(folder, name), "utf8"), name).not.toMatch(/HSBC|December 2026|\b300\b|Kotak|Edelweiss/);
});
