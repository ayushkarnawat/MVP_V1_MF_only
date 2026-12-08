import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ListStaleNotice } from "./ListStaleNotice";
import { StaleNotice } from "./StaleNotice";
import { exploreCopy } from "../exploreCopy";
import { formatDate } from "../exploreFormat";

const scope = `Flexi Cap ${exploreCopy.states.fundsSuffix}`;

it("shows the list stale notice with its scope regardless of the fund page age rule", () => {
  const expected = render(<StaleNotice asOf="2026-11-04" scopeLabel={scope} />);
  const text = screen.getByTestId("ex-state-stale").textContent;
  expected.unmount();
  render(<ListStaleNotice stale asOf="2026-11-04" scopeLabel={scope} />);
  const notice = screen.getByTestId("ex-state-stale");
  expect(notice).toHaveRole("status");
  expect(notice.textContent).toBe(text);
  expect(notice).toHaveTextContent(exploreCopy.states.staleNotice.replace("{date}", formatDate("2026-11-04")));
  expect(notice).toHaveTextContent(exploreCopy.states.why);
  expect(notice).toHaveTextContent(scope);
});
it("renders nothing when the list is fresh", () => {
  const { container } = render(<ListStaleNotice stale={false} asOf="2026-11-04" />);
  expect(container).toBeEmptyDOMElement();
});
it("renders nothing when stale data has no price date", () => {
  const { container } = render(<ListStaleNotice stale asOf={null} />);
  expect(container).toBeEmptyDOMElement();
});
