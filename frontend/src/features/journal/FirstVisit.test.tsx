import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { FirstVisit } from "./FirstVisit";
it("state 13 offers four starters without creating an empty note", () => {
  const onStart = vi.fn();
  render(<FirstVisit onStart={onStart} />);
  expect(screen.getByTestId("mf-02-first-visit")).toHaveTextContent("Write down why, not just what");
  expect(screen.getByText("Your statements show what you bought. A journal keeps the reason, so future-you can judge the decision fairly.")).toBeInTheDocument();
  const starters = screen.getAllByTestId("mf-02-starter");
  expect(starters.map(node => node.textContent)).toEqual(["Why I hold my biggest fund", "Notes from an advisor meeting", "A goal I'm saving for", "Custom…"]);
  fireEvent.click(starters[1]);
  expect(onStart).toHaveBeenCalledWith("advisor_ca");
});
