import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { riskDiagnosticsCopy } from "./riskDiagnosticsCopy";

it("pins the draft labels and their order", () => {
  expect(riskDiagnosticsCopy).toEqual({ title: "Risk diagnostics", rows: [
    { key: "max_drawdown", label: "Max drawdown" },
    { key: "up_capture", label: "Upside capture" },
    { key: "down_capture", label: "Downside capture" },
    { key: "alpha", label: "Alpha" },
    { key: "beta", label: "Beta" },
    { key: "r_squared", label: "R-squared" },
    { key: "tracking_error", label: "Tracking error" },
    { key: "ter_vs_median_bps", label: "Expense ratio vs same-plan median" },
  ] });
  expect(readFileSync(resolve(__dirname, "riskDiagnosticsCopy.ts"), "utf8")).toContain(
    "// TODO(copy): the mockup text; owner has not approved these labels (decisions 9 Dec, new sentences list)",
  );
});
