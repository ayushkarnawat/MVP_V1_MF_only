import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import { NoteDrawer } from "./NoteDrawer";
import { OVERLAP_ROW } from "./fixtures";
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
