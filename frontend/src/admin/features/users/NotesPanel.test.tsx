import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { NotesPanel } from "./NotesPanel";
import { accountMockup } from "./fixtures";
import { usersCopy as copy } from "./usersCopy";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("adding a note requires the note and its audit reason", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (_path: string, init: RequestInit) => { writes.push(JSON.parse(String(init.body))); return new Response(null, { status: 204 }); });
  render(<NotesPanel accountId={accountMockup.account_id} notes={[]} />);
  const note = screen.getByTestId("mf-ad-users-note"); fireEvent.change(note, { target: { value: "Checked the synthetic import" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_addNote })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.reason }), { target: { value: "Support ticket checked" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_addNote }));
  await waitFor(() => expect(writes).toEqual([{ note: "Checked the synthetic import", reason: "Support ticket checked" }]));
});
