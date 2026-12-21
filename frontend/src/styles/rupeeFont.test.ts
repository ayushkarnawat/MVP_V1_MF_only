import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const read = (path: string) => readFileSync(resolve("src", path), "utf8");

describe("rupee sign font (21 Dec 2026 QA)", () => {
  it("has four weights limited to U+20B9, each with its file", () => {
    const css = read("styles/rupee-font.css");
    const faces = css.match(/@font-face/g) ?? [];
    expect(faces).toHaveLength(4);
    expect(css.match(/unicode-range: U\+20B9;/g)).toHaveLength(4);
    for (const weight of [400, 500, 600, 700]) {
      expect(css).toContain(`Manrope-${weight}-rupee.woff2`);
      expect(() => readFileSync(resolve("src/styles/fonts", `Manrope-${weight}-rupee.woff2`))).not.toThrow();
      expect(() => readFileSync(resolve("src/print/fonts", `Manrope-${weight}-rupee.woff2`))).not.toThrow();
    }
  });

  it("is listed first in the screen and print font stacks, so only the rupee sign changes", () => {
    const tokens = read("styles/tokens.css");
    expect(tokens).toMatch(/--font-display: "Unifolio Rupee", "DM Sans"/);
    expect(tokens).toMatch(/--font-body: "Unifolio Rupee", "Manrope"/);
    for (const file of ["print/print.css", "print/document/document.css", "print/fund-scores-print.css"]) {
      expect(read(file)).not.toMatch(/font-family: "(Manrope|DM Sans)", sans-serif/);
    }
    expect(read("print/print-fonts.css").match(/"Unifolio Rupee"/g)).toHaveLength(4);
  });
});
