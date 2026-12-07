import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { exploreCopy } from "../exploreCopy";
import { HeldBadge } from "./HeldBadge";

it("shows the approved badge for a held fund", () => {
  render(<HeldBadge held />);
  expect(screen.getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
});

it("renders no badge for a fund that is not held", () => {
  const { container } = render(<HeldBadge held={false} />);
  expect(screen.queryByTestId("ex-held-badge")).not.toBeInTheDocument();
  expect(container).toBeEmptyDOMElement();
});

it("keeps the held badge wording verbatim", () => {
  expect(exploreCopy.heldBadge).toBe("You hold this");
});
