import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import * as copy from "./xrayCopy";
import * as fixtures from "./fixtures/xrayFixtures";

it("keeps mockup copy, true minus and curly apostrophes verbatim", () => {
  expect(copy.switchFundByFund).toBe("Fund by fund");
  expect(copy.switchExposure).toBe("Your exposure");
  expect(copy.cardExited).toBe("−{n} exited");
  expect(copy.sectorSub).toBe("Each cell is the change from the month before, in %");
  expect(copy.banner).toBe("Your {stock} exposure across your top 3 funds {direction} from {a} to {b} of your portfolio because of this change (your {value} in {fund} × its {w} weight).");
  expect(copy.cardShareMember).toBe("{value} · {pct}% of {name}’s MFs");
  expect(copy.heroMember).toBe("{name}’s top 3 funds made {n} changes. For {name}, {moves}.");
  expect(copy.unavailableTitle).toBe("{fund}’s holdings aren’t available yet");
  expect(copy.standardLine).toBe("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.");
});

it("ships no illustrative disclaimer, pp unit or emoji", () => {
  for (const value of Object.values(copy)) expect(value).not.toMatch(/Illustrative data|\b(?:pp|her|his)\b|percentage points|across all funds|\p{Extended_Pictographic}/u);
});

it("keeps thresholds and numeric API values as decimal strings in every loaded state", () => {
  for (const [name, fixture] of Object.entries(fixtures)) {
    if (name === "fxLoading") continue;
    expect(fixture).toHaveProperty("thresholds", { change_pct: "0.25", highlight_pct: "1", highlight_sector_pct: "2", exposure_pct: "0.1" });
    expect(JSON.stringify(fixture)).not.toMatch(/"(?:value|share_pct|delta|weight|before|after)":-?\d/);
  }
});

it("uses decimal helpers and fixed month labels without banned numeric calls", () => {
  const source = readFileSync(resolve("src/features/mutual-funds/xray/xrayLogic.ts"), "utf8");
  expect(source).toContain("lib/decimal");
  expect(source).not.toMatch(/parseFloat|toFixed|Intl\./);
});
