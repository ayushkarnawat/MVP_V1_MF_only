import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DropZone } from "./DropZone";
import { HousePanel } from "./HousePanel";
import { PipelinesView } from "./PipelinesView";
import { dueListAdmin, intakeCollecting, intakeNeedsLook, intakeProblems, intakeReady } from "./panel/fixtures";
import type { DueItem } from "./panel/types";
import type { PanelActions, PanelState } from "./panel/usePanelState";

const noop = () => undefined;
const text = (element: HTMLElement) => (element.textContent ?? "").replace(/\s+/g, " ").trim();
const house = (name: string) => dueListAdmin.items.find(row => row.short_name === name) as DueItem;
const hsbc = house("HSBC");
const file = (name: string) => new File(["x"], name);

function fakeActions() {
  return {
    addNote: vi.fn(), openHouse: vi.fn(async () => undefined), notOutYet: vi.fn(), start: vi.fn(async () => undefined), stop: vi.fn(),
    checkNow: vi.fn(async () => undefined), saveNow: vi.fn(async () => undefined), cancel: vi.fn(async () => undefined), markClosed: vi.fn(),
    retry: vi.fn(async () => undefined), sendWaiting: vi.fn(async () => undefined), clearFolder: vi.fn(async () => 0),
    chooseFolder: vi.fn(async () => undefined), back: vi.fn(), dropFiles: vi.fn(async () => undefined),
  } satisfies PanelActions;
}
const base: PanelState = { due: dueListAdmin, intake: null, screen: "collect", uploads: [], notes: [], savedThisSession: [], offline: false,
  keyInvalid: false, closed: [], collecting: false, folderState: "ready", folderFiles: 0, busyElsewhere: false, error: false, failures: 0 };

function panel(state: Partial<PanelState> = {}, props: Partial<Parameters<typeof HousePanel>[0]> = {}) {
  const actions = fakeActions();
  const calls = { onWay: vi.fn(), onNext: vi.fn(), onOpenPage: vi.fn(), onHistory: vi.fn(), onClose: vi.fn() };
  const view = render(<HousePanel item={hsbc} period="2026-12-31" state={{ ...base, ...state }} actions={actions} way="collect"
    canCollect next={null} {...calls} {...props} />);
  return { actions, ...calls, ...view, aside: screen.getByTestId("amc-house-panel") };
}
function page(props: Partial<Parameters<typeof PipelinesView>[0]> = {}) {
  const calls = { onTab: vi.fn(), onMonth: vi.fn(), onSelect: vi.fn() };
  const view = render(<PipelinesView tab="month" month="2026-12-31" months={["2026-12-31", "2026-11-30"]} due={dueListAdmin} selected={null}
    panel={null} {...calls} {...props} />);
  return { ...calls, ...view, root: screen.getByTestId("amc-page") };
}

describe("U5b page", () => {
  it("shows the heading, the counts and the table", () => {
    const { root, onSelect } = page();
    expect(within(root).getByRole("heading", { name: "Data pipelines" })).toBeInTheDocument();
    expect(text(root)).toContain("9 of 21 done for December 2026. Click a house to load its files.");
    fireEvent.click(screen.getByRole("button", { name: "Bandhan" }));
    expect(onSelect).toHaveBeenCalledWith(house("Bandhan"));
  });

  it("has three tabs and a real month choice", () => {
    const { onTab, onMonth } = page();
    expect(screen.getAllByRole("tab").map(text)).toEqual(["This month", "History", "Collector"]);
    fireEvent.click(screen.getByRole("tab", { name: "History" }));
    expect(onTab).toHaveBeenCalledWith("history");
    const month = screen.getByRole("combobox", { name: "Month" });
    expect(month).toBe(screen.getByTestId("amc-month"));
    expect(within(month).getAllByRole("option").map(text)).toEqual(["December 2026 files", "November 2026 files"]);
    fireEvent.change(month, { target: { value: "2026-11-30" } });
    expect(onMonth).toHaveBeenCalledWith("2026-11-30");
  });

  it("shows no table and no count while the list loads", () => {
    const { root } = page({ due: null, month: null });
    expect(within(root).getByRole("heading", { name: "Data pipelines" })).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
    expect(text(root)).not.toMatch(/done for|NaN|null|Invalid/);
  });

  it("shows the panel on the first tab only, and History under its heading", () => {
    const { rerender } = page({ panel: <p>panel here</p> });
    expect(screen.getByText("panel here")).toBeInTheDocument();
    const props = { onTab: noop, onMonth: noop, onSelect: noop, month: "2026-12-31", months: ["2026-12-31"], due: dueListAdmin, selected: null, panel: <p>panel here</p> };
    rerender(<PipelinesView {...props} tab="history"><p>rows</p></PipelinesView>);
    expect(screen.queryByText("panel here")).toBeNull();
    expect(screen.getByRole("heading", { name: "History" })).toBeInTheDocument();
    expect(screen.getByText("rows")).toBeInTheDocument();
    rerender(<PipelinesView {...props} tab="collector"><h1>Collector</h1></PipelinesView>);
    expect(screen.getAllByRole("heading")).toHaveLength(1);
  });
});

describe("U5b panel", () => {
  it("names the house, the month and last month's files", () => {
    const { aside } = panel();
    expect(aside.tagName).toBe("ASIDE");
    expect(aside).toHaveAccessibleName("Load files");
    expect(text(aside)).toContain("HSBC · holdings");
    expect(text(aside)).toContain("December 2026 · 44 files last month");
  });

  it("writes one file, and no count for an automatic house", () => {
    const { aside, unmount } = panel({}, { item: house("Kotak") });
    expect(text(aside)).toContain("Kotak · factsheet");
    expect(text(aside)).toContain("December 2026 · 1 file last month");
    unmount();
    expect(text(panel({}, { item: { ...house("SBI"), last_month_files: [] } }).aside)).not.toContain("last month");
  });

  it("closes with Escape as soon as it is open", () => {
    const { aside, onClose } = panel();
    expect(aside).toHaveFocus();
    fireEvent.keyDown(aside, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("starts collecting, and switches the way", () => {
    const { actions, onWay } = panel();
    fireEvent.click(screen.getByTestId("amc-collect-start"));
    expect(actions.start).toHaveBeenCalledWith(hsbc);
    fireEvent.click(screen.getByTestId("amc-way-drop"));
    expect(onWay).toHaveBeenCalledWith("drop");
    expect(text(screen.getByTestId("amc-way-collect"))).toContain("chosen");
    expect(text(screen.getByTestId("amc-way-drop"))).not.toContain("chosen");
  });

  it("shows the running collection, and its buttons work", () => {
    const { actions, onOpenPage } = panel({ intake: intakeCollecting, collecting: true });
    expect(screen.getByTestId("amc-collect-count")).toHaveTextContent("Collecting · 30 of 44 files");
    fireEvent.click(screen.getByRole("button", { name: "Open HSBC's page" }));
    fireEvent.click(screen.getByTestId("amc-collect-check"));
    fireEvent.click(screen.getByTestId("amc-collect-stop"));
    expect(onOpenPage).toHaveBeenCalledTimes(1);
    expect(actions.checkNow).toHaveBeenCalledTimes(1);
    expect(actions.stop).toHaveBeenCalledTimes(1);
  });

  it("keeps the files of a stopped collection in sight", () => {
    const { actions } = panel({ intake: intakeCollecting });
    expect(screen.getByTestId("amc-collect-start")).toBeEnabled();
    expect(screen.getAllByTestId("amc-file-row")).toHaveLength(5);
    fireEvent.click(screen.getByRole("button", { name: "Check what I have" }));
    expect(actions.checkNow).toHaveBeenCalledTimes(1);
  });

  it("cannot collect in a browser that reads no folders", () => {
    panel({ folderState: null }, { canCollect: false, way: "drop" });
    expect(screen.getByTestId("amc-way-collect")).toBeDisabled();
  });

  it.each([
    [{ offline: true }, "Our server cannot be reached. Your files stay in the folder.", "sendWaiting"],
    [{ folderState: "none" }, "Choose the folder Downloads/Unifolio.", "chooseFolder"],
    [{ folderState: "ask" }, "Chrome needs your permission for the folder again.", "chooseFolder"],
    [{ intake: { ...intakeCollecting, error: "check_stopped" } }, "The check stopped.", "checkNow"],
  ] as [Partial<PanelState>, string, "sendWaiting" | "chooseFolder" | "checkNow"][])("notice %#: says it and offers the way out", (state, words, action) => {
    const { actions } = panel(state);
    expect(screen.getByTestId("amc-notice")).toHaveTextContent(words);
    fireEvent.click(screen.getByTestId("amc-notice-action"));
    expect(actions[action]).toHaveBeenCalledTimes(1);
  });

  it("says that it checks, waits, or that another tab collects", () => {
    const first = panel({ intake: { ...intakeCollecting, status: "checking" } });
    expect(text(first.aside)).toContain(`Checking ${intakeCollecting.files.length} files…`);
    first.unmount();
    const second = panel({ intake: { ...intakeCollecting, status: "checking", waiting: true } });
    expect(text(second.aside)).toContain("Waiting for another check to finish.");
    expect(text(second.aside)).not.toContain("Checking");
    second.unmount();
    expect(text(panel({ busyElsewhere: true }).aside)).toContain("Another tab is collecting already.");
  });

  it("asks for no folder when files are dropped", () => {
    panel({ folderState: "none" }, { way: "drop" });
    expect(screen.queryByTestId("amc-notice")).toBeNull();
  });

  it("shows the check as adm-3, without the two ways, and every sheet and back", () => {
    const { actions, aside } = panel({ screen: "check", intake: intakeNeedsLook });
    expect(screen.queryByTestId("amc-way-collect")).toBeNull();
    expect(text(aside).match(/HSBC · holdings/g)).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "Save the others" }));
    expect(actions.saveNow).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "See every sheet" }));
    expect(screen.queryByRole("button", { name: "Save the others" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(actions.cancel).toHaveBeenCalledTimes(1);
  });

  it("shows the problems and the saved screen", () => {
    const first = panel({ screen: "problems", intake: intakeProblems }, { item: house("JM Financial") });
    fireEvent.click(screen.getByRole("button", { name: /^Open page again$/ }));
    expect(first.onOpenPage).toHaveBeenCalledTimes(1);
    first.unmount();
    const saved = { ...intakeReady, status: "saved" as const, saved_count: 60, saved_at: "2027-02-08T05:00:00Z" };
    const { onNext, onHistory } = panel({ screen: "saved", intake: saved, savedThisSession: [saved] }, { next: house("Bandhan") });
    fireEvent.click(screen.getByRole("button", { name: /Bandhan/ }));
    expect(onNext).toHaveBeenCalledWith(house("Bandhan"));
    fireEvent.click(screen.getByRole("button", { name: "Open History" }));
    expect(onHistory).toHaveBeenCalledTimes(1);
  });
});

describe("U5b drop files", () => {
  it("shows the three steps of the drawing", () => {
    const { aside, onOpenPage } = panel({}, { way: "drop" });
    const words = text(aside);
    for (const part of ["1 · GET THE FILES", "Choose the monthly portfolios for 31 December, one per fund.", "2 · DROP THEM HERE", "Drop files or a ZIP",
      "xlsx, xls, zip or pdf · up to 60 MB each · or choose files", "3 · CHECK", "Starts when the files are in. Nothing is saved before you press Save."])
      expect(words).toContain(part);
    fireEvent.click(screen.getByTestId("amc-open-page"));
    expect(onOpenPage).toHaveBeenCalledTimes(1);
  });

  it("keeps a hint that starts with a quotation mark as it is", () => {
    expect(text(panel({}, { way: "drop", item: house("Edelweiss") }).aside)).toContain('Choose "Monthly Portfolio - December 2026 (all schemes, xlsx)".');
  });

  it("sends dropped files and then offers the check", () => {
    const { actions, unmount } = panel({}, { way: "drop" });
    const files = [file("a.xlsx"), file("b.zip")];
    fireEvent.drop(screen.getByTestId("amc-drop"), { dataTransfer: { files, types: ["Files"] } });
    expect(actions.dropFiles).toHaveBeenCalledWith(files);
    unmount();
    const second = panel({ intake: intakeCollecting }, { way: "drop" });
    expect(screen.getAllByTestId("amc-file-row")).toHaveLength(5);
    fireEvent.click(screen.getByTestId("amc-drop-check"));
    expect(second.actions.checkNow).toHaveBeenCalledTimes(1);
  });

  it("holds the check back while a file is on its way or a check runs", () => {
    const first = panel({ intake: intakeCollecting, uploads: [{ name: "x.xlsx", label: "X", pct: 5 }] }, { way: "drop" });
    expect(screen.getByTestId("amc-drop-check")).toBeDisabled();
    first.unmount();
    panel({ intake: { ...intakeCollecting, status: "checking" } }, { way: "drop" });
    expect(screen.getByTestId("amc-drop-check")).toBeDisabled();
  });

  it("names a file that was not sent, and tries again", () => {
    const { actions, aside } = panel({ notes: [{ kind: "too_large", name: "huge.zip" }, { kind: "send_failed", name: "lost.xlsx" }] }, { way: "drop" });
    expect(text(aside)).toContain("huge.zip");
    expect(text(aside)).toContain("lost.xlsx");
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(actions.retry).toHaveBeenCalledExactlyOnceWith("lost.xlsx");
  });

  it("chooses files with a real button and takes the same file twice", () => {
    const onFiles = vi.fn();
    render(<DropZone onFiles={onFiles} />);
    const input = screen.getByTestId("amc-drop-input") as HTMLInputElement;
    const click = vi.spyOn(input, "click").mockImplementation(noop);
    fireEvent.click(screen.getByRole("button", { name: "choose files" }));
    expect(click).toHaveBeenCalledTimes(1);
    expect(input.multiple).toBe(true);
    const chosen = [file("a.pdf")];
    fireEvent.change(input, { target: { files: chosen } });
    expect(onFiles).toHaveBeenCalledWith(chosen);
    expect(input.value).toBe("");
  });

  it("ignores an empty drop and a disabled box", () => {
    const onFiles = vi.fn();
    const { rerender } = render(<DropZone onFiles={onFiles} />);
    fireEvent.drop(screen.getByTestId("amc-drop"), { dataTransfer: { files: [], types: ["text/plain"] } });
    rerender(<DropZone onFiles={onFiles} disabled />);
    fireEvent.drop(screen.getByTestId("amc-drop"), { dataTransfer: { files: [file("a.xlsx")], types: ["Files"] } });
    expect(onFiles).not.toHaveBeenCalled();
  });
});
