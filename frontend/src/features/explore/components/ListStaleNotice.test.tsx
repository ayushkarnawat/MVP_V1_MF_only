import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ListStaleNotice } from "./ListStaleNotice";
import { StaleNotice } from "./StaleNotice";
import { exploreCopy } from "../exploreCopy";

const scope = `Flexi Cap ${exploreCopy.states.fundsSuffix}`;

it("shows the list stale notice with its scope regardless of the fund page age rule", () => {
  const expected = render(<StaleNotice asOf="2026-11-04" scopeLabel={scope} />);
  const text = screen.getByTestId("ex-state-stale").textContent;
  expected.unmount();
  render(<ListStaleNotice stale asOf="2026-11-04" scopeLabel={scope} />);
  const notice = screen.getByTestId("ex-state-stale");
  expect(notice).toHaveRole("status");
  expect(notice.textContent).toBe(text);
  // Ruling 8 Dec: the text must equal X1's StaleNotice (S8 mockup prints "4 Nov 2026");
  // StaleNotice carries the scope as its aria-label, not as visible text.
  expect(notice).toHaveTextContent(exploreCopy.states.why);
  expect(notice).toHaveAttribute("aria-label", scope);
});
it("renders nothing when the list is fresh", () => {
  const { container } = render(<ListStaleNotice stale={false} asOf="2026-11-04" />);
  expect(container).toBeEmptyDOMElement();
});
it("renders nothing when stale data has no price date", () => {
  const { container } = render(<ListStaleNotice stale asOf={null} />);
  expect(container).toBeEmptyDOMElement();
});
