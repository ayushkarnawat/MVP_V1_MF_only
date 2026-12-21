import { expect, it } from "vitest";
import { formatDiagnostic } from "./riskDiagnosticsLogic";

it.each([
  ["max_drawdown", "-14.2", "-14.2%"],
  ["up_capture", "96.8", "96.8"],
  ["down_capture", "89.4", "89.4"],
  ["alpha", "+2.1", "+2.1%"],
  ["beta", "0.94", "0.94"],
  ["r_squared", "0.97", "0.97"],
  ["tracking_error", "3.4", "3.4%"],
  ["ter_vs_median_bps", "-18", "-18 bps"],
  ["alpha", null, "—"],
  ["ter_vs_median_bps", null, "—"],
])("formats %s without changing the sent value", (key, value, expected) => {
  expect(formatDiagnostic(key, value)).toBe(expected);
});
