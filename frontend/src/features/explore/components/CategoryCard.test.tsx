import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { CategoryCard } from "./CategoryCard";
import type { CategorySummary } from "../types";
import { exploreHomeV3Copy as copy } from "../exploreCopy";
import { formatCategoryAum } from "../categoryFormat";
import { formatPercent } from "@/lib/format";
import data from "../fixtures/categories_groups.json";
const category = data.rows[0] as CategorySummary;

it("selects a category card and shows its API count and AUM", () => {
  const onSelect = vi.fn();
  render(<CategoryCard category={category} selected onSelect={onSelect} />);
  const card = screen.getByTestId("ex-home-tile");
  expect(card).toHaveRole("button"); expect(card).toHaveAttribute("aria-pressed", "true");
  expect(card).toHaveTextContent(category.name);
  expect(card).toHaveTextContent(copy.schemes.replace("{count}", String(category.fund_count)));
  expect(card).toHaveTextContent(copy.aum); expect(card).toHaveTextContent(formatCategoryAum(category.total_aum));
  fireEvent.click(card); expect(onSelect).toHaveBeenCalledExactlyOnceWith(category.key);
});
it.each([2, 0, undefined])("shows a held count only when positive: %s", heldCount => {
  render(<CategoryCard category={category} selected={false} onSelect={vi.fn()} heldCount={heldCount} />);
  if (heldCount) expect(screen.getByTestId("ex-home-tile-held")).toHaveTextContent(copy.held.replace("{count}", String(heldCount)));
  else expect(screen.queryByTestId("ex-home-tile-held")).toBeNull();
});
it("omits the held line when the wire field is absent", () => {
  render(<CategoryCard category={category} selected={false} onSelect={vi.fn()} />);
  expect(screen.queryByTestId("ex-home-tile-held")).toBeNull();
});
it.todo("held_count is adopted in the frontend CategorySummary type (backend now supplies packet gap 1)");
it("shows an unavailable average instead of zero", () => {
  render(<CategoryCard category={data.rows[1] as CategorySummary} selected={false} onSelect={vi.fn()} />);
  expect(screen.getByTestId("ex-home-tile")).toHaveTextContent(`${copy.average} ${formatPercent(null)}`);
});
it("uses the singular scheme label", () => {
  render(<CategoryCard category={{ ...category, fund_count: 1 }} selected={false} onSelect={vi.fn()} />);
  expect(screen.getByTestId("ex-home-tile")).toHaveTextContent(copy.scheme);
});
