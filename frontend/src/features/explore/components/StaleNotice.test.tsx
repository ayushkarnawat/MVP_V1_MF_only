import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import { StaleNotice } from "./StaleNotice";

it("shows stale prices with their own date and an inert Why control", () => {
  render(<StaleNotice asOf="2026-11-04" scopeLabel={copy.tabs.portfolio} />);
  expect(screen.getByTestId("ex-state-stale")).toHaveAttribute("role", "status");
  expect(screen.getByRole("status")).toHaveTextContent(copy.states.staleNotice.replace("{date}", "4 Nov 2026"));
  const why = screen.getByRole("link", { name: copy.states.why });
  expect(why).toHaveAttribute("aria-disabled", "true");
  expect(why).not.toHaveAttribute("href");
});
