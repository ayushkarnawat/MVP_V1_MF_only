import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import { NoteDrawer } from "./NoteDrawer";
import { DRAFT_OVERLAP, OVERLAP_ROW } from "./fixtures";
import * as api from "./api";
vi.mock("./api", () => ({ createNote: vi.fn(), updateNote: vi.fn(), getEventDraft: vi.fn(), listTypes: vi.fn(async () => []), getTemplate: vi.fn(async () => ({ type: "doc", content: [{ type: "paragraph" }] })) }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
function mount() { return render(<MemoryRouter><TestScopeProvider><NoteDrawer /></TestScopeProvider></MemoryRouter>); }
it("the note intent opens the drawer and Escape closes an untouched draft without saving", async () => {
  mount(); expect(screen.queryByTestId("mf-02-drawer")).not.toBeInTheDocument();
  act(() => { window.dispatchEvent(new CustomEvent("unifolio:journal-note", { detail: OVERLAP_ROW })); });
  const drawer = await screen.findByTestId("mf-02-drawer");
  expect(drawer).toHaveAttribute("role", "dialog"); expect(drawer).toHaveAttribute("aria-modal", "true");
  expect(screen.getByTestId("mf-02-editor-title")).toHaveValue(OVERLAP_ROW.title);
  fireEvent.keyDown(drawer, { key: "Escape" });
  expect(screen.queryByTestId("mf-02-drawer")).not.toBeInTheDocument(); expect(api.createNote).not.toHaveBeenCalled();
});
it("an empty draft opened by the event remains unsaved on close", async () => {
  mount(); act(() => { window.dispatchEvent(new CustomEvent("unifolio:journal-note", { detail: { source: "topbar", links: [] } })); });
  fireEvent.keyDown(await screen.findByTestId("mf-02-drawer"), { key: "Escape" }); expect(api.createNote).not.toHaveBeenCalled();
});
it("state 3 displays the suggestion facts in an unsaved draft and discards without creating", async () => {
  vi.mocked(api.getEventDraft).mockResolvedValue(structuredClone(DRAFT_OVERLAP));
  mount(); act(() => { window.dispatchEvent(new CustomEvent("unifolio:journal-note", { detail: { ...OVERLAP_ROW, source: "suggestion", eventId: "overlap-event" } })); });
  expect(await screen.findByTestId("mf-02-draft-banner")).toHaveTextContent("Not saved until you write something");
  const facts = screen.getByTestId("mf-02-facts");
  for (const text of ["FACTS, FILLED IN FOR YOU", "Fund disclosures, Jul–Nov 2026", "Month", "Jul", "Aug", "Sep", "Oct", "Nov", "Common holdings", "38%", "41%", "45%", "49%", "52%", "Biggest shared stocks: HDFC Bank, ICICI Bank, Infosys, Reliance Industries."]) expect(facts).toHaveTextContent(text);
  expect(screen.getByTestId("mf-02-draft-save")).toHaveTextContent("Save note");
  fireEvent.click(screen.getByTestId("mf-02-draft-discard"));
  expect(screen.queryByTestId("mf-02-drawer")).not.toBeInTheDocument(); expect(api.createNote).not.toHaveBeenCalled();
});
