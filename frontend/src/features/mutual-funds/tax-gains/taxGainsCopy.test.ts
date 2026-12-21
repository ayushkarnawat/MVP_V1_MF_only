import { expect, it } from "vitest";
import { REPORTS_COPY } from "@/components/reports/reportsCopy";
import { TAX_GAINS_COPY } from "./taxGainsCopy";

it("rules_chip_reads_estimates_only", () => {
  expect(TAX_GAINS_COPY.rules).toBe("Rules {version}. Estimates only, not tax advice.");
  expect(REPORTS_COPY.rules).toBe("Rules {version}. Estimates only, not tax advice.");
});

it("rules_chip_no_longer_says_ca_reviewed", () => {
  expect(TAX_GAINS_COPY.rules).not.toMatch(/CA reviewed/i);
  expect(REPORTS_COPY.rules).not.toMatch(/CA reviewed/i);
});
