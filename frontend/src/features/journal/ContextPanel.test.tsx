import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ContextPanel } from "./ContextPanel";
import { CONTEXT } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
afterEach(cleanup);
it("shows supplied holding facts and opens a related note", () => {
  const select = vi.fn(); render(<ContextPanel context={CONTEXT} onSelectNote={select} />);
  const panel = screen.getByTestId("mf-02-context");
  for (const text of [copy.NEW_contextHoldings, copy.NEW_contextNotes, "Alpha Flexi Cap", "1,842.315", "₹9,43,800", "14.2%"]) expect(panel).toHaveTextContent(text);
  fireEvent.click(screen.getByText(CONTEXT.notes[0].title, { exact: true })); expect(select).toHaveBeenCalledWith(CONTEXT.notes[0].id);
});
