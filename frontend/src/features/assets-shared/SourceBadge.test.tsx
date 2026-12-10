import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { SourceBadge } from "./SourceBadge";

it.each(["ready_reckoner", "index_estimate", "index_estimate_accepted"] as const)("SourceBadge renders outlined for %s", source => {
  render(<SourceBadge source={source} />);
  expect(screen.getByTestId("gx-source-badge")).toHaveAttribute("data-variant", "outlined");
});

it.each([["self", "Self-estimated"], ["broker", "Broker estimate"], ["valuation_report", "Valuation report"]] as const)("renders a filled typed source %s", (source, label) => {
  render(<SourceBadge source={source} />);
  expect(screen.getByTestId("gx-source-badge")).toHaveAttribute("data-variant", "filled");
  expect(screen.getByTestId("gx-source-badge")).toHaveTextContent(label);
});
