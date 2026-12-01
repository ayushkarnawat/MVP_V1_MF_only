import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import * as copy from "./xrayCopy";
import * as fixtures from "./fixtures/xrayFixtures";

it("keeps mockup copy, true minus and curly apostrophes verbatim", () => {
  expect(copy.switchFundByFund).toBe("Fund by fund");
  expect(copy.switchExposure).toBe("Your exposure");
  expect(copy.cardExited).toBe("−{n} exited");
  expect(copy.sectorSub).toBe("Each cell is the change from the month before, in percentage points");
  expect(copy.banner).toBe("Your {stock} exposure across all funds {direction} from {a} to {b} of your portfolio because of this change (your {value} in {fund} × its {w} weight).");
  expect(copy.unavailableTitle).toBe("{fund}’s holdings aren’t available yet");
  expect(copy.standardLine).toBe("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.");
});

it("ships no illustrative disclaimer, pp unit or emoji", () => {
  for (const value of Object.values(copy)) expect(value).not.toMatch(/Illustrative data|\bpp\b|\p{Extended_Pictographic}/u);
});

it("keeps thresholds and numeric API values as decimal strings in every loaded state", () => {
  for (const [name, fixture] of Object.entries(fixtures)) {
    if (name === "fxLoading") continue;
    expect(fixture).toHaveProperty("thresholds", { change_pct: "0.25", highlight_pct: "1", highlight_sector_pct: "2", exposure_pct: "0.1" });
    expect(JSON.stringify(fixture)).not.toMatch(/"(?:value|share_pct|delta|weight|before|after)":-?\d/);
  }
});

it("uses decimal helpers and fixed month labels without banned numeric calls", () => {
  const source = readFileSync(new URL("./xrayLogic.ts", import.meta.url), "utf8");
  expect(source).toContain("lib/decimal");
  expect(source).not.toMatch(/parseFloat|toFixed|Intl\./);
});
