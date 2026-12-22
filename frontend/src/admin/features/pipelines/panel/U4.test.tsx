import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { FileProblem } from "./FileProblem";
import { intakeProblems } from "./fixtures";
import { PanelNotice } from "./PanelNotice";
import { PanelSettings } from "./PanelSettings";
import { ProblemsView } from "./ProblemsView";
import type { Intake, IntakeFile, LocalNote } from "./types";

const noop = () => undefined;
const text = (element: HTMLElement) => (element.textContent ?? "").replace(/\s+/g, " ").trim();
const notes: LocalNote[] = [{ kind: "duplicate", name: "JM_Flexicap (1).xlsx" }, { kind: "not_from_site", name: "statement.pdf" }];
const problems = (intake: Intake, on: { onOpenPage?: () => void; onSaveGood?: () => void; notes?: LocalNote[] } = {}) =>
  render(<ProblemsView intake={intake} notes={on.notes ?? notes} onOpenPage={on.onOpenPage ?? noop} onSaveGood={on.onSaveGood ?? noop} onRetry={noop} />);
const good = intakeProblems.files.filter(file => file.result === "ok");
const bad = intakeProblems.files.filter(file => file.result !== "ok");

describe("U4 problems", () => {
  it("shows the drawing's lines in its order", () => {
    const { container } = problems(intakeProblems);
    expect(text(container)).toContain("JM Financial · holdings");
    expect(text(container)).toContain("What the Collector stopped, so nothing wrong is saved");
    expect(screen.getAllByTestId("amc-problem").map(text)).toEqual([
      "Another monthJM_Flexicap.xlsx says 30 November 2026. We need 31 December.",
      "Same file againJM_Flexicap (1).xlsx is identical to the file above. Skipped.",
      "Not from JM Financial's sitestatement.pdf came from another website. Not read, not sent.",
      "No holdings tableNotice_change_in_fund_manager.pdf looks like a notice.",
      "New layout we cannot read yetJM_Liquid.xlsx is kept on our server and we are alerted. No need to download it again.",
    ]);
    expect(screen.getByTestId("amc-problem-todo")).toHaveTextContent("Open the page again and choose December 2026 in the month list.");
  });

  it("opens the page again and saves the good files once", () => {
    const onOpenPage = vi.fn();
    const onSaveGood = vi.fn();
    problems(intakeProblems, { onOpenPage, onSaveGood });
    fireEvent.click(screen.getByRole("button", { name: "Open page again" }));
    expect(onOpenPage).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("amc-save-good")).toHaveTextContent("Save the 15 good files");
    fireEvent.click(screen.getByTestId("amc-save-good"));
    fireEvent.click(screen.getByTestId("amc-save-good"));
    expect(onSaveGood).toHaveBeenCalledTimes(1);
  });

  it("offers no save without a good file, and uses the singular for one", () => {
    const { unmount } = problems({ ...intakeProblems, files: bad });
    expect(screen.queryByTestId("amc-save-good")).toBeNull();
    unmount();
    problems({ ...intakeProblems, files: [...bad, good[0]] });
    expect(screen.getByTestId("amc-save-good")).toHaveTextContent("Save the 1 good file");
  });

  it("gives the month advice only for a file of another month", () => {
    problems({ ...intakeProblems, files: [...good, ...bad.filter(file => file.result !== "wrong_month")] }, { notes: [] });
    expect(screen.queryByTestId("amc-problem-todo")).toBeNull();
    expect(screen.getAllByTestId("amc-problem")).toHaveLength(2);
  });
});

describe("U4 single lines", () => {
  const file = (change: Partial<IntakeFile>): IntakeFile => ({ ...good[0], ...change });
  const line = (props: { file?: IntakeFile; note?: LocalNote; onRetry?: (name: string) => void }) =>
    render(<FileProblem {...props} house="ITI" period="2026-12-31" onRetry={props.onRetry ?? noop} />);

  it("names both houses", () => {
    line({ file: file({ result: "wrong_house", other_house: "Navi" }) });
    expect(screen.getByTestId("amc-problem")).toHaveTextContent("This is Navi's file. You are loading ITI.");
  });

  it.each<[LocalNote["kind"], string]>([
    ["too_large", "a.zip is larger than 60 MB."],
    ["wrong_type", "a.zip is not an xlsx, xls, zip or pdf file."],
    ["send_failed", "a.zip was not sent."],
  ])("%s", (kind, words) => {
    line({ note: { kind, name: "a.zip" } });
    expect(screen.getByTestId("amc-problem")).toHaveTextContent(words);
  });

  it("tries a failed file again", () => {
    const onRetry = vi.fn();
    line({ note: { kind: "send_failed", name: "a.zip" }, onRetry });
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledExactlyOnceWith("a.zip");
  });

  it("draws nothing for a good file", () => {
    line({ file: file({ result: "ok" }) });
    expect(screen.queryByTestId("amc-problem")).toBeNull();
  });
});

describe("U4 notices", () => {
  type Kind = Parameters<typeof PanelNotice>[0]["kind"];
  it.each<[Kind, string, string | null]>([
    ["offline", "Our server cannot be reached. Your files stay in the folder.", "Send waiting files"],
    ["key", "This browser is no longer connected.", "Connect again"],
    ["folder", "Choose the folder Downloads/Unifolio.", "Choose folder"],
    ["folder_again", "Chrome needs your permission for the folder again.", "Allow"],
    ["waiting", "Waiting for another check to finish.", null],
    ["checking", "Checking 44 files…", null],
    ["stopped", "The check stopped.", "Check again"],
    ["address", "Is this from ITI?", "Yes"],
  ])("%s has its words and its one main button", (kind, words, button) => {
    const onAction = vi.fn();
    render(<PanelNotice kind={kind} house="ITI" fileCount={44} onAction={onAction} onDecline={noop} />);
    const notice = screen.getByTestId("amc-notice");
    expect(notice).toHaveAttribute("role", "status");
    expect(notice).toHaveTextContent(words);
    if (!button) {
      expect(screen.queryByRole("button")).toBeNull();
      return;
    }
    expect(screen.getAllByTestId("amc-notice-action")).toHaveLength(1);
    expect(screen.getByTestId("amc-notice-action")).toHaveTextContent(button);
    fireEvent.click(screen.getByTestId("amc-notice-action"));
    expect(onAction).toHaveBeenCalledTimes(1);
  });

  it("an unknown address can be declined", () => {
    const onDecline = vi.fn();
    render(<PanelNotice kind="address" house="ITI" onAction={noop} onDecline={onDecline} />);
    fireEvent.click(screen.getByRole("button", { name: "No" }));
    expect(onDecline).toHaveBeenCalledTimes(1);
  });
});

it("U4 settings change the server, the folder and the connection", () => {
  const on = { onEnvironment: vi.fn(), onFolder: vi.fn(), onDisconnect: vi.fn() };
  render(<PanelSettings environment="staging" folderName="Unifolio" {...on} />);
  const settings = within(screen.getByTestId("amc-settings"));
  expect(settings.getByRole("radio", { name: "Staging" })).toBeChecked();
  fireEvent.click(settings.getByRole("radio", { name: "Production" }));
  expect(on.onEnvironment).toHaveBeenCalledExactlyOnceWith("production");
  expect(screen.getByTestId("amc-settings")).toHaveTextContent("Unifolio");
  fireEvent.click(settings.getByRole("button", { name: /^Folder/ }));
  fireEvent.click(settings.getByRole("button", { name: "Disconnect this browser" }));
  expect(on.onFolder).toHaveBeenCalledTimes(1);
  expect(on.onDisconnect).toHaveBeenCalledTimes(1);
});

it("U4 components hold no sample word", () => {
  for (const name of ["ProblemsView.tsx", "FileProblem.tsx", "PanelNotice.tsx", "PanelSettings.tsx"]) {
    const source = readFileSync(resolve(__dirname, name), "utf-8");
    for (const word of ["JM", "Flexicap", "December 2026", "statement.pdf"]) expect(source).not.toContain(word);
  }
});

it("U4 radio buttons keep their native look", () => {
  expect(readFileSync(resolve(__dirname, "problems.css"), "utf-8")).toMatch(/input\[type="radio"\] \{[^}]*appearance: auto/);
});
