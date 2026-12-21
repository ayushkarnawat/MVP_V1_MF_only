import fs from "node:fs";
import path from "node:path";
import { createElement } from "react";
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import { HoldingsViewSwitch } from "../features/mutual-funds/holdings/HoldingsViewSwitch";
import { AddDataMenu } from "./AddDataMenu";
import { InvestmentsClassRows } from "./InvestmentsClassRows";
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

function findPermanentNewBadgeOffenders(relPath: string, content: string): string[] {
  const offenders: string[] = [];
  if (/\bnewTag\b/.test(content)) offenders.push(`${relPath}: newTag`);
  if (/\brows\.new\b/.test(content)) offenders.push(`${relPath}: rows.new`);

  const copyBadgeRe = /\b(?:badge|newChip|new)\s*:\s*["']New["']/gi;
  for (const match of content.matchAll(copyBadgeRe)) {
    // A holding-change badge ("increased / decreased / new") describes one disclosure, not a permanent feature badge.
    if (/increased\s*:/.test(content.slice(Math.max(0, (match.index ?? 0) - 120), match.index))) continue;
    offenders.push(`${relPath}: ${match[0]}`);
  }

  // Date-gated badge components (e.g. NewBadge with newUntil) are excluded.
  if (!/\bnewUntil\b/.test(content)) {
    const jsxNewRe = />(\s*New\s*)</gi;
    for (const match of content.matchAll(jsxNewRe)) {
      offenders.push(`${relPath}: JSX>${match[1].trim()}<`);
    }
  }
  return offenders;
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
    offenders.push(...findPermanentNewBadgeOffenders(path.relative(srcRoot, file), content));
  }

  expect(offenders).toEqual([]);
});

it("profile_nav_has_no_new_badge", () => {
  const profileLib = path.resolve(__dirname, "../features/profile-v2/lib");
  const files = walkSourceFiles(profileLib);
  const offenders: string[] = [];

  for (const file of files) {
    const content = fs.readFileSync(file, "utf8");
    if (/badge\s*:\s*["']New["']/i.test(content)) {
      offenders.push(path.relative(profileLib, file));
    }
  }

  expect(offenders).toEqual([]);
});

it("gold_row_has_no_new_badge", () => {
  render(
    createElement(
      MemoryRouter,
      null,
      createElement(
        "table",
        null,
        createElement(
          "tbody",
          null,
          createElement(InvestmentsClassRows, {
            rows: [{ key: "gold", value: "100000", share: "10", invested: "90000", gain: "10000", xirr: "12.0" }],
          }),
        ),
      ),
    ),
  );
  expect(screen.queryByText(/\bnew\b/i)).not.toBeInTheDocument();
});

it("xray_switch_has_no_new_tag", () => {
  render(
    createElement(HoldingsViewSwitch, {
      view: "by-fund",
      onViewChange: () => {},
    }),
  );
  expect(screen.queryByText(/\bnew\b/i)).not.toBeInTheDocument();
});

it("guard_fails_when_a_permanent_badge_string_is_added", () => {
  const tempFixture = `
    export const copy = { badge: "New", newTag: "New" };
    export function Bad() { return <span>New</span>; }
    const x = rows.new;
  `;
  const offenders = findPermanentNewBadgeOffenders("fixture.tsx", tempFixture);
  expect(offenders.length).toBeGreaterThanOrEqual(4);
  expect(offenders.some(o => o.includes("newTag"))).toBe(true);
  expect(offenders.some(o => o.includes("rows.new"))).toBe(true);
});
