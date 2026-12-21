import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { CategoryGroupTabs } from "./CategoryGroupTabs";
import { exploreHomeV3Copy as copy } from "../exploreCopy";
import data from "../fixtures/categories_groups.json";

it("shows the seven API groups with the selected chip pressed", () => {
  render(<CategoryGroupTabs groups={data.groups} value={data.groups[0].key} onChange={vi.fn()} />);
  const group = screen.getByRole("group", { name: copy.groups });
  const buttons = within(group).getAllByRole("button");
  expect(buttons.map(b => b.textContent)).toEqual(data.groups.map(g => g.name));
  expect(buttons).toHaveLength(7);
  for (const [i, button] of buttons.entries()) expect(button).toHaveAttribute("aria-pressed", String(i === 0));
});
it("switches a group using its API key", () => {
  const onChange = vi.fn();
  render(<CategoryGroupTabs groups={data.groups} value="equity" onChange={onChange} />);
  const debt = data.groups.find(g => g.key === "debt")!;
  fireEvent.click(screen.getByRole("button", { name: debt.name }));
  expect(onChange).toHaveBeenCalledExactlyOnceWith(debt.key);
});
