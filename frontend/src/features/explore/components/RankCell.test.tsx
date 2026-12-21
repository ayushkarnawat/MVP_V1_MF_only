import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import { RankCell } from "./RankCell";
afterEach(cleanup);
it("renders an empty container when hidden for every rank", () => {
  for (const rank of [null, 0, 1, 2, 3, 4, 100]) {
    const view = render(<RankCell rank={rank} visible={false} />);
    expect(view.container).toBeEmptyDOMElement(); view.unmount();
  }
});
it("highlights each of the top three ranks", () => {
  for (const rank of [1, 2, 3]) {
    const view = render(<RankCell rank={rank} visible />);
    expect(screen.getByTestId("ex-score-rank")).toHaveAttribute("data-rank", "top");
    expect(screen.getByTestId("ex-score-rank")).toHaveTextContent(String(rank)); view.unmount();
  }
});
it("shows a plain pill for the fourth rank", () => {
  render(<RankCell rank={4} visible />);
  expect(screen.getByTestId("ex-score-rank")).toHaveAttribute("data-rank", "other");
  expect(screen.getByTestId("ex-score-rank")).toHaveTextContent("4");
});
it("labels the muted dash for an unranked fund", () => {
  render(<RankCell rank={null} visible />);
  expect(screen.getByLabelText(copy.score.notRanked)).toHaveTextContent("–");
  expect(screen.getByTestId("ex-score-rank")).toHaveAttribute("data-rank", "none");
});
