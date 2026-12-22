import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CollectView } from "./CollectView";
import { dueList, intakeCollecting } from "./fixtures";
import { StartCollecting } from "./StartCollecting";
import type { DueItem, Intake, LocalNote, PanelUpload } from "./types";

const noop = () => undefined;
const text = (element: HTMLElement) => (element.textContent ?? "").replace(/\s+/g, " ").trim();
const uploads: PanelUpload[] = [{ name: "liquid.xlsx", label: "HSBC Liquid Fund", pct: 62 }];
const notes: LocalNote[] = [{ kind: "duplicate", name: "small (1).xlsx", label: "HSBC Small Cap Fund" }];
const item = dueList.items.find(row => row.amc_name === intakeCollecting.amc_name) as DueItem;
const rows = () => screen.getAllByTestId("amc-file-row").map(text);
const collect = (props: Partial<Parameters<typeof CollectView>[0]> = {}) =>
  render(<CollectView intake={intakeCollecting} uploads={uploads} notes={notes} closed={[]} onCheck={noop} onClosed={noop} {...props} />);
const start = (props: Partial<Parameters<typeof StartCollecting>[0]> = {}) =>
  render(<StartCollecting item={item} intake={intakeCollecting} uploads={uploads} notes={[]} closed={[]} onStart={noop} onOpenPage={noop} onCheck={noop} onStop={noop} {...props} />);
const noList: Intake = { ...intakeCollecting, expected_labels: [], missing_labels: [] };

describe("U2 side panel", () => {
  it("shows the counts, six rows and the summary of the drawing", () => {
    const { container } = collect();
    expect(text(container)).toContain("HSBC · holdings");
    expect(text(container)).toContain("One file per scheme");
    expect(screen.getByTestId("amc-collect-count")).toHaveTextContent("31 of 44 files");
    expect(text(container)).toContain("list from last month");
    expect(screen.getByTestId("amc-collect-progress")).toHaveAttribute("aria-valuenow", "70");
    expect(rows()).toEqual([
      "HSBC Large Cap Fund31 Dec 2026received",
      "HSBC Midcap Fund31 Dec 2026received",
      "HSBC Small Cap Fundsame file sent twice, counted oncereceived",
      "HSBC Liquid Fundsending…62%",
      "HSBC Medium to Long Term Fundmissing",
      "HSBC Corporate Bond Fundmissing",
    ]);
    expect(screen.getByTestId("amc-files-more")).toHaveTextContent("+ 11 more missing · 27 more received");
    expect(text(container)).toContain('Keep downloading. The check starts when the list is complete, or press "Check what I have".');
  });

  it("opens and closes the whole list with a real button", () => {
    collect();
    const more = screen.getByTestId("amc-files-more");
    expect(more.tagName).toBe("BUTTON");
    expect(more).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(more);
    expect(screen.getAllByTestId("amc-file-row")).toHaveLength(44);
    expect(screen.getByTestId("amc-files-more")).toHaveAttribute("aria-expanded", "true");
    fireEvent.click(screen.getByTestId("amc-files-more"));
    expect(screen.getAllByTestId("amc-file-row")).toHaveLength(6);
  });

  it("shows the newest received file first", () => {
    const files = intakeCollecting.files.map((file, index) => (index === 29 ? { ...file, received_at: "2027-02-08T09:00:00Z" } : file));
    collect({ intake: { ...intakeCollecting, files } });
    expect(rows()[0]).toContain(files[29].label);
  });

  it("fills free places, and leaves out what is zero", () => {
    const complete = { ...intakeCollecting, files: intakeCollecting.files, missing_labels: [], expected_labels: intakeCollecting.files.map(file => file.label) };
    const { unmount } = collect({ intake: complete, uploads: [] });
    expect(rows()).toHaveLength(6);
    expect(screen.getByTestId("amc-files-more")).toHaveTextContent("+ 24 more received");
    expect(screen.queryByTestId("amc-collect-closed")).toBeNull();
    unmount();
    collect({ intake: { ...intakeCollecting, files: [], missing_labels: intakeCollecting.expected_labels }, uploads: [] });
    expect(rows()).toHaveLength(6);
    expect(screen.getByTestId("amc-files-more")).toHaveTextContent("+ 38 more missing");
    expect(screen.getByTestId("amc-collect-count")).toHaveTextContent("0 of 44 files");
    expect(screen.getByTestId("amc-collect-check")).toBeDisabled();
  });

  it("a closed fund is ticked, reported, and lowers the count", () => {
    const onClosed = vi.fn();
    const { unmount } = collect({ onClosed });
    fireEvent.click(screen.getByTestId("amc-collect-closed"));
    expect(screen.getAllByRole("checkbox")).toHaveLength(13);
    expect(screen.queryByTestId("amc-files-more")).toBeNull();
    fireEvent.click(screen.getByRole("checkbox", { name: "HSBC Brazil Fund" }));
    fireEvent.click(screen.getByRole("checkbox", { name: "HSBC Credit Risk Fund" }));
    fireEvent.click(screen.getByTestId("amc-collect-done"));
    expect(onClosed).toHaveBeenCalledExactlyOnceWith(["HSBC Credit Risk Fund", "HSBC Brazil Fund"]);
    expect(screen.queryAllByRole("checkbox")).toHaveLength(0);
    unmount();
    collect({ closed: ["HSBC Credit Risk Fund", "HSBC Brazil Fund"] });
    expect(screen.getByTestId("amc-collect-count")).toHaveTextContent("31 of 42 files");
    expect(screen.getByTestId("amc-files-more")).toHaveTextContent("+ 9 more missing · 27 more received");
  });

  it("Done without a tick reports nothing", () => {
    const onClosed = vi.fn();
    collect({ onClosed });
    fireEvent.click(screen.getByTestId("amc-collect-closed"));
    fireEvent.click(screen.getByTestId("amc-collect-done"));
    expect(onClosed).not.toHaveBeenCalled();
    expect(screen.getAllByTestId("amc-file-row")).toHaveLength(6);
  });

  it("a house without a list from last month shows only what came in", () => {
    const { container } = collect({ intake: { ...noList, files: intakeCollecting.files.slice(0, 1) }, uploads: [], notes: [] });
    expect(text(screen.getByTestId("amc-collect-count"))).toBe("1 file");
    expect(screen.queryByTestId("amc-collect-progress")).toBeNull();
    expect(text(container)).not.toContain("last month");
    expect(text(container)).not.toContain("Keep downloading");
    expect(text(container)).not.toContain("One file per scheme");
    expect(screen.getByTestId("amc-collect-check")).toBeEnabled();
  });

  it("leaves the second line out when no date was found", () => {
    collect({ intake: { ...intakeCollecting, files: intakeCollecting.files.map(file => ({ ...file, date_found: null })) }, notes: [] });
    expect(rows()[0]).toBe("HSBC Large Cap Fundreceived");
  });
});

describe("U2 Admin page", () => {
  it("before the start there is only the hint and one button", () => {
    const onStart = vi.fn();
    const { container } = start({ intake: null, uploads: [], onStart });
    expect(text(container)).toContain(`What to pick${item.hint.pick}`);
    expect(screen.getAllByRole("button")).toHaveLength(1);
    fireEvent.click(screen.getByTestId("amc-collect-start"));
    expect(onStart).toHaveBeenCalledTimes(1);
  });

  it("while collecting it shows five rows and the drawing's words", () => {
    const { container } = start();
    expect(screen.getByTestId("amc-collect-count")).toHaveTextContent("Collecting · 31 of 44 files");
    expect(text(container)).toContain("Downloads/Unifolio");
    expect(text(container)).toContain("HSBC's page is open in the next tab. Keep this tab open.");
    expect(screen.getAllByTestId("amc-file-row")).toHaveLength(5);
    expect(screen.getByTestId("amc-files-more")).toHaveTextContent("+ 11 more missing · 28 more received");
    expect(screen.queryByTestId("amc-collect-closed")).toBeNull();
  });

  it("its three buttons do one thing each", () => {
    const on = { onOpenPage: vi.fn(), onCheck: vi.fn(), onStop: vi.fn() };
    start(on);
    fireEvent.click(screen.getByRole("button", { name: "Open HSBC's page" }));
    fireEvent.click(screen.getByTestId("amc-collect-check"));
    fireEvent.click(screen.getByTestId("amc-collect-stop"));
    for (const call of Object.values(on)) expect(call).toHaveBeenCalledTimes(1);
  });
});

it("U2 components hold no sample word", () => {
  for (const file of ["FileChecklist.tsx", "CollectView.tsx", "StartCollecting.tsx"]) {
    const source = readFileSync(resolve(__dirname, file), "utf-8");
    for (const word of ["HSBC", "Edelweiss", "Kotak", "December 2026", "44"]) expect(source).not.toContain(word);
  }
});
