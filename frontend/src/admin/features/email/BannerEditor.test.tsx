import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { BannerEditor } from "./BannerEditor";
import { emailCopy as copy } from "./emailCopy";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("setting a banner asks for an audit reason before writing", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (_path: string, init: RequestInit) => { writes.push(JSON.parse(String(init.body))); return new Response(JSON.stringify({ id: "banner-1" })); });
  render(<BannerEditor initialData={null} onSaved={vi.fn()} />);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_bannerText }), { target: { value: "Synthetic service notice" } });
  fireEvent.change(screen.getByRole("combobox", { name: copy.NEW_tone }), { target: { value: "warn" } });
  fireEvent.change(screen.getByLabelText(copy.NEW_starts), { target: { value: "2026-11-30T09:12" } }); fireEvent.change(screen.getByLabelText(copy.NEW_ends), { target: { value: "2026-12-01T09:12" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_save })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Owner approved the notice" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_save }));
  await waitFor(() => expect(writes).toHaveLength(1)); expect(writes[0]).toEqual(expect.objectContaining({ text: "Synthetic service notice", tone: "warn", reason: "Owner approved the notice" }));
});
