import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import { FundTooNewNote } from "./FundTooNewNote";

it("shows the available year for a fund under three years old", () => {
  render(<FundTooNewNote yearsShown={1} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.tooNew.replace("{years}", "1"));
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.underOneYear);
});
it("shows no invented return for a fund under one year old", () => {
  render(<FundTooNewNote yearsShown={0} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.underOneYear);
  expect(screen.getByTestId("ex-state-too-new")).not.toHaveTextContent(copy.states.tooNew.replace("{years}", "1"));
});
it("uses the plural line for two years and for fractions", () => {
  const { rerender } = render(<FundTooNewNote yearsShown={2} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.tooNewPlural.replace("{years}", "2"));
  expect(screen.getByTestId("ex-state-too-new")).not.toHaveTextContent("2 year.");
  rerender(<FundTooNewNote yearsShown={1.5} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.tooNewPlural.replace("{years}", "1.5"));
});
it("prints a fractional year with at most one decimal", () => {
  render(<FundTooNewNote yearsShown={1.4999999} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent("Showing 1.5 years.");
  expect(screen.getByTestId("ex-state-too-new")).not.toHaveTextContent("1.4999");
});
