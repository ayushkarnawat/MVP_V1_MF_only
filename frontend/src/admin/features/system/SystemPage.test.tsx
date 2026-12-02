import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { SystemPage } from "./SystemPage";
import { systemMockup, systemBackupLate } from "./fixtures";
import { systemCopy as copy } from "./systemCopy";
import { fetchSystem } from "./systemApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("state 18 shows six read-only tiles and only secret-presence information", () => {
  render(<SystemPage initialData={systemMockup} />); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  const tiles = screen.getAllByTestId("mf-ad-system-tile"); expect(tiles).toHaveLength(6);
  tiles.forEach((tile, i) => { for (const text of [systemMockup.tiles[i].label, systemMockup.tiles[i].value, systemMockup.tiles[i].note]) expect(tile).toHaveTextContent(text); });
  expect(tiles[4]).toHaveAttribute("data-tone", "neg"); expect(tiles[4]).toHaveTextContent("12 of 13 set"); expect(tiles[4]).toHaveTextContent("SES_FEEDBACK_TOPIC missing (example)");
  expect(screen.queryAllByRole("button")).toHaveLength(0); expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  expect(Object.keys(systemMockup.secrets).sort()).toEqual(["missing", "set_count", "total"]);
});
it("a backup older than 26 hours uses the supplied alert tone", () => {
  render(<SystemPage initialData={systemBackupLate} />); expect(screen.getAllByTestId("mf-ad-system-tile")[0]).toHaveAttribute("data-tone", "neg");
});
it("system API reads the existing snapshot without a write", async () => {
  const fetch = vi.fn(async (_path: string, _init: RequestInit) => new Response(JSON.stringify(systemMockup))); vi.stubGlobal("fetch", fetch); await expect(fetchSystem()).resolves.toEqual(systemMockup);
  expect(fetch.mock.calls[0][0]).toBe("/admin/api/system"); expect(fetch.mock.calls[0][1].method ?? "GET").toBe("GET");
});
