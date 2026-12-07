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
