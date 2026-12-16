import fs from "node:fs";
import path from "node:path";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import { AddDataMenu } from "./AddDataMenu";
import { FocusLayout } from "./layout/FocusLayout";
import { TestScopeProvider } from "./testing";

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
    <MemoryRouter>
      <TestScopeProvider>
        <AddDataMenu />
      </TestScopeProvider>
    </MemoryRouter>,
  );
  const summary = screen.getByTestId("qf-nav-add-data");
  expect(summary).toHaveClass("list-none");
  expect(summary.querySelector("svg")).toBeNull();

  const focusView = render(
    <MemoryRouter initialEntries={["/import"]}>
      <TestScopeProvider>
        <FocusLayout />
      </TestScopeProvider>
    </MemoryRouter>,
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
