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
it("defaults the headline to the holdings wording", () => {
  render(<SectionUnavailable title={copy.states.holdingsTitle} />);
  expect(screen.getByTestId("ex-state-unavailable")).toHaveTextContent(copy.states.holdingsUnavailable);
  expect(screen.getByTestId("ex-state-unavailable")).toHaveTextContent(copy.states.sectionUnavailable);
});
it("lets another section pass a generic headline instead of the holdings one", () => {
  render(<SectionUnavailable title={copy.tabs.risk} headline={copy.states.sectionUnavailableTitle} reason="Risk figures are not ready." />);
  const section = screen.getByTestId("ex-state-unavailable");
  expect(section).toHaveTextContent(copy.states.sectionUnavailableTitle);
  expect(section).toHaveTextContent("Risk figures are not ready.");
  expect(section).not.toHaveTextContent(copy.states.holdingsUnavailable);
});
