import { useState } from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { VariantToggle, HeldVariantTag, VariantRows } from "./VariantRows";
import type { ListVariant } from "./VariantRows.props";
import { exploreVariantCopy as copy } from "../exploreCopy";
import fixture from "../fixtures/category_funds_variants.json";
import flagsOn from "../fixtures/category_funds_variants_flags_on.json";

const variants = fixture.rows[0].variants as ListVariant[];
const fundName = fixture.rows[0].name;
function Family({ items = variants }: { items?: ListVariant[] }) {
  const [expanded, setExpanded] = useState(false);
  const other = items.find(v => v.held && v.plan !== "direct");
  return <><VariantToggle count={items.length + 1} expanded={expanded} onToggle={() => setExpanded(!expanded)} controlsId="siblings" fundName={fundName} />
    {other?.plan && <HeldVariantTag plan={other.plan} />}
    <table><tbody>{expanded && <VariantRows id="siblings" variants={items} columns={["fund", "ret_1y", "ret_3y", "rank"]} showRank={false} />}</tbody></table></>;
}
function rows(items = variants, showRank = false, columns = ["fund", "ret_1y", "ret_3y", "rank"]) {
  return renderInShell(<table><tbody><VariantRows id="siblings" variants={items} columns={columns} showRank={showRank} /></tbody></table>);
}
it("starts collapsed with a count including the listed fund", () => {
  render(<Family />);
  const toggle = screen.getByTestId("ex-variant-toggle");
  expect(toggle).toHaveTextContent(copy.count.replace("{count}", "4"));
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  expect(toggle).toHaveAccessibleName(copy.show.replace("{count}", "4").replace("{fund}", fundName));
  expect(screen.queryByTestId("ex-variant-row")).toBeNull();
});
it("expands three sibling rows and collapses without moving focus", () => {
  renderInShell(<Family />);
  const toggle = screen.getByTestId("ex-variant-toggle");
  toggle.focus(); fireEvent.click(toggle);
  expect(toggle).toHaveAttribute("aria-expanded", "true");
  expect(toggle).toHaveAccessibleName(copy.hide.replace("{fund}", fundName));
  expect(toggle).toHaveFocus();
  const ids = screen.getAllByTestId("ex-variant-row").map(row => row.id);
  expect(ids).toEqual(["siblings-0", "siblings-1", "siblings-2"]);
  expect(toggle.getAttribute("aria-controls")?.split(/\s+/)).toEqual(ids);
  fireEvent.click(toggle);
  expect(screen.queryByTestId("ex-variant-row")).toBeNull();
});
it("labels the held other plan", () => {
  render(<HeldVariantTag plan="regular" />);
  expect(screen.getByTestId("ex-variant-held")).toHaveTextContent(copy.held.replace("{plan}", copy.regular));
});
it("does not infer a held other plan when only the listed fund is held", () => {
  rows(variants.map(v => ({ ...v, held: false })));
  expect(screen.queryByTestId("ex-variant-held")).toBeNull();
});
it("marks payout reinvest and bonus options but not other", () => {
  const items = ["idcw_payout", "idcw_reinvest", "bonus", "other"].map((option, i) => ({ ...variants[0], scheme_id: String(i), option })) as ListVariant[];
  rows(items);
  expect(screen.getAllByTestId("ex-variant-excludes")).toHaveLength(3);
  for (const chip of screen.getAllByTestId("ex-variant-excludes")) expect(chip).toHaveTextContent(copy.excludes);
  expect(within(screen.getAllByTestId("ex-variant-row")[3]).queryByTestId("ex-variant-excludes")).toBeNull();
});
it("hides rank cells and stored scores when ranks are hidden", () => {
  const { container } = rows();
  expect(screen.queryByTestId("ex-variant-rank")).toBeNull();
  expect(container.querySelector('[data-testid^="ex-score-"], [data-testid^="ex-rank-"]')).toBeNull();
  expect(container).not.toHaveTextContent(copy.ofPlan.replace("{plan}", copy.regular));
  expect(container).not.toHaveTextContent(/\b(?:score|rank)\b/i);
  for (const row of screen.getAllByTestId("ex-variant-row")) expect(within(row).getAllByRole("cell")).toHaveLength(3);
});
it("shows other plan and unranked cells only when ranks are visible", () => {
  rows(flagsOn.rows[0].variants as ListVariant[], true);
  const cells = screen.getAllByTestId("ex-variant-rank");
  expect(cells).toHaveLength(3);
  expect(cells[0]).toHaveTextContent(copy.ofPlan.replace("{plan}", copy.regular));
  expect(cells[1]).toHaveTextContent(copy.unranked);
  expect(cells[2]).toHaveTextContent(copy.unranked);
  expect(screen.getByRole("table")).not.toHaveTextContent(flagsOn.rows[0].score!);
});
it("shows no chip or tag for a single variant", () => {
  const onToggle = vi.fn();
  const { container } = render(<VariantToggle count={1} expanded={false} onToggle={onToggle} controlsId="siblings" fundName={fundName} />);
  expect(container).toBeEmptyDOMElement();
  expect(screen.queryByTestId("ex-variant-held")).toBeNull();
});
it("does not show held by another member annotations", () => {
  const items = variants.map(v => ({ ...v, held_by_other_members: ["Invented member"] }));
  rows(items);
  expect(screen.queryByText("Invented member")).toBeNull();
  expect(screen.queryByTestId("ex-variant-held-note")).toBeNull();
});
it("preserves unknown columns as empty cells and links each sibling", () => {
  rows(variants, false, ["fund", "unknown", "ret_1y", "ret_3y"]);
  for (const [i, row] of screen.getAllByTestId("ex-variant-row").entries()) {
    expect(row.tagName).toBe("TR");
    const cells = within(row).getAllByRole("cell");
    expect(cells).toHaveLength(4); expect(cells[1]).toBeEmptyDOMElement();
    const label = i === 0 ? `${copy.regular} ${copy.growth}` : `${i === 1 ? copy.direct : copy.regular} ${copy.idcwPayout}`;
    const link = within(row).getByRole("link", { name: `${label}, ${variants[i].name}` });
    expect(link).toHaveAttribute("href", `/explore/funds/${variants[i].scheme_id}`);
    expect(within(row).getByTestId("scheme-logo")).toBeVisible();
  }
});
it("owns no X1 switch ids and uses no advice wording", () => {
  const { container } = rows();
  for (const id of ["switch", "plan", "option", "held-note", "unranked-note"]) expect(screen.queryByTestId(`ex-variant-${id}`)).toBeNull();
  expect(container).not.toHaveTextContent(/cheaper|better|recommended/i);
});
