import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { debtCrisisScenario } from "../planning/fixtures/debtScenario";
import { StandardResultView } from "./StandardResultView";

it("shows own NAV and stand-in labels per fund", () => {
  render(<StandardResultView result={debtCrisisScenario()} />);
  const notes = screen.getAllByTestId("debt-scenario-basis-note");
  expect(notes).toHaveLength(3);
  expect(notes[0]).toHaveTextContent("This fund's own NAV");
  expect(notes[1]).toHaveTextContent("This fund's own NAV");
  expect(notes[2]).toHaveTextContent("Fund launched 2023 · Gilt peer median stand-in");
  expect(screen.getByText("Alpha Corporate Bond")).toBeInTheDocument();
  expect(screen.getByText("Delta IBX Gilt Apr 2029")).toBeInTheDocument();
});
