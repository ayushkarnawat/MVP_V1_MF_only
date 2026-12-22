import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { useState } from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { IntakeHistory } from "./IntakeHistory";
import { MonthTable } from "./MonthTable";
import { RemoveDialog } from "./RemoveDialog";
import { dueListAdmin, history } from "./panel/fixtures";

const cells = (row: HTMLElement) => within(row).getAllByRole("cell").map(cell => (cell.textContent ?? "").replace(/\s+/g, " ").trim());
const noop = () => undefined;

describe("MonthTable", () => {
  it("shows the headings and every house in the given order", () => {
    const { container } = render(<MonthTable due={dueListAdmin} selected={null} onSelect={noop} />);
    expect(screen.getAllByRole("columnheader").map(h => h.textContent)).toEqual(["Fund house", "What", "Files last month", "Newest", "Status"]);
    expect(screen.getAllByTestId("amc-table-row").map(cells)).toEqual([
      ["Edelweiss", "Holdings", "1", "Dec 2026", "Saved"],
      ["HSBC", "Holdings", "44", "Nov 2026", "Due"],
      ["Bandhan", "Holdings", "77", "Nov 2026", "Due"],
      ["Kotak", "Factsheet", "1", "Nov 2026", "Late"],
      ["SBI", "Holdings", "automatic", "Nov 2026", "Automatic run failed"],
      ["JM Financial", "Holdings", "17", "Nov 2026", "1 needs a look"],
      ["Mahindra Manulife", "Holdings", "1", "Dec 2026", "Saved"],
    ]);
    expect(container).toHaveTextContent("Automatic houses appear only when they are late or failed.");
  });

  it("opens a house from its first cell and marks the chosen one", () => {
    const onSelect = vi.fn();
    render(<MonthTable due={dueListAdmin} selected={dueListAdmin.items[1]} onSelect={onSelect} />);
    const rows = screen.getAllByTestId("amc-table-row");
    expect(rows.map(row => row.getAttribute("aria-selected"))).toEqual(["false", "true", "false", "false", "false", "false", "false"]);
    fireEvent.click(within(within(rows[2]).getAllByRole("cell")[0]).getByRole("button", { name: "Bandhan" }));
    expect(onSelect).toHaveBeenCalledExactlyOnceWith(dueListAdmin.items[2]);
  });
});

describe("IntakeHistory", () => {
  it("shows every route, count and result", () => {
    const { container } = render(<IntakeHistory rows={history} today="2027-02-08" onOpen={noop} onRemove={noop} />);
    expect(container).toHaveTextContent("Every file from every route, who sent it and what it saved.");
    expect(screen.getAllByRole("columnheader").map(h => h.textContent).filter(Boolean)).toEqual(["Time", "House", "Files", "Came through", "Result"]);
    expect(screen.getAllByTestId("amc-history-row").map(cells)).toEqual([
      ["10:44", "Edelweiss · holdings", "1 file", "Collector · Chrome", "Saved · 300 schemes", "Remove"],
      ["10:41", "Kotak · factsheet", "1 file", "Collector · Chrome", "Saved · 118 funds", "Remove"],
      ["10:36", "HSBC · holdings", "44 files", "Collector · Admin", "Saved · 228 schemes", "Remove"],
      ["10:12", "JM Financial · holdings", "15 of 17 files", "Collector · Chrome", "2 files waiting", "Open"],
      ["09:58", "ITI · holdings", "1 file", "Dropped", "Removed: wrong month", "Open"],
    ]);
  });

  it("adds the date when the time is not today's", () => {
    render(<IntakeHistory rows={history} today="2027-02-09" onOpen={noop} onRemove={noop} />);
    expect(cells(screen.getAllByTestId("amc-history-row")[0])[0]).toBe("8 Feb 10:44");
  });

  it("passes the row to the right action", () => {
    const onOpen = vi.fn();
    const onRemove = vi.fn();
    render(<IntakeHistory rows={history} today="2027-02-08" onOpen={onOpen} onRemove={onRemove} />);
    const rows = screen.getAllByTestId("amc-history-row");
    fireEvent.click(within(rows[0]).getByRole("button", { name: /^Remove/ }));
    fireEvent.click(within(rows[3]).getByRole("button", { name: /^Open/ }));
    expect(onRemove).toHaveBeenCalledExactlyOnceWith(history[0]);
    expect(onOpen).toHaveBeenCalledExactlyOnceWith(history[3]);
  });
});

describe("RemoveDialog", () => {
  it("says what happens, for holdings and for a factsheet", () => {
    const { unmount } = render(<RemoveDialog intake={history[0]} onConfirm={noop} onCancel={noop} />);
    const dialog = screen.getByRole("dialog", { name: "Remove this month?" });
    expect(dialog).toHaveTextContent("Edelweiss · holdings · 31 December 2026");
    expect(dialog).toHaveTextContent("Members see the November holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again.");
    unmount();
    render(<RemoveDialog intake={history[1]} onConfirm={noop} onCancel={noop} />);
    expect(screen.getByRole("dialog")).toHaveTextContent("Members see the November managers and ratios of these funds again after the next morning run. Benchmark names stay.");
  });

  it("needs a reason and sends one request on a double click", () => {
    const onConfirm = vi.fn();
    render(<RemoveDialog intake={history[0]} onConfirm={onConfirm} onCancel={noop} />);
    const remove = screen.getByTestId("amc-remove-confirm");
    const reason = screen.getByRole("textbox", { name: "Reason" });
    expect(remove).toBeDisabled();
    fireEvent.change(reason, { target: { value: "   " } });
    expect(remove).toBeDisabled();
    fireEvent.change(reason, { target: { value: "Wrong file picked" } });
    fireEvent.click(remove);
    fireEvent.click(remove);
    expect(onConfirm).toHaveBeenCalledExactlyOnceWith("Wrong file picked");
  });

  it("closes with Escape or Cancel and gives the focus back", async () => {
    function Page() {
      const [open, setOpen] = useState(false);
      return <><button onClick={() => setOpen(true)}>opener</button>
        {open && <RemoveDialog intake={history[0]} onConfirm={noop} onCancel={() => setOpen(false)} />}</>;
    }
    render(<Page />);
    for (const close of [() => fireEvent.keyDown(document.activeElement ?? document.body, { key: "Escape" }), () => fireEvent.click(screen.getByRole("button", { name: "Cancel" }))]) {
      screen.getByRole("button", { name: "opener" }).focus();
      fireEvent.click(screen.getByRole("button", { name: "opener" }));
      expect(screen.getByRole("dialog")).toContainElement(document.activeElement as HTMLElement);
      close();
      await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
      expect(screen.getByRole("button", { name: "opener" })).toHaveFocus();
    }
  });
});

it("no sample word is left in a component", () => {
  for (const name of ["MonthTable", "IntakeHistory", "RemoveDialog"]) {
    expect(readFileSync(resolve(`src/admin/features/pipelines/${name}.tsx`), "utf8"), name).not.toMatch(/HSBC|December 2026|\b300\b|Kotak|Edelweiss/);
  }
});
