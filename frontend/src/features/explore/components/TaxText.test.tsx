import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { formatDate } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import golden from "../fixtures/scheme_details.json";
import { schemeDetailsSchema } from "../types";
import { exploreSchemeFactsCopy as copy } from "../exploreCopy";
import { TaxText } from "./TaxText";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function mount(value: unknown = structuredClone(golden)) {
  const data = checked(schemeDetailsSchema, value);
  return renderInShell(<TaxText tax={data.tax} />);
}
it("T1 shows equity holding periods, general treatments and the rule table's effective date", () => {
  mount(); const card = screen.getByTestId("ex-facts-tax");
  expect(within(card).getByText(copy.taxTitle)).toBeInTheDocument(); expect(within(card).getByText(copy.taxSub)).toBeInTheDocument();
  for (const name of Object.values(copy.taxColumns)) expect(within(card).getByRole("columnheader", { name: (n: string) => n === name })).toBeInTheDocument();
  expect(within(card).getAllByTestId("ex-facts-tax-row").map(row => within(row).getAllByRole("cell").map(cell => cell.textContent))).toEqual([
    [fill(copy.heldUpTo, { n: golden.tax.long_term_after_months }), copy.shortTerm],
    [fill(copy.heldOver, { n: golden.tax.long_term_after_months }), copy.longTerm],
  ]);
  expect(screen.getByTestId("ex-facts-tax-disclaimer").textContent).toBe(fill(copy.taxDisclaimer, { date: formatDate(golden.tax.effective_from) }));
  expect(card).not.toHaveTextContent(/\b(score|rank)\b/i); expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("T2 shows neither tax rates nor section numbers", () => {
  mount(); const card = screen.getByTestId("ex-facts-tax");
  expect(card).not.toHaveTextContent(/\d+(\.\d+)?\s?%/);
  expect(card).not.toHaveTextContent(/\bsection\s*\d/i);
  for (const section of [golden.tax.stcg_section, golden.tax.ltcg_section]) expect(card).not.toHaveTextContent(new RegExp(`\\b${section}\\b`));
});
it("T3 shows one slab-based treatment while retaining the dated disclaimer", () => {
  const value = structuredClone(golden); Object.assign(value.tax, { slab_based: true, long_term_after_months: null }); mount(value);
  const rows = screen.getAllByTestId("ex-facts-tax-row"); expect(rows).toHaveLength(1); expect(rows[0].textContent).toBe(copy.slabBased);
  expect(screen.getByTestId("ex-facts-tax-disclaimer").textContent).toBe(fill(copy.taxDisclaimer, { date: formatDate(golden.tax.effective_from) }));
  expect(screen.queryByText(copy.shortTerm)).not.toBeInTheDocument(); expect(screen.queryByText(copy.longTerm)).not.toBeInTheDocument();
});
it("T4 explains a missing tax rule", () => {
  const value = checked(schemeDetailsSchema, structuredClone(golden)); value.tax = { status: "unavailable", reason: "no_tax_rule" }; mount(value);
  expect(screen.getByTestId("ex-facts-tax-unavailable").textContent).toBe(copy.taxUnavailable); expect(screen.queryByTestId("ex-facts-tax-row")).not.toBeInTheDocument();
});
it("T5 gives general information without advice", () => {
  mount(); expect(screen.getByTestId("ex-facts-tax")).not.toHaveTextContent(/\b(should|save tax|best|recommend\w*)\b/i);
});
