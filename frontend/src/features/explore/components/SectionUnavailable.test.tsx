import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import { SectionUnavailable } from "./SectionUnavailable";

it("keeps a failed section local and explains that other sections are unaffected", () => {
  render(<><SectionUnavailable title={copy.states.holdingsTitle} reason={copy.states.sectionUnavailable} /><p>{copy.tabs.performance}</p></>);
  const section = screen.getByTestId("ex-state-unavailable");
  expect(section).toHaveTextContent(copy.states.holdingsTitle);
  expect(section).toHaveTextContent(copy.states.sectionUnavailable);
  expect(screen.getByText(copy.tabs.performance)).toBeInTheDocument();
});
