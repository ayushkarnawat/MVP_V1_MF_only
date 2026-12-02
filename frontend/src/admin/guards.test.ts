import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { expect, it } from "vitest";

const root = resolve("src/admin");
function sources(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const file = join(dir, entry.name);
    return entry.isDirectory() ? sources(file) : /\.(tsx?|css)$/.test(file) && !/\.test\.tsx?$/.test(file) ? [file] : [];
  });
}
const files = sources(root);
const read = (file: string) => readFileSync(file, "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|\s)\/\/.*$/gm, "$1");
const rel = (file: string) => relative(root, file).replaceAll("\\", "/");
it("scans the admin foundation", () => expect(files).toContain(join(root, "lib/adminApi.ts")));
it.each([
  ["parseFloat", /\bparseFloat\b/], ["toFixed", /\.toFixed\b/], ["Intl", /\bIntl\s*\./],
  ["console", /\bconsole\s*\./], ["any", /\bany\b/],
  ["raw colours", /#[0-9a-fA-F]{3,8}\b|\brgba?\s*\(|\bhsla?\s*\(/],
])("admin has no %s", (label, pattern) => expect(files.filter(file => !(label === "any" && /(?:Copy\.ts$|(?:^|[\\/])fixtures\.ts$)/.test(file)) && pattern.test(read(file))).map(rel)).toEqual([]));
it("uses only the approved colour token families", () => {
  const tokens = files.flatMap(file => [...read(file).matchAll(/var\(\s*(--[\w-]+)/g)].map(match => match[1]))
    .filter(token => !/^--(?:font-|motion-|radius-|space-|z-)/.test(token));
  expect(tokens.filter(token => !/^--(?:ui-|shell-|pos|neg|warn|info-|c[1-7]$|shadow-(?:sm|md)$)/.test(token))).toEqual([]);
});
it("every button carries data-clickable and data-effect", () => {
  const violations = files.flatMap(file => [...read(file).matchAll(/<button\b[\s\S]*?>/g)]
    .filter(([tag]) => !/\bdata-clickable(?:\s|=|>)/.test(tag) || !/\bdata-effect\s*=/.test(tag)).map(() => rel(file)));
  expect(violations).toEqual([]);
});
it("isolates admin and keeps features from importing other features", () => {
  const violations: string[] = [];
  for (const file of sources(resolve("src")).filter(file => /\.tsx?$/.test(file))) {
    for (const match of read(file).matchAll(/(?:from\s*|import\s*\(\s*|import\s*)["']([^"']+)["']/g)) {
      const spec = match[1];
      if (!spec.startsWith(".") && !spec.startsWith("@/")) continue;
      const target = spec.startsWith("@/") ? resolve("src", spec.slice(2)) : resolve(dirname(file), spec);
      const sourcePath = relative(resolve("src"), file).replaceAll("\\", "/");
      const targetPath = relative(resolve("src"), target).replaceAll("\\", "/");
      if (sourcePath.startsWith("admin/")) {
        if (targetPath.startsWith("features/")) violations.push(sourcePath);
        const sourceFeature = sourcePath.match(/^admin\/features\/([^/]+)/)?.[1];
        const targetFeature = targetPath.match(/^admin\/features\/([^/]+)/)?.[1];
        if (sourceFeature && targetFeature && sourceFeature !== targetFeature) violations.push(sourcePath);
      } else if (targetPath.startsWith("admin/") && sourcePath !== "main.tsx") violations.push(sourcePath);
    }
  }
  expect(violations).toEqual([]);
});
