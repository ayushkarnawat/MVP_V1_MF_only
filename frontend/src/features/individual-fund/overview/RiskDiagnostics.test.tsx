import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { RiskDiagnostics } from "./RiskDiagnostics";
import { riskDiagnosticsCopy } from "./riskDiagnosticsCopy";
import { formatDiagnostic } from "./riskDiagnosticsLogic";
import ready from "./fixtures/score_ready_with_diagnostics.json";

afterEach(cleanup);
it("starts_closed_and_toggles_all_eight_labelled_rows", () => {
  render(<RiskDiagnostics displayOnly={ready.display_only} />);
  const toggle = screen.getByRole("button", { name: "Risk diagnostics" });
  expect(toggle).toHaveAttribute("data-testid", "risk-diagnostics-toggle");
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  expect(screen.getByTestId("risk-diagnostics")).toBeInTheDocument();
  const closedLabel = screen.queryByText("Max drawdown");
  if (closedLabel) expect(closedLabel).not.toBeVisible();
  fireEvent.click(toggle);
  expect(toggle).toHaveAttribute("aria-expanded", "true");
  expect(screen.getAllByTestId(/^risk-diagnostics-row-/).map(el => el.dataset.testid)).toEqual(
    riskDiagnosticsCopy.rows.map(({ key }) => `risk-diagnostics-row-${key}`),
  );
  for (const { key, label } of riskDiagnosticsCopy.rows) {
    const row = screen.getByTestId(`risk-diagnostics-row-${key}`);
    expect(within(row).getByText(label)).toBeVisible();
    expect(within(row).getByText(formatDiagnostic(key, ready.display_only[key]))).toBeVisible();
  }
  fireEvent.click(toggle);
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  const hiddenLabel = screen.queryByText("Max drawdown");
  if (hiddenLabel) expect(hiddenLabel).not.toBeVisible();
});
it("null_value_shows_a_dash", () => {
  render(<RiskDiagnostics displayOnly={{ ...ready.display_only, alpha: null }} />);
  fireEvent.click(screen.getByTestId("risk-diagnostics-toggle"));
  expect(within(screen.getByTestId("risk-diagnostics-row-alpha")).getByText("—")).toBeVisible();
});
it.each([{}, undefined])("empty_or_missing_displayOnly_renders_nothing", (displayOnly) => {
  expect(render(<RiskDiagnostics displayOnly={displayOnly as never} />).container).toBeEmptyDOMElement();
});
