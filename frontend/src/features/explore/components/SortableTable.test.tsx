import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import golden from "../fixtures/category_funds.json";
import { SortableTable, type SortableColumn } from "./SortableTable";

const rows = [{ id: "b", name: "Beta", value: "2" }, { id: "a", name: "Alpha", value: "1" }];
type Row = typeof rows[number];
const columns: SortableColumn<Row>[] = [
  { key: "name", label: "Name", render: row => row.name, sortable: true, firstDir: "asc" },
  { key: "value", label: "Value", render: row => row.value, sortable: true, align: "end" },
  { key: "id", label: "ID", render: row => row.id },
];
const props = { columns, rows, sort: null, onSort: vi.fn(), rowKey: (row: Row) => row.id };

it("keeps the supplied row order even when the requested sort disagrees", () => {
  render(<SortableTable {...props} sort={{ key: "name", dir: "asc" }} />);
  expect(screen.getAllByRole("row").slice(1).map(row => within(row).getAllByRole("cell")[0].textContent)).toEqual(["Beta", "Alpha"]);
});

it("renders a named table with scoped headers and stable row ids", () => {
  render(<SortableTable {...props} ariaLabel="Funds" />);
  expect(screen.getByRole("table", { name: "Funds" })).toBe(screen.getByTestId("ex-table"));
  for (const header of screen.getAllByRole("columnheader")) expect(header).toHaveAttribute("scope", "col");
  for (const row of rows) expect(screen.getByTestId(`ex-table-row-${row.id}`).tagName).toBe("TR");
});

it("exposes sort direction only on sortable headers", () => {
  const view = render(<SortableTable {...props} sort={{ key: "name", dir: "asc" }} />);
  expect(screen.getByRole("columnheader", { name: "Name" })).toHaveAttribute("aria-sort", "ascending");
  expect(screen.getByRole("columnheader", { name: "Value" })).toHaveAttribute("aria-sort", "none");
  const plain = screen.getByRole("columnheader", { name: "ID" });
  expect(plain).not.toHaveAttribute("aria-sort");
  expect(within(plain).queryByRole("button")).not.toBeInTheDocument();
  view.rerender(<SortableTable {...props} sort={{ key: "name", dir: "desc" }} />);
  expect(screen.getByRole("columnheader", { name: "Name" })).toHaveAttribute("aria-sort", "descending");
});

it("requests the first direction for inactive columns and flips the active direction", () => {
  const onSort = vi.fn();
  const view = render(<SortableTable {...props} onSort={onSort} />);
  fireEvent.click(screen.getByTestId("ex-table-sort-name"));
  expect(onSort).toHaveBeenLastCalledWith({ key: "name", dir: "asc" });
  fireEvent.click(screen.getByRole("button", { name: /^Value$/ }));
  expect(onSort).toHaveBeenLastCalledWith({ key: "value", dir: "desc" });
  for (const [dir, next] of [["asc", "desc"], ["desc", "asc"]] as const) {
    view.rerender(<SortableTable {...props} onSort={onSort} sort={{ key: "value", dir }} />);
    fireEvent.click(screen.getByTestId("ex-table-sort-value"));
    expect(onSort).toHaveBeenLastCalledWith({ key: "value", dir: next });
  }
  expect(screen.getByTestId("ex-table-sort-name")).toHaveAccessibleName("Name");
});

it("uses reachable native buttons for keyboard header activation", () => {
  render(<SortableTable {...props} />);
  // No user-event dependency: native buttons supply Enter/Space activation; assert focusability instead.
  for (const button of screen.getAllByRole("button")) {
    expect(button.tagName).toBe("BUTTON");
    expect(button).toHaveAttribute("type", "button");
    expect(button.tabIndex).not.toBe(-1);
    button.focus();
    expect(document.activeElement).toBe(button);
  }
});

it("keeps headers and one spanning empty cell without inventing copy", () => {
  const view = render(<SortableTable {...props} rows={[]} empty={<span>Custom empty</span>} />);
  expect(screen.getAllByRole("columnheader")).toHaveLength(columns.length);
  const empty = screen.getByTestId("ex-table-empty");
  expect(empty.tagName).toBe("TR");
  expect(within(empty).getAllByRole("cell")).toHaveLength(1);
  expect(within(empty).getByRole("cell")).toHaveAttribute("colspan", String(columns.length));
  expect(empty).toHaveTextContent("Custom empty");
  view.rerender(<SortableTable {...props} rows={[]} />);
  expect(screen.getByTestId("ex-table-empty").textContent).toBe("");
});

it("renders golden fund rows and decimal strings in golden order", () => {
  const keys = ["name", "ret_1y", "ret_3y", "aum"] as const;
  render(<SortableTable columns={keys.map(key => ({ key, label: key, render: (row: (typeof golden.rows)[number]) => row[key] }))}
    rows={golden.rows} rowKey={(row: (typeof golden.rows)[number]) => row.scheme_id} sort={null} onSort={vi.fn()} />);
  expect(screen.getAllByRole("row").slice(1).map(row => within(row).getAllByRole("cell").map(cell => cell.textContent)))
    .toEqual(golden.rows.map(row => keys.map(key => row[key])));
  expect(golden.rows).toHaveLength(2);
});

it("uses an optional column testId on its header cell and keeps the default ids otherwise", () => {
  const withIds: SortableColumn<Row>[] = [{ ...columns[0], testId: "ex-cat-col-name" }, columns[1], { ...columns[2], testId: "ex-cat-col-id" }];
  render(<SortableTable {...props} columns={withIds} />);
  expect(screen.getByTestId("ex-cat-col-name")).toBe(screen.getByRole("columnheader", { name: "Name" }));
  expect(within(screen.getByTestId("ex-cat-col-name")).getByTestId("ex-table-sort-name").tagName).toBe("BUTTON");
  expect(screen.getByTestId("ex-cat-col-id")).toBe(screen.getByRole("columnheader", { name: "ID" }));
  expect(screen.getByRole("columnheader", { name: "Value" })).not.toHaveAttribute("data-testid");
});

it("uses an optional rowTestId string for every body row", () => {
  render(<SortableTable {...props} rowTestId="ex-stock-row" />);
  expect(screen.getAllByTestId("ex-stock-row").map(row => within(row).getAllByRole("cell")[0].textContent)).toEqual(["Beta", "Alpha"]);
  expect(screen.queryByTestId("ex-table-row-a")).not.toBeInTheDocument();
});

it("uses an optional rowTestId function per body row", () => {
  render(<SortableTable {...props} rowTestId={row => `ex-screen-row-${row.name}`} />);
  for (const row of rows) expect(screen.getByTestId(`ex-screen-row-${row.name}`).tagName).toBe("TR");
});

it("leaves the empty row id alone when rowTestId is given", () => {
  render(<SortableTable {...props} rows={[]} rowTestId="ex-stock-row" />);
  expect(screen.getByTestId("ex-table-empty").tagName).toBe("TR");
});
