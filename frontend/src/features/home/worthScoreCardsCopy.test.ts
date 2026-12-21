import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { fixture } from "./fixtures";
import type { WorthResponse } from "./types";
import { bandDropHeadline, weakHeadline, worthChip } from "./worthCopy";

it.each([
  ["worth_weak_v2", "90ef38aa63dd70ea430fe2aeb6a838cd673f3bd4bf7f0260e7d3b9f0a8681b2f"],
  ["worth_band_drop", "ce44be859138abb8285ec845ee3bc36fe76c1fbab0618b7645a32cac36fb7d6e"],
])("%s wraps exactly the backend card in the existing Home envelope", (name, hash) => {
  const wrapped = fixture<WorthResponse>(name);
  expect(wrapped.cards).toHaveLength(1);
  const { cards: _cards, ...envelope } = wrapped;
  const { cards: _oldCards, ...original } = fixture<WorthResponse>("worth_three_cards");
  expect(envelope).toEqual(original);
  const backend = resolve(__dirname, `../../../../backend/tests/fixtures/home/${name}.json`);
  if (existsSync(backend)) expect(wrapped.cards[0]).toEqual(JSON.parse(readFileSync(backend, "utf8")));
  // wave-fe-check mirrors frontend only; pin canonical backend JSON there too.
  expect(createHash("sha256").update(JSON.stringify(wrapped.cards[0])).digest("hex")).toBe(hash);
});
it("keeps each approved headline and the new chip marked as approved", () => {
  const source = readFileSync(resolve(__dirname, "worthCopy.ts"), "utf8");
  for (const name of ["weakHeadline", "bandDropHeadline"]) {
    expect(source).toContain(`// Approved by the owner 9 Dec 2026 (decisions.md).\nexport function ${name}`);
  }
  expect(source).toContain('// Approved by the owner 9 Dec 2026 (decisions.md).\n    case "band_drop":\n      return "Band change";');
  expect(weakHeadline("Held")).toBe("Held scores Weak");
  expect(bandDropHeadline("Held")).toBe("Held moved down a band");
  expect(worthChip("band_drop")).toBe("Band change");
});
