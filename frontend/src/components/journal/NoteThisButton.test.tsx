import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { NoteThisButton } from "./NoteThisButton";
import { openNote } from "../../lib/journal/noteIntent";
import { OVERLAP_ROW } from "../../features/journal/fixtures";
vi.mock("../../lib/journal/noteIntent", () => ({ openNote: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
it("the state 4 PenLine button opens the exact overlap prefill", () => {
  render(<NoteThisButton prefill={OVERLAP_ROW} />);
  const button = screen.getByTestId("mf-02-note-this");
  expect(button.tagName).toBe("BUTTON"); expect(button).toHaveTextContent("Note this");
  expect(button).toHaveAttribute("data-clickable"); expect(button).toHaveAttribute("data-effect", "open-note");
  expect(button.querySelector("svg.lucide-pen-line")).not.toBeNull();
  fireEvent.click(button); expect(openNote).toHaveBeenCalledWith(OVERLAP_ROW);
});
