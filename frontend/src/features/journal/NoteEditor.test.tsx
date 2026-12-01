import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { NoteEditor } from "./NoteEditor";
import { ALPHA_NOTE } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
it("edits editor JSON with the reference title, properties, toolbar, snapshot and footer", () => {
  const onChange = vi.fn();
  render(<NoteEditor note={ALPHA_NOTE} onChange={onChange} onType={vi.fn()} onHistory={vi.fn()} saveState="saved" />);
  expect(screen.getByTestId("mf-02-editor-type")).toHaveTextContent("Fund note");
  expect(screen.getByTestId("mf-02-save-state")).toHaveTextContent("Saved · just now");
  expect(screen.getByTestId("mf-02-editor-title")).toHaveValue("Alpha Flexi Cap: manager change");
  const props = screen.getByTestId("mf-02-props");
  for (const text of ["Date", "02 Jul 2026", "Linked to", "Fund: Alpha Flexi Cap", "Rahul", "Contact: Rakesh Mehta (ARN)", "Tags", "#review", "Review on", "02 Jan 2027", "· reminder by email"]) expect(props).toHaveTextContent(text);
  expect(screen.getByTestId("mf-02-toolbar")).toHaveTextContent("Fund snapshot");
  const editor = screen.getByRole("textbox", { name: "Note body" });
  expect(editor).toHaveAttribute("contenteditable", "true");
  expect(editor.classList.contains("tiptap") || editor.classList.contains("ProseMirror")).toBe(true);
  expect(editor).toHaveTextContent("Why I'm holding");
  expect(editor).toHaveTextContent("What would change my mind");
  const snapshot = screen.getByTestId("mf-02-snapshot");
  for (const text of ["SNAPSHOT WHEN WRITTEN · 02 JUL 2026", "Captured automatically", "NAV", "₹512.40", "Your value", "₹9,43,800", "Units", "1,842.315", "Since then", "NAV +19.1%"]) expect(snapshot).toHaveTextContent(text);
  expect(screen.getByTestId("mf-02-footer")).toHaveTextContent("148 words · Markdown shortcuts on");
  expect(within(screen.getByTestId("mf-02-toolbar")).getAllByRole("button").length).toBeGreaterThan(5);
  for (const id of ["pin", "review-bell", "history", "download", "more"]) expect(screen.getByTestId(`mf-02-${id}`)).toBeInTheDocument();
  fireEvent.change(screen.getByTestId("mf-02-editor-title"), { target: { value: "Updated title" } });
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ title: "Updated title" }));
});
it("editor changes return a document object, never HTML", async () => {
  const onChange = vi.fn();
  render(<NoteEditor note={ALPHA_NOTE} onChange={onChange} onType={vi.fn()} onHistory={vi.fn()} saveState="saved" />);
  const editor = screen.getByRole("textbox", { name: "Note body" });
  editor.focus();
  editor.textContent = "A new observation";
  fireEvent.input(editor, { inputType: "insertText", data: "A new observation" });
  await waitFor(() => expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ body_doc: expect.objectContaining({ type: "doc" }) })));
  const changes = onChange.mock.calls.map(([value]) => value).filter(value => value.body_doc !== undefined);
  expect(changes.length).toBeGreaterThan(0);
  expect(changes[changes.length - 1].body_doc).toMatchObject({ type: "doc" });
  expect(typeof changes[changes.length - 1].body_doc).toBe("object");
});

it.each([["conflict", copy.NEW_conflict], ["offline", copy.NEW_offline]] as const)("%s status explains the preserved draft", (saveState, message) => {
  render(<NoteEditor note={ALPHA_NOTE} onChange={vi.fn()} onType={vi.fn()} onHistory={vi.fn()} saveState={saveState} conflict={saveState === "conflict" ? { ...ALPHA_NOTE, version: 4 } : null} />);
  expect(screen.getByText(message)).toBeInTheDocument();
});
