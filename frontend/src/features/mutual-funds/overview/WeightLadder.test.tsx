import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { WeightLadder } from "./WeightLadder";
it("ladder_matches_the_mock_and_uses_the_supplied_line", () => {
  const { rerender } = render(<WeightLadder weights={["23.1", "17.7", "1.8", "0.9"]} linePct="2" />);
  expect(screen.getByTestId("mf-01-ladder")).toBeInTheDocument();
  const bars = screen.getAllByTestId("mf-01-ladder-bar");
  for (const [i, height] of ["44px", "34.6px", "7.1px", "5.6px"].entries()) expect(bars[i]).toHaveStyle({ height });
  expect(bars[0]).toHaveStyle({ opacity: "0.85" }); expect(bars[2]).toHaveStyle({ opacity: "0.35" });
  expect(screen.getByTestId("mf-01-ladder-line")).toHaveStyle({ bottom: "7.5px" });
  expect(screen.getByText("2%", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("Each bar is one fund, largest first", { exact: true })).toBeInTheDocument();
  rerender(<WeightLadder weights={["10", "3", "2.5"]} linePct="3" />);
  expect(screen.getByText("3%", { exact: true })).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-01-ladder-bar")[1]).toHaveStyle({ opacity: "0.85" });
  expect(screen.getAllByTestId("mf-01-ladder-bar")[2]).toHaveStyle({ opacity: "0.35" });
});
