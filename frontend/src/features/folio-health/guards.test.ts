import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { expect, it } from "vitest";
const root = resolve("src/features/folio-health");
const files = readdirSync(root).filter(name => /\.tsx?$/.test(name) && !/\.test\.tsx?$/.test(name));
it("has the complete foundation and no banned calls, hex colours or gendered words", () => {
  for (const name of ["types.ts", "api.ts", "folioHealthCopy.ts", "fixtures.ts", "steps.ts"]) expect(files).toContain(name);
  for (const file of files) {
    const text = readFileSync(join(root, file), "utf8");
    expect(text, file).not.toMatch(/parseFloat|toFixed|Intl\.|console\.|\bany\b\s*[:>\[\]]|#[0-9a-f]{3,8}\b/i);
    expect(text, file).not.toMatch(/\b(?:her|his)\b/i);
    const imports = [...text.matchAll(/(?:from\s*|import\s*)["']([^"']+)["']/g)].map(match => match[1]);
    // The established API session reader is the sole cross-feature infrastructure dependency.
    expect(imports.filter(path => /features\//.test(path) || /^\.\.\//.test(path) && !/^\.\.\/\.\.\/lib\//.test(path) && path !== "../auth/session"), file).toEqual([]);
    if (!file.endsWith("fixtures.ts")) expect(text, file).not.toMatch(/from ["']\.\/fixtures["']/);
    for (const button of text.matchAll(/<button\b(?:[^>"']|"[^"]*"|'[^']*')*>/gs)) {
      expect(button[0], file).toMatch(/\bdata-clickable(?:\s|=|>)/);
      expect(button[0], file).toMatch(/\bdata-effect=/);
    }
  }
});
