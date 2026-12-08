import { expect, it } from "vitest";
import { paths } from "@/shell/nav/paths";
import { tryInWhatIfHref } from "./whatIfLink";

it("builds the reserved buy address", () => {
  expect(tryInWhatIfHref("scheme")).toBe("/portfolio/mutual-funds/what-if?buy=scheme");
});
it("encodes the scheme id and never emits sell", () => {
  const href = tryInWhatIfHref("a /?#%");
  expect(href).toBe("/portfolio/mutual-funds/what-if?buy=a%20%2F%3F%23%25"); expect(href).not.toContain("sell=");
});
it("keeps the existing held-fund sell link", () => {
  expect(paths.mutualFunds.whatIf({ sell: "x" })).toBe("/portfolio/mutual-funds/what-if?sell=x");
});
