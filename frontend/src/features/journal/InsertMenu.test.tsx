import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { NoteEditor } from "./NoteEditor";
import { ALPHA_NOTE, INSERT_MENU, MENTION_ITEMS } from "./fixtures";
afterEach(cleanup);
function editor() {
  render(<NoteEditor note={ALPHA_NOTE} onChange={vi.fn()} onType={vi.fn()} onHistory={vi.fn()} saveState="saved" mentions={MENTION_ITEMS} />);
  const body = screen.getByRole("textbox", { name: "Note body" }); body.focus(); return body;
}
it("slash opens state 9's seven insert rows in order", () => {
  const body = editor();
  fireEvent.keyDown(body, { key: "/" });
  const menu = screen.getByTestId("mf-02-insert-menu");
  expect(menu).toHaveTextContent("INSERT");
  expect(menu).toHaveTextContent("Type to filter…");
  const rows = within(menu).getAllByTestId("mf-02-insert-row");
  expect(rows).toHaveLength(7);
  rows.forEach((row, i) => { expect(row).toHaveTextContent(INSERT_MENU[i].label); if (INSERT_MENU[i].hint) expect(row).toHaveTextContent(INSERT_MENU[i].hint); });
});
it("at-sign lists fund, member and contact mentions", () => {
  const body = editor(); fireEvent.keyDown(body, { key: "@" });
  const list = screen.getByTestId("mf-02-mention-list");
  for (const item of MENTION_ITEMS) expect(within(list).getByText(item.label, { exact: true })).toBeVisible();
});
