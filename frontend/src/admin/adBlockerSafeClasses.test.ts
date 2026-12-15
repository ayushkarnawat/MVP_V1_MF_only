import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

// fix/admin-rc7: every admin class used to start with "ad-". Ad blockers (uBlock Origin, AdBlock Plus,
// Brave Shields, AdGuard) apply EasyList's generic rules on every site, and EasyList hides .ad-sidebar,
// .ad-main, .ad-content, .ad-card, .ad-btn, .ad-table, .ad-hint and .ad-ban. With a blocker on, the side
// menu, the buttons, the tables and the cards of the admin site simply disappeared. The prefix is now
// "ufa-"; this test keeps ad-like names out of the admin's classes and ids for good.
const ROOT = dirname(fileURLToPath(import.meta.url));

function files(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "fixtures" ? [] : files(path);
    return /\.(css|tsx?)$/.test(entry.name) && !/\.test\.tsx?$/.test(entry.name) ? [path] : [];
  });
}

// Class or id tokens a generic cosmetic filter is likely to match: ad-, ads-, ad_, advert…, sponsor….
const AD_LIKE = /(?:^|[\s"'`.#])((?:ad|ads|advert\w*|sponsor\w*)[-_][A-Za-z0-9_-]*)/g;

it("no admin class or id name starts with an ad-blocker trigger such as ad-", () => {
  const all = files(ROOT);
  expect(all.length).toBeGreaterThan(50);
  const offenders: string[] = [];
  for (const file of all) {
    for (const match of readFileSync(file, "utf8").matchAll(AD_LIKE)) offenders.push(`${relative(ROOT, file)}: ${match[1]}`);
  }
  expect(offenders).toEqual([]);
});

it("the shell's own classes are the renamed ones", () => {
  const css = readFileSync(join(ROOT, "shell", "adminShell.css"), "utf8");
  for (const name of [".ufa-shell", ".ufa-sidebar", ".ufa-main", ".ufa-content", ".ufa-topbar"]) {
    expect(css).toContain(name);
  }
});
