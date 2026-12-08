import { cleanup, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import { exploreHoldingsTrackerCopy as copy } from "../exploreCopy";
import golden from "../fixtures/holdings_changes.json";
import { holdingsChangesSchema } from "../types";
import type { HoldingChangeRow, HoldingsChanges } from "../types";
import { ChangeBadge } from "./ChangeBadge";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function row(kind: HoldingChangeRow["kind"], wasName: string | null = null) {
  const value = structuredClone(golden) as HoldingsChanges;
  value.rows[0].kind = kind; value.rows[0].was_name = wasName;
  return (checked(holdingsChangesSchema, value) as HoldingsChanges).rows[0];
}
it("B1 names all eight kinds and includes the old name for a rename", () => {
  for (const kind of Object.keys(copy.badge) as HoldingChangeRow["kind"][]) {
    const value = row(kind);
    renderInShell(<ChangeBadge kind={value.kind} wasName={value.was_name} />);
    expect(screen.getByTestId("ex-track-badge")).toHaveAttribute("data-kind", kind);
    expect(screen.getByTestId("ex-track-badge").textContent).toBe(copy.badge[kind]); cleanup();
  }
  const value = row("renamed", "Old Name Ltd");
  renderInShell(<ChangeBadge kind={value.kind} wasName={value.was_name} />);
  expect(screen.getByTestId("ex-track-badge").textContent).toBe(fill(copy.badgeRenamed, { was: value.was_name! }));
});
it("B2 carries an arrow for both directions so colour is never the only cue", () => {
  for (const [kind, arrow] of [["increased", "▲"], ["decreased", "▼"]] as const) {
    const value = row(kind);
    renderInShell(<ChangeBadge kind={value.kind} wasName={value.was_name} />);
    expect(screen.getByTestId("ex-track-badge").textContent?.startsWith(arrow)).toBe(true);
    screen.getByTestId("ex-track-badge").querySelectorAll("[data-tone]").forEach(el => expect(el.textContent).toMatch(/[+\-▲▼=≠]/));
    cleanup();
  }
});
