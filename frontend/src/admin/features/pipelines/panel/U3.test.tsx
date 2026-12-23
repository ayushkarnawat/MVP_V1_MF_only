import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CheckResultView } from "./CheckResultView";
import { dueList, history, intakeNeedsLook, intakeReady } from "./fixtures";
import { SavedView } from "./SavedView";
import { SheetsTable } from "./SheetsTable";
import type { CheckResult, Intake } from "./types";

const noop = () => undefined;
const text = (element: HTMLElement) => (element.textContent ?? "").replace(/\s+/g, " ").trim();
const check = (intake: Intake, on: { onSave?: () => void; onCancel?: () => void; onSeeSheets?: () => void; autoSaveOn?: boolean } = {}) =>
  render(<CheckResultView intake={intake} autoSaveOn={on.autoSaveOn ?? false} allowedHosts={["edelweissmf.com"]} onSave={on.onSave ?? noop} onCancel={on.onCancel ?? noop} onSeeSheets={on.onSeeSheets ?? noop} />);
const lines = () => screen.getAllByTestId("amc-check-line").map(text);
const withResult = (intake: Intake, change: Partial<CheckResult>, rest: Partial<Intake> = {}): Intake =>
  ({ ...intake, ...rest, result: { ...(intake.result as CheckResult), ...change } });

describe("U3 check result", () => {
  it("one file from the side panel shows the six lines of the drawing", () => {
    const { container } = check(intakeReady);
    expect(text(container)).toContain("Edelweiss · holdings");
    expect(text(container)).toContain("Monthly_Portfolio_December_2026.xlsx · 1.8 MB");
    expect(lines()).toEqual([
      "Downloaded from Edelweiss's own siteAddress matches the list for this house",
      "Read from Downloads/UnifolioThe file you saved. No second request to the site.",
      "Received by our serverFirst time seen",
      "Date inside the file31 December 2026, the month we need",
      "Schemes matched300 · last month 300",
      "Weights add upAll schemes total 90 to 101%",
    ]);
    expect(text(container)).toContain("All green");
    expect(text(container)).toContain("In the first month you press Save. After that a house like this saves by itself.");
    expect(screen.getByTestId("amc-save")).toHaveTextContent("Save 300 schemes");
  });

  it("many files in the Admin page show the four lines of the drawing", () => {
    const { container } = check(intakeNeedsLook);
    expect(text(container)).toContain("44 files · checked just now");
    expect(lines()).toEqual([
      "Date inside the files31 December 2026 in all 44",
      "Schemes matched228 · last month 228",
      "Weights do not add upHSBC Global Fund of Funds totals 88.4%; the file says 100.0%",
      "Sheets that did not matchNone",
    ]);
    expect(text(container)).toContain("One fund needs a look");
    expect(text(container)).toContain("It keeps last month's holdings if you save the others.");
    expect(screen.getByTestId("amc-save")).toHaveTextContent("Save the others");
  });

  it("dropped files show no site line and no folder line", () => {
    check({ ...intakeReady, source: "admin_drop" });
    expect(lines().join(" ")).not.toMatch(/own site|Downloads\/Unifolio/);
  });

  it("two failures use the plural and a missing file total is left out", () => {
    const failure = (intakeNeedsLook.result as CheckResult).weight_failures[0];
    const { container } = check(withResult(intakeNeedsLook, { weight_failures: [failure, { ...failure, scheme: "Other Fund", our_total: "70.0", file_total: null }] }));
    expect(text(container)).toContain("2 funds need a look");
    expect(text(container)).toContain("They keep last month's holdings if you save the others.");
    expect(text(container)).toContain("Other Fund totals 70.0%");
    expect(text(container)).not.toContain("null");
  });

  it("says own site only when every file came from a page of the house", () => {
    const [first] = intakeReady.files;
    for (const page_url of [null, "https://edelweissmf.com.example.test/x", "https://other.example/x"]) {
      cleanup();
      check({ ...intakeReady, files: [first, { ...first, name: "dropped.xlsx", page_url }] });
      expect(screen.queryByText(/own site/)).toBeNull();
      expect(screen.queryByText("Read from Downloads/Unifolio")).toBeNull();
    }
  });

  it("can be saved again after a new check of the same house", () => {
    const onSave = vi.fn();
    const view = (intake: Intake) => <CheckResultView intake={intake} autoSaveOn={false} allowedHosts={[]} onSave={onSave} onCancel={noop} onSeeSheets={noop} />;
    const { rerender } = render(view(intakeReady));
    fireEvent.click(screen.getByTestId("amc-save"));
    expect(screen.getByTestId("amc-save")).toBeDisabled();
    rerender(view(withResult(intakeReady, { checked_at: "2027-01-12T06:00:00+05:30" })));
    fireEvent.click(screen.getByTestId("amc-save"));
    expect(onSave).toHaveBeenCalledTimes(2);
  });

  it("says when the date came from the file name", () => {
    const { container } = check(withResult(intakeReady, { date_from: "file_name", blockers: ["date_from_file_name"] }, { status: "needs_look" }));
    expect(text(container)).toContain("No date inside the file. Taken from its name: 31 December 2026.");
    expect(text(container)).not.toContain("All green");
    expect(screen.getByTestId("amc-save")).toBeEnabled();
  });

  it("warns before a save replaces holdings from another source, also beside a fund that needs a look", () => {
    const warning = "This replaces holdings already savedSome of these funds already have this month's holdings from another source. If you remove this save later, the earlier holdings do not come back.";
    const { container } = check(withResult(intakeReady, { blockers: ["replaces_other_source"] }));
    expect(text(container)).toContain(warning);
    expect(text(container)).not.toContain("All green");
    expect(screen.getByTestId("amc-save")).toBeEnabled();
    cleanup();
    const both = check(withResult(intakeReady, { blockers: ["weight_failure", "replaces_other_source"],
      weight_failures: [{ scheme: "Other Fund", our_total: "70.0", file_total: null, is_new: true }] }, { status: "needs_look" })).container;
    expect(text(both)).toContain(warning);
    expect(text(both)).toContain("One fund needs a look");
  });

  it("names unmatched sheets, also in the side panel", () => {
    check(withResult(intakeReady, { unmatched: [{ file: "a.xlsx", sheet: "EDNEW" }, { file: "a.xlsx", sheet: "EDOLD" }] }));
    expect(lines().at(-1)).toBe("Sheets that did not match2: EDNEW, EDOLD");
  });

  it("a factsheet counts funds and has no weights line", () => {
    check({ ...intakeReady, kind: "factsheet" });
    expect(lines().join(" ")).not.toContain("Weights");
    expect(screen.getByTestId("amc-save")).toHaveTextContent("Save 300 funds");
  });

  it("leaves the first-month sentence out once houses save by themselves", () => {
    expect(text(check(intakeReady, { autoSaveOn: true }).container)).not.toContain("In the first month");
  });

  it("saves once on a double press and waits while another check runs", () => {
    const onSave = vi.fn();
    const { unmount } = check(intakeReady, { onSave });
    fireEvent.click(screen.getByTestId("amc-save"));
    fireEvent.click(screen.getByTestId("amc-save"));
    expect(onSave).toHaveBeenCalledTimes(1);
    unmount();
    check({ ...intakeReady, waiting: true });
    expect(screen.getByTestId("amc-save")).toBeDisabled();
  });

  it("opens the sheets and cancels", () => {
    const onSeeSheets = vi.fn();
    const onCancel = vi.fn();
    check(intakeReady, { onSeeSheets, onCancel });
    fireEvent.click(screen.getByRole("button", { name: "See every sheet" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onSeeSheets).toHaveBeenCalledTimes(1);
    expect(onCancel).toHaveBeenCalledTimes(1);
  });
});

describe("U3 every sheet", () => {
  it("shows one row per sheet and goes back", () => {
    const onBack = vi.fn();
    render(<SheetsTable sheets={[...(intakeReady.result as CheckResult).sheets, { file: "b.xlsx", sheet: "Notes", scheme: null, rows: 0, our_total: null }]} onBack={onBack} />);
    const table = within(screen.getByTestId("amc-sheets"));
    expect(table.getAllByRole("columnheader").map(text)).toEqual(["File", "Sheet", "Scheme", "Holdings", "Total"]);
    const rows = table.getAllByRole("row").slice(1).map(row => within(row).getAllByRole("cell").map(text));
    expect(rows[0]).toEqual(["Monthly_Portfolio_December_2026.xlsx", "EDFLEX", "Edelweiss Flexi Cap Fund", "71", "99.9%"]);
    expect(rows[3]).toEqual(["b.xlsx", "Notes", "–", "0", "–"]);
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(onBack).toHaveBeenCalledTimes(1);
  });
});

describe("U3 saved", () => {
  const show = (props: Partial<Parameters<typeof SavedView>[0]> = {}) =>
    render(<SavedView saved={history.slice(0, 4)} next={dueList.items[2]} folderFiles={44} onNext={noop} onHistory={noop} onClearFolder={noop} {...props} />);

  it("lists what was saved and what still waits", () => {
    const { container } = show();
    expect(text(container)).toContain("Members see the new month after the morning run");
    expect(screen.getAllByTestId("amc-saved-row").map(text)).toEqual([
      "Edelweiss · holdings10:44 · 300 schemessaved",
      "Kotak · factsheet10:41 · 118 fundssaved",
      "HSBC · holdings10:36 · 44 files · 228 schemessaved",
      "JM Financial · holdings10:12 · 15 of 17 files2 waiting",
    ]);
    expect(text(container)).toContain("Saved the wrong thing? Open History in the Admin page and press Remove.");
  });

  it("goes to the next house, or offers none", () => {
    const onNext = vi.fn();
    const { unmount } = show({ onNext });
    expect(screen.getByTestId("amc-next-house")).toHaveTextContent(`Next: ${dueList.items[2].short_name}`);
    fireEvent.click(screen.getByTestId("amc-next-house"));
    expect(onNext).toHaveBeenCalledExactlyOnceWith(dueList.items[2]);
    unmount();
    show({ next: null, folderFiles: 0 });
    expect(screen.queryByTestId("amc-next-house")).toBeNull();
    expect(screen.queryByTestId("amc-clear-folder")).toBeNull();
  });

  it("asks before it clears the folder", () => {
    const onClearFolder = vi.fn();
    const { container } = show({ onClearFolder });
    fireEvent.click(screen.getByTestId("amc-clear-folder"));
    expect(text(container)).toContain("Delete the 44 sent files from this month's folder?");
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onClearFolder).not.toHaveBeenCalled();
    fireEvent.click(screen.getByTestId("amc-clear-folder"));
    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    expect(onClearFolder).toHaveBeenCalledTimes(1);
  });
});

it("U3 components hold no sample word", () => {
  for (const file of ["CheckResultView.tsx", "SheetsTable.tsx", "SavedView.tsx"]) {
    const source = readFileSync(resolve(__dirname, file), "utf-8");
    for (const word of ["Edelweiss", "HSBC", "Kotak", "Bandhan", "December 2026", "300"]) expect(source).not.toContain(word);
  }
});
