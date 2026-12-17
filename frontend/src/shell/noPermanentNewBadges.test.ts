import fs from "node:fs";
import path from "node:path";
import { createElement } from "react";
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import { AddDataMenu } from "./AddDataMenu";
import { FocusLayout } from "./layout/FocusLayout";
import { TestScopeProvider } from "./testing";

afterEach(cleanup);

function walkSourceFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === "node_modules" || entry.name === "fixtures" || entry.name === "__tests__") continue;
      out.push(...walkSourceFiles(full));
    } else if (/\.(ts|tsx)$/.test(entry.name) && !/\.test\.(ts|tsx)$/.test(entry.name)) {
      out.push(full);
    }
  }
  return out;
}

it("no_back_arrow_left_of_add_data", () => {
  render(
    createElement(
      MemoryRouter,
      null,
      createElement(TestScopeProvider, null, createElement(AddDataMenu)),
    ),
  );
  const summary = screen.getByTestId("qf-nav-add-data");
  expect(summary).toHaveClass("list-none");
  expect(summary.querySelector("svg")).toBeNull();

  const focusView = render(
    createElement(
      MemoryRouter,
      { initialEntries: ["/import"] },
      createElement(TestScopeProvider, null, createElement(FocusLayout)),
    ),
  );
  const backLink = focusView.getByRole("link", { name: "Back" });
  expect(backLink.querySelector("svg")).toBeNull();
});

it("no_new_badge_without_new_until_date", () => {
  const srcRoot = path.resolve(__dirname, "..");
  const files = walkSourceFiles(srcRoot);
  const offenders: string[] = [];

  for (const file of files) {
    const content = fs.readFileSync(file, "utf8");
    const matches = content.matchAll(/<NewBadge\b([^>]*)\/?>/g);
    for (const match of matches) {
      if (!/\bnewUntil\s*=/.test(match[1])) {
        offenders.push(`${path.relative(srcRoot, file)}: ${match[0]}`);
      }
    }
  }

  expect(offenders).toEqual([]);
});

it("profile_nav_has_no_new_badge", () => {
  const profileLib = path.resolve(__dirname, "../features/profile-v2/lib");
  const files = walkSourceFiles(profileLib);
  const offenders: string[] = [];

  for (const file of files) {
    const content = fs.readFileSync(file, "utf8");
    if (/badge\s*:\s*["']New["']/.test(content)) {
      offenders.push(path.relative(profileLib, file));
    }
  }

  expect(offenders).toEqual([]);
});
