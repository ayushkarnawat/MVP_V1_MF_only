import { expect, it } from "vitest";
import { existsSync } from "node:fs";
import { vaultTutorials } from "./vaultTutorials";

it("uses the approved media timings in production, independently of fixtures", () => {
  expect(vaultTutorials.cams.duration).toBe(53);
  expect(vaultTutorials.cams.chapters.map(c => c.seconds)).toEqual([3.3, 10.8, 30.6, 43.1]);
  expect(vaultTutorials.gmail.duration).toBe(41);
  expect(vaultTutorials.gmail.chapters.map(c => c.seconds)).toEqual([2.9, 9.8, 23, 36.1]);
  for (const tutorial of Object.values(vaultTutorials)) {
    expect(existsSync(`public${tutorial.video}`)).toBe(true);
    expect(existsSync(`public${tutorial.poster}`)).toBe(true);
    expect(tutorial.current_time).toBe(0);
  }
});
