import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { formatDate } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import golden from "../fixtures/risk.json";
import { riskSchema } from "../types";
import { formatRatio } from "../exploreFormat";
import { exploreRiskCopy as copy, exploreTermTipCopy } from "../exploreCopy";
import { exploreTerms } from "../exploreTerms";
import { ValuationCard } from "./ValuationCard";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function mount(value: unknown = structuredClone(golden)) {
  const data = checked(riskSchema, value);
  if (data.status !== "ready") throw new Error("Expected ready risk");
  return renderInShell(<ValuationCard valuation={data.valuation} />);
}
it("V1 shows dated valuation rows, exact term tips, peer count and the missing index P/B", async () => {
  mount();
  const card = screen.getByTestId("ex-risk-valuation");
  expect(within(card).getByText(copy.valuationTitle)).toBeInTheDocument();
  expect(within(card).getByText(fill(copy.valuationSub, { date: formatDate(golden.valuation.as_of) }))).toBeInTheDocument();
  for (const name of Object.values(copy.valuationColumns)) expect(within(card).getByRole("columnheader", { name: (n: string) => n === name })).toBeInTheDocument();
  const rows = within(card).getAllByTestId("ex-risk-valuation-row");
  expect(rows.map(row => row.dataset.key)).toEqual(["pe", "pb"]);
  for (const [index, key] of (["pe", "pb"] as const).entries()) {
    const label = within(rows[index]).getByText(copy.valuationRows[key]);
    const tip = within(rows[index]).getByTestId("ex-risk-term");
    expect(tip).toHaveAttribute("data-term", key);
    expect(label.compareDocumentPosition(tip) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(within(rows[index]).getAllByRole("cell").slice(-3).map(cell => cell.textContent)).toEqual([
      formatRatio(golden.valuation.fund[key].value, 1), formatRatio(golden.valuation.category[key], 1),
      key === "pe" ? formatRatio(golden.valuation.benchmark.pe, 1) : "—",
    ]);
    fireEvent.click(within(rows[index]).getByRole("button", { name: (n: string) => n === fill(exploreTermTipCopy.open, { label: copy.valuationRows[key] }) }));
    expect(within(await screen.findByRole("dialog")).getAllByText(exploreTerms[key])).toHaveLength(1);
    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  }
  expect(screen.getByTestId("ex-risk-valuation-note").textContent).toBe(fill(copy.categoryFunds, { n: golden.valuation.category.funds }));
  expect(card).not.toHaveTextContent(/\b(score|rank)\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("V2 explains a missing fund P/E and shows a dash", () => {
  const value = structuredClone(golden);
  const data = checked(riskSchema, value);
  if (data.status !== "ready") throw new Error("Expected ready risk");
  data.valuation.fund.pe.value = null; mount(data);
  expect(within(screen.getAllByTestId("ex-risk-valuation-row")[0]).getAllByRole("cell").slice(-3)[0].textContent).toBe("—");
  expect(screen.getByText(copy.fundPeMissing)).toBeInTheDocument();
});
it("V3 explains a missing index P/E and shows a dash", () => {
  const value = structuredClone(golden);
  Object.assign(value.valuation.benchmark, { pe: null, reason: "no_index_pe" }); mount(value);
  expect(within(screen.getAllByTestId("ex-risk-valuation-row")[0]).getAllByRole("cell").at(-1)?.textContent).toBe("—");
  expect(screen.getByText(copy.noIndexPe)).toBeInTheDocument();
});
