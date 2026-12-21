import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { formatWhole } from "@/features/individual-fund/fundFormat";
import { exploreCopy as copy } from "../exploreCopy";
import { ScoreChip } from "./ScoreChip";
afterEach(cleanup);
function ringMarkup() { return screen.getByTestId("ex-score-chip").outerHTML; }
it("renders an empty container when hidden for every score", () => {
  for (const score of [null, "0.000000", "64.000000", "66.000000", "70.000000", "78.000000", "100.000000", "-1.000000", "101.000000"]) {
    const view = render(<ScoreChip score={score} visible={false} />);
    expect(view.container).toBeEmptyDOMElement(); view.unmount();
  }
});
it("shows a positive ring and whole digits from seventy upwards", () => {
  for (const score of ["70.000000", "78.000000", "100.000000"]) {
    const view = render(<ScoreChip score={score} visible />);
    expect(screen.getByRole("img", { name: copy.score.accessibleName.replace("{score}", formatWhole(score)) })).toBe(screen.getByTestId("ex-score-chip"));
    expect(screen.getByTestId("ex-score-chip-value")).toHaveTextContent(formatWhole(score));
    expect(ringMarkup()).toContain("--pos"); expect(ringMarkup()).not.toContain("--warn"); view.unmount();
  }
});
it("shows a caution ring and whole digits below seventy", () => {
  render(<ScoreChip score="66.000000" visible />);
  expect(screen.getByRole("img")).toHaveAccessibleName(copy.score.accessibleName.replace("{score}", "66"));
  expect(screen.getByTestId("ex-score-chip-value")).toHaveTextContent(formatWhole("66.000000"));
  expect(ringMarkup()).toContain("--warn");
});
it("labels an empty ring with a dash when no score exists", () => {
  render(<ScoreChip score={null} visible />);
  expect(screen.getByRole("img", { name: copy.score.notScored })).toBe(screen.getByTestId("ex-score-chip"));
  expect(screen.getByTestId("ex-score-chip-value")).toHaveTextContent("—");
  expect(screen.queryByText("0")).not.toBeInTheDocument();
});
