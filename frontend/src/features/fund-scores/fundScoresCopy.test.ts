import { existsSync, readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { createElement, type ComponentType } from "react";
import { cleanup, render } from "@testing-library/react";
import * as ts from "typescript";
import { afterEach, expect, it } from "vitest";
import { exploreScoreCardCopy } from "../explore/exploreCopy";
import fixture from "./fixtures/fund_scores.json";
import hidden from "./fixtures/fund_scores_hidden.json";
import { changeText, countLine, flagChips, fundScoresColumns, fundScoresCopy, rankText } from "./fundScoresLogic";
import type { FundScoresGroupProps } from "../mutual-funds/other/FundScoresGroup.props";
import type { FundScoresPayload } from "./types";

afterEach(cleanup);
const loaders = import.meta.glob([
  "../mutual-funds/other/FundScoresGroup.tsx",
  "../../mobile/features/analytics/MobileFundScores.tsx",
  "../../print/FundScoresPage.tsx",
]);
const targets = [
  ["../mutual-funds/other/FundScoresGroup.tsx", "FundScoresGroup"],
  ["../../mobile/features/analytics/MobileFundScores.tsx", "MobileFundScores"],
  ["../../print/FundScoresPage.tsx", "FundScoresPage"],
] as const;
function strings(value: unknown): string[] {
  if (typeof value === "string") return [value];
  return value && typeof value === "object" ? Object.values(value).flatMap(strings) : [];
}

it("keeps the two new headings and all six reasons in their approved registries", () => {
  expect(fundScoresCopy).toEqual({ groupTitle: "Fund scores", mobileHeading: "Your funds’ scores" });
  expect(Object.keys(exploreScoreCardCopy.notScored).sort()).toEqual(["data_missing", "history_under_3_years", "no_published_score", "out_of_scope", "plan_unknown", "small_group"]);
});
// The check runner mirrors frontend only. Hashes are from the backend goldens.
it.each([
  ["fund_scores", "8fcdaab2f8f5d7af18d4e51fa4caaf24eeadda4b6574806ab3f8be7e32adfc8b"],
  ["fund_scores_hidden", "9976056af93ea1b79462304357699e350503b1cca4db12218829be1ca8b78aa4"],
])("%s is a byte copy of its backend golden", (name, hash) => {
  expect(createHash("sha256").update(readFileSync(resolve(__dirname, `fixtures/${name}.json`))).digest("hex")).toBe(hash);
});
it.each(targets)("%s renders only approved copy and payload values", async (path, name) => {
  // Missing components are covered by their intentionally red suites, not this guard.
  const load = loaders[path];
  if (!load) return;
  const module = await load() as Record<string, ComponentType<FundScoresGroupProps>>;
  const data = fixture as FundScoresPayload;
  const allowed = new Set([
    ...strings(fundScoresCopy), ...strings(exploreScoreCardCopy), ...fundScoresColumns,
    ...strings(data.rows), countLine(data.counts), "—",
    ...data.rows.flatMap(row => [rankText(row), `Rank ${rankText(row)}`, changeText(row), ...flagChips(row), row.score?.replace(/\.0$/, "") ?? "—"]),
  ]);
  const view = render(createElement(module[name], { data, onOpenFund: () => {} }));
  const walker = document.createTreeWalker(view.container, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent?.trim();
    if (text && !node.parentElement?.closest("style,script")) expect(allowed.has(text), `Unapproved text: ${text}`).toBe(true);
  }
});
it.each(targets)("%s has no literal user-visible copy", (path) => {
  const file = resolve(__dirname, path);
  if (!existsSync(file)) return;
  const source = ts.createSourceFile(file, readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const visit = (node: ts.Node) => {
    if (ts.isJsxText(node)) expect(node.text.trim(), "Use a copy registry or payload field").toBe("");
    if (ts.isJsxExpression(node) && node.expression && (ts.isStringLiteral(node.expression) || ts.isNoSubstitutionTemplateLiteral(node.expression))) {
      expect(node.expression.text.replace(/[\s—−+·]/g, "")).toBe("");
    }
    if (ts.isJsxAttribute(node) && /^(aria-label|title|placeholder)$/.test(node.name.getText(source))) {
      expect(node.initializer && ts.isStringLiteral(node.initializer), "Visible attributes must use shared copy or payload").toBe(false);
    }
    ts.forEachChild(node, visit);
  };
  visit(source);
});
it("hidden fixture contains only the unavailable contract", () => {
  expect(hidden).toEqual({ status: "unavailable", reason: "score_off" });
});
