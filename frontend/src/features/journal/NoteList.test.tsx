import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { NoteList } from "./NoteList";
import { WORKSPACE, SEARCH } from "./fixtures";
it("preserves the reference list order, selected state and item details", () => {
  const onSelect = vi.fn();
  render(<NoteList notes={WORKSPACE.notes} selectedId={WORKSPACE.selected!.id} onSelect={onSelect} query="" view="all" />);
  expect(screen.getByTestId("mf-02-list-count")).toHaveTextContent("18 notes");
  const rows = screen.getAllByTestId("mf-02-list-item");
  expect(rows).toHaveLength(18);
  expect(rows[0]).toHaveAttribute("aria-current", "true");
  expect(rows[0]).toHaveTextContent("Alpha Flexi Cap: manager change");
  expect(rows[1]).toHaveTextContent("Harvest ₹1.25 L LTCG before March");
  expect(rows[2]).toHaveTextContent("Priya's job change");
  expect(rows[3]).toHaveTextContent("Annual review with CA");
  expect(rows[4]).toHaveTextContent("Arjun's college fund · 2034");
  fireEvent.click(rows[1]);
  expect(onSelect).toHaveBeenCalledWith(WORKSPACE.notes[1].id);
});
it("highlights matching search text safely instead of injecting HTML", () => {
  const notes = [{ ...SEARCH.notes[1], excerpt: '<img src=x onerror="alert(1)"> tax' }];
  render(<NoteList notes={notes} selectedId={null} onSelect={vi.fn()} query="tax" view="all" />);
  expect(document.querySelector("img")).toBeNull();
  expect(screen.getByTestId("mf-02-list-item").querySelector("mark")).not.toBeNull();
});
