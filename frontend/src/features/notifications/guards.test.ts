import { readdirSync, readFileSync } from "fs";
import { join, resolve } from "path";
import { describe, expect, it } from "vitest";

const ROOT = resolve("src/features/notifications");
function sources(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const path = join(dir, entry.name);
    return entry.isDirectory() ? sources(path) : /\.tsx?$/.test(entry.name) && !/\.test\.tsx?$/.test(entry.name) ? [path] : [];
  });
}
const files = sources(ROOT);
describe("notification source guards", () => {
  it("scans all foundation modules", () => {
    for (const name of ["api.ts", "types.ts", "notificationsCopy.ts", "fixtures.ts", "timeLabel.ts", "useNotifications.ts"]) {
      expect(files).toContain(join(ROOT, name));
    }
  });
  it("has no banned numeric formatting calls", () => {
    expect(files.filter(file => /parseFloat|toFixed|Intl\./.test(readFileSync(file, "utf8")))).toEqual([]);
  });
  it("gives every button its clickable and effect hooks", () => {
    for (const file of files) {
      for (const button of readFileSync(file, "utf8").matchAll(/<button\b(?:[^>"']|"[^"]*"|'[^']*')*>/gs)) {
        expect(button[0], file).toMatch(/\bdata-clickable(?:\s|=|>)/);
        expect(button[0], file).toMatch(/\bdata-effect=/);
      }
    }
  });
});
